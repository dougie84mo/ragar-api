from ariadne import QueryType, MutationType, ScalarType, ObjectType
from datetime import datetime
import json
import logging
from typing import Any, Dict, Optional

from ..services.auth_service import AuthService
from ..services.game_auth_service import GameAuthService
from ..services.user_service import UserService
from ..services.subscription_service import SubscriptionService
from ..services.stripe_service import StripeService
from ..db.models import GameConnection, User, Game, GameProvider, ProviderConnection, GameTag
import re

logger = logging.getLogger(__name__)

# Create Ariadne types
query = QueryType()
mutation = MutationType()

# Custom scalars
datetime_scalar = ScalarType("DateTime")
json_scalar = ScalarType("JSON")

@datetime_scalar.serializer
def serialize_datetime(value) -> str:
    """Serialize datetime to ISO string - handles both datetime objects and strings"""
    if value is None:
        return None
    # If it's already a string, return as-is
    if isinstance(value, str):
        return value
    # If it's a datetime object, convert to ISO format
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    # Fallback: convert to string
    return str(value)

@datetime_scalar.value_parser
def parse_datetime_value(value: str) -> datetime:
    """Parse datetime from ISO string"""
    return datetime.fromisoformat(value.replace('Z', '+00:00'))

@json_scalar.serializer
def serialize_json(value: Any) -> Any:
    """Serialize JSON - no change needed"""
    return value

@json_scalar.value_parser
def parse_json_value(value: Any) -> Any:
    """Parse JSON value"""
    return value


# Query resolvers
@query.field("me")
async def resolve_me(_, info) -> Optional[Dict[str, Any]]:
    """Get current authenticated user"""
    user = info.context.get("user")
    if not user:
        return None
    return user.get_safe_data()

@query.field("user")
async def resolve_user(_, info, id: str) -> Optional[Dict[str, Any]]:
    """Get user by ID"""
    user_service = UserService()
    user = await user_service.get_user_by_id(id)
    return user.get_safe_data() if user else None

@query.field("checkUsernameAvailability")
async def resolve_check_username_availability(_, info, username: str) -> Dict[str, Any]:
    """Check if username is available and valid"""
    auth_service = AuthService()
    
    # Validate username format
    is_valid = auth_service.validate_username(username)
    
    # Check length constraints
    if len(username) > 64:
        return {
            "available": False,
            "valid": False,
            "message": "Username must be 64 characters or less",
            "suggestions": []
        }
    
    if len(username.strip()) == 0:
        return {
            "available": False,
            "valid": False,
            "message": "Username cannot be empty",
            "suggestions": []
        }
    
    # Check for invalid characters
    if not is_valid:
        return {
            "available": False,
            "valid": False,
            "message": "Username can only contain letters, numbers, spaces, hyphens (-), and underscores (_)",
            "suggestions": []
        }
    
    # Check availability
    try:
        existing_user = await User.find_one({"username": username})
        is_available = existing_user is None
        
        suggestions = []
        if not is_available:
            # Generate suggestions
            base_username = re.sub(r'[^a-zA-Z0-9]', '', username.lower())
            suggestions = [
                f"{base_username}_{i}" for i in range(1, 4)
            ]
        
        return {
            "available": is_available,
            "valid": True,
            "message": "Available" if is_available else "Username is already taken",
            "suggestions": suggestions
        }
    except Exception as e:
        logger.error(f"Error checking username availability: {e}")
        return {
            "available": False,
            "valid": True,
            "message": "Unable to check availability",
            "suggestions": []
        }

@query.field("supportedGames")
async def resolve_supported_games(_, info) -> list[Dict[str, Any]]:
    """Get list of supported games"""
    game_service = GameAuthService()
    
    # Try to get games from database first, fallback to hardcoded
    try:
        db_games = await game_service.get_supported_games_from_db()
        if db_games:
            return db_games
    except Exception as e:
        logger.warning(f"Failed to get games from database, using fallback: {e}")
    
    # Fallback to hardcoded games
    # Enrich with canonical game UUIDs from catalog
    items = game_service.get_supported_games()
    # Build slug->uuid map
    catalog = await Game.find({}).to_list()
    slug_to_uuid = {g.slug: g.game_id for g in catalog if g.game_id}
    for item in items:
        slug = item.get("slug")
        if slug in slug_to_uuid:
            item["gameId"] = slug_to_uuid[slug]
    return items

@query.field("allGames")
async def resolve_all_games(_, info) -> list[Dict[str, Any]]:
    """Get all games from database for admin management"""
    try:
        games = await Game.find({}).to_list()
        
        result = []
        for game in games:
            game_data = {
                "id": str(game.id),
                "gameId": game.game_id,
                "slug": game.slug,
                "name": game.name,
                "shortName": game.short_name,
                "description": game.description,
                "status": game.status,
                "franchise": game.franchise,
                "seriesNumber": game.series_number,
                "genre": game.genre,
                "categoryIds": game.category_ids or [],
                "gameCompanyProviderId": game.game_company_provider_id,
                "platformProviderIds": game.platform_provider_ids or [],
                "developer": game.developer,
                "publisher": game.publisher,
                "platforms": game.platforms or [],
                "releaseDate": game.release_date.isoformat() if game.release_date else None,
                "officialSiteUrl": game.official_site_url,
                "createdAt": game.created_at.isoformat() if game.created_at else None,
                "updatedAt": game.updated_at.isoformat() if game.updated_at else None
            }
            result.append(game_data)
        
        return result
    except Exception as e:
        logger.error(f"Error fetching all games: {e}")
        return []

@query.field("userProviderConnections")
async def resolve_user_provider_connections(_, info) -> list[Dict[str, Any]]:
    """Get user's connected gaming providers"""
    user = info.context.get("user")
    if not user:
        return []
    
    try:
        # Get user's provider connections
        connections = await ProviderConnection.find({"user_id": str(user.id), "is_active": True}).to_list()
        
        # Enrich with provider data
        result = []
        for conn in connections:
            provider = await GameProvider.find_one({"provider_id": conn.provider_id})
            if provider:
                conn_data = {
                    "id": str(conn.id),
                    "providerId": conn.provider_id,
                    "providerName": provider.name,
                    "providerDisplayName": provider.display_name,
                    "connectionName": conn.connection_name,
                    "connectionType": conn.connection_type,
                    "endpointBase": conn.endpoint_base,
                    "isActive": conn.is_active,
                    "connectedAt": conn.connected_at.isoformat() if conn.connected_at else None,
                    "lastSuccessfulCall": conn.last_successful_call.isoformat() if conn.last_successful_call else None,
                    "lastError": conn.last_error,
                    "errorCount": conn.error_count,
                    "requestsToday": conn.requests_today,
                    "dailyLimit": conn.daily_limit,
                    "requestsPerMinute": conn.requests_per_minute,
                    "environment": conn.environment,
                    "createdBy": conn.created_by,
                    "notes": conn.notes,
                    "createdAt": conn.created_at.isoformat() if conn.created_at else None,
                    "updatedAt": conn.updated_at.isoformat() if conn.updated_at else None
                }
                result.append(conn_data)
        
        return result
    except Exception as e:
        logger.error(f"Error fetching user provider connections: {e}")
        return []

@query.field("gamesFromProvider")
async def resolve_games_from_provider(_, info, providerId: str) -> list[Dict[str, Any]]:
    """Get all games available from a specific provider"""
    try:
        # Get the provider
        provider = await GameProvider.find_one({"provider_id": providerId})
        if not provider:
            return []
        
        # Get games that use this provider
        games = await Game.find({
            "$or": [
                {"primary_provider_id": providerId},
                {"platform_providers": providerId},
                {"data_providers": providerId}
            ]
        }).to_list()
        
        # Check if user has active connection to this provider
        user = info.context.get("user")
        has_connection = False
        last_synced = None
        
        if user:
            connection = await ProviderConnection.find_one({
                "user_id": str(user.id),
                "provider_id": providerId,
                "is_active": True
            })
            has_connection = connection is not None
            if connection and connection.last_successful_call:
                last_synced = connection.last_successful_call
        
        # Build response
        result = []
        for game in games:
            game_data = {
                "slug": game.slug,
                "name": game.name,
                "providerId": providerId,
                "providerName": provider.name,
                "hasActiveConnection": has_connection,
                "lastSyncedAt": last_synced.isoformat() if last_synced else None,
                "availableEndpoints": _get_available_endpoints(provider, game),
                "supportedFeatures": _get_supported_features(provider, game)
            }
            result.append(game_data)
        
        return result
    except Exception as e:
        logger.error(f"Error fetching games from provider {providerId}: {e}")
        return []

def _get_available_endpoints(provider: GameProvider, game: Game) -> list[str]:
    """Get available API endpoints for a game from this provider"""
    endpoints = []
    if provider.oauth_config:
        if provider.oauth_config.get("user_info_url"):
            endpoints.append("profile")
        if provider.oauth_config.get("characters_url"):
            endpoints.append("characters") 
        if provider.oauth_config.get("inventory_url"):
            endpoints.append("inventory")
        if provider.oauth_config.get("stats_url"):
            endpoints.append("stats")
    return endpoints

def _get_supported_features(provider: GameProvider, game: Game) -> list[str]:
    """Get supported features for a game from this provider"""
    features = []
    if provider.connection_type in ["oauth2", "oauth21_pkce", "openid"]:
        features.append("authentication")
    if provider.oauth_config and provider.oauth_config.get("api_base_url"):
        features.append("api_access")
        features.append("real_time_data")
    return features

@query.field("gameCharacters")
async def resolve_game_characters(_, info, providerId: str, gameSlug: Optional[str] = None) -> Dict[str, Any]:
    """Get characters for games from a specific provider"""
    user = info.context.get("user")
    if not user:
        return {"success": False, "error": "Not authenticated", "characters": []}
    
    try:
        # Check if user has active connection to this provider
        connection = await ProviderConnection.find_one({
            "user_id": str(user.id),
            "provider_id": providerId,
            "is_active": True
        })
        
        if not connection:
            return {"success": False, "error": "No active connection to this provider", "characters": []}
        
        # For now, return placeholder data - this will be implemented per-provider
        # Future implementation will use provider-specific logic to fetch character data
        provider = await GameProvider.find_one({"provider_id": providerId})
        if not provider:
            return {"success": False, "error": "Provider not found", "characters": []}
        
        return {
            "success": True,
            "characters": [],  # TODO: Implement provider-specific character fetching
            "error": None,
            "message": f"Character data for {provider.name} will be available soon"
        }
    except Exception as e:
        return {
            "success": False, 
            "error": str(e),
            "characters": []
        }

@query.field("gameProviders")
async def resolve_game_providers(_, info, type: Optional[str] = None) -> list[Dict[str, Any]]:
    """Get list of game providers"""
    filter_query = {"is_active": True}
    if type:
        filter_query["provider_type"] = type
    
    providers = await GameProvider.find(filter_query).to_list()
    
    # Properly serialize each provider
    result = []
    for provider in providers:
        provider_data = {
            "id": str(provider.id),
            "providerId": provider.provider_id,
            "name": provider.name,
            "slug": provider.slug,
            "displayName": provider.display_name,
            "providerType": provider.provider_type,
            "companyName": provider.company_name,
            "websiteUrl": provider.website_url,
            "supportUrl": provider.support_url,
            "developerPortalUrl": provider.developer_portal_url,
            "connectionType": provider.connection_type,
            "isActive": provider.is_active,
            "requiresApproval": provider.requires_approval,
            "oauthConfig": provider.oauth_config or {},
            # API Configuration
            "apiAvailable": provider.api_available,
            "apiDocsUrl": provider.api_docs_url,
            "apiBaseUrl": provider.api_base_url,
            "apiKey": provider.api_key,
            "defaultScopes": provider.default_scopes or [],
            "rateLimitPerHour": provider.rate_limit_per_hour,
            "rateLimitPerMinute": provider.rate_limit_per_minute,
            # OAuth Endpoints
            "authUrl": provider.auth_url,
            "tokenUrl": provider.token_url,
            "userInfoUrl": provider.user_info_url,
            "redirectUris": provider.redirect_uris or [],
            # Platform Info
            "supportedPlatforms": provider.supported_platforms or [],
            "regions": provider.regions or [],
            "description": provider.description,
            "logoUrl": provider.logo_url,
            "iconUrl": provider.icon_url,
            "statusPageUrl": provider.status_page_url,
            "createdBy": provider.created_by,
            "notes": provider.notes,
            "lastTested": provider.last_tested.isoformat() if provider.last_tested else None,
            "testStatus": provider.test_status,
            "createdAt": provider.created_at.isoformat() if provider.created_at else None,
            "updatedAt": provider.updated_at.isoformat() if provider.updated_at else None
        }
        result.append(provider_data)
    
    return result

@query.field("gameProvider")
async def resolve_game_provider(_, info, id: str) -> Optional[Dict[str, Any]]:
    """Get single game provider by ID"""
    provider = await GameProvider.get(id)
    if not provider:
        return None
    
    return {
        "id": str(provider.id),
        "providerId": provider.provider_id,
        "name": provider.name,
        "slug": provider.slug,
        "displayName": provider.display_name,
        "providerType": provider.provider_type,
        "companyName": provider.company_name,
        "websiteUrl": provider.website_url,
        "supportUrl": provider.support_url,
        "developerPortalUrl": provider.developer_portal_url,
        "connectionType": provider.connection_type,
        "isActive": provider.is_active,
        "requiresApproval": provider.requires_approval,
        "oauthConfig": provider.oauth_config or {},
        # API Configuration
        "apiAvailable": provider.api_available,
        "apiDocsUrl": provider.api_docs_url,
        "apiBaseUrl": provider.api_base_url,
        "apiKey": provider.api_key,
        "defaultScopes": provider.default_scopes or [],
        "rateLimitPerHour": provider.rate_limit_per_hour,
        "rateLimitPerMinute": provider.rate_limit_per_minute,
        # OAuth Endpoints
        "authUrl": provider.auth_url,
        "tokenUrl": provider.token_url,
        "userInfoUrl": provider.user_info_url,
        "redirectUris": provider.redirect_uris or [],
        # Platform Info
        "supportedPlatforms": provider.supported_platforms or [],
        "regions": provider.regions or [],
        "description": provider.description,
        "logoUrl": provider.logo_url,
        "iconUrl": provider.icon_url,
        "statusPageUrl": provider.status_page_url,
        "createdBy": provider.created_by,
        "notes": provider.notes,
        "lastTested": provider.last_tested.isoformat() if provider.last_tested else None,
        "testStatus": provider.test_status,
        "createdAt": provider.created_at.isoformat() if provider.created_at else None,
        "updatedAt": provider.updated_at.isoformat() if provider.updated_at else None
    }

@query.field("gameTags")
async def resolve_game_tags(_, info, type: Optional[str] = None) -> list[Dict[str, Any]]:
    """Get list of game tags (genres and categories)"""
    filter_query = {}
    if type:
        filter_query["type"] = type
    
    tags = await GameTag.find(filter_query).to_list()
    
    # Serialize each tag
    result = []
    for tag in tags:
        result.append({
            "id": str(tag.id),
            "externalId": tag.external_id,
            "name": tag.name,
            "slug": tag.slug,
            "type": tag.type
        })
    
    return result

@query.field("providerConnections")
async def resolve_provider_connections(_, info, providerId: Optional[str] = None) -> list[Dict[str, Any]]:
    """Get provider connections"""
    try:
        filter_query = {}
        if providerId:
            filter_query["provider_id"] = providerId
        
        connections = await ProviderConnection.find(filter_query).to_list()
        return [conn.dict() for conn in connections] if connections else []
    except Exception as e:
        logger.error(f"Error fetching provider connections: {e}")
        return []

# Mutation resolvers
@mutation.field("register")
async def resolve_register(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Register a new user"""
    import logging
    logger = logging.getLogger(__name__)
    
    auth_service = AuthService()
    try:
        logger.info(f"🔐 REGISTRATION DEBUG: Starting registration for email: {input.get('email')}")
        logger.info(f"🔐 REGISTRATION DEBUG: Username: {input.get('username')}")
        logger.info(f"🔐 REGISTRATION DEBUG: Has password: {bool(input.get('password'))}")
        
        result = await auth_service.register_user(
            email=input["email"],
            username=input["username"],
            password=input["password"],
            first_name=input.get("firstName"),
            last_name=input.get("lastName")
        )
        
        logger.info(f"🔐 REGISTRATION DEBUG: Registration successful for {input['email']}")
        logger.info(f"🔐 REGISTRATION DEBUG: Token generated: {bool(result.get('token'))}")
        
        return {
            "success": True,
            "token": result["token"],
            "refreshToken": result["refresh_token"],
            "user": result["user"].get_safe_data(),
            "error": None
        }
    except Exception as e:
        error_msg = str(e)
        logger.error(f"🔐 REGISTRATION ERROR: {type(e).__name__}: {error_msg}")
        logger.error(f"🔐 REGISTRATION ERROR: Full traceback:", exc_info=True)
        
        # Ensure we always return a meaningful error message
        if not error_msg or error_msg.strip() == "":
            error_msg = "Registration failed due to an unknown error"
            
        return {
            "success": False,
            "token": None,
            "refreshToken": None,
            "user": None,
            "error": error_msg
        }

@mutation.field("login")
async def resolve_login(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Login user"""
    auth_service = AuthService()
    try:
        print(f"🔐 LOGIN DEBUG: Attempting login for identifier: {input['emailOrUsername']}")
        result = await auth_service.login_user(
            email_or_username=input["emailOrUsername"],
            password=input["password"]
        )
        print(f"🔐 LOGIN DEBUG: Auth service returned: {result is not None}")
        print(f"🔐 LOGIN DEBUG: Result keys: {list(result.keys()) if result else 'None'}")
        
        if not result:
            print("🔐 LOGIN DEBUG: Result is None!")
            return {
                "success": False,
                "token": None,
                "refreshToken": None,
                "user": None,
                "error": "Authentication service returned no data"
            }
        
        user_data = result["user"].get_safe_data()
        print(f"🔐 LOGIN DEBUG: User safe data: {user_data is not None}")
        
        response = {
            "success": True,
            "token": result["token"],
            "refreshToken": result["refresh_token"],
            "user": user_data,
            "error": None
        }
        print(f"🔐 LOGIN DEBUG: Final response success: {response['success']}")
        return response
    except Exception as e:
        print(f"🔐 LOGIN DEBUG: Exception caught: {type(e).__name__}: {str(e)}")
        return {
            "success": False,
            "token": None,
            "refreshToken": None,
            "user": None,
            "error": str(e)
        }

@mutation.field("googleAuth")
async def resolve_google_auth(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Authenticate user with Google OAuth"""
    auth_service = AuthService()
    try:
        # TODO: Verify Google token with Google's API
        # For now, this is a placeholder that expects the frontend to pass verified user data
        google_token = input["googleToken"]
        
        # In a real implementation, you would verify the token with Google:
        # https://developers.google.com/identity/sign-in/web/backend-auth
        
        # For now, return an error asking for credentials setup
        return {
            "success": False,
            "token": None,
            "refreshToken": None,
            "user": None,
            "error": "Google OAuth not yet configured. Please set up Google credentials.",
            "isNewUser": False,
            "generatedUsername": None
        }
        
        # Future implementation will look like:
        # google_user_info = await verify_google_token(google_token)
        # result = await auth_service.register_google_user(
        #     email=google_user_info["email"],
        #     google_id=google_user_info["sub"],
        #     name=google_user_info.get("name"),
        #     picture=google_user_info.get("picture")
        # )
        # 
        # return {
        #     "success": True,
        #     "token": result["token"],
        #     "refreshToken": result["refresh_token"],
        #     "user": result["user"].get_safe_data(),
        #     "error": None,
        #     "isNewUser": result.get("is_new_user", False),
        #     "generatedUsername": result.get("generated_username")
        # }
        
    except Exception as e:
        return {
            "success": False,
            "token": None,
            "refreshToken": None,
            "user": None,
            "error": str(e),
            "isNewUser": False,
            "generatedUsername": None
        }

@mutation.field("initiateProviderAuth")
async def resolve_initiate_provider_auth(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Initiate provider authentication"""
    user = info.context.get("user")
    if not user:
        return {"success": False, "error": "Not authenticated"}
    
    try:
        # Use the new provider-based authentication
        game_service = GameAuthService()
        result = await game_service.initiate_oauth_with_provider(
            user_id=str(user.id),
            provider_id=input["providerId"],
            redirect_uri=input["redirectUri"],
            scopes=input.get("scopes")
        )
        return {
            "success": True,
            "authUrl": result["auth_url"],
            "state": result["state"],
            "sessionId": result["session_id"],
            "providerName": result["provider_name"],
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "authUrl": None,
            "state": None,
            "sessionId": None,
            "providerName": None,
            "error": str(e)
        }

@mutation.field("completeProviderAuth")
async def resolve_complete_provider_auth(_, info, providerId: str, code: str, state: str) -> Optional[Dict[str, Any]]:
    """Complete provider authentication"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    try:
        # TODO: Implement provider-specific OAuth completion
        # This will create a ProviderConnection record instead of GameConnection
        provider = await GameProvider.find_one({"provider_id": providerId})
        if not provider:
            raise Exception("Provider not found")
        
        # For now, create a placeholder connection
        # Future implementation will handle actual OAuth token exchange
        connection_data = {
            "id": "placeholder",
            "providerId": providerId,
            "providerName": provider.name,
            "isActive": True,
            "connectedAt": datetime.utcnow().isoformat(),
            "environment": "production"
        }
        
        return connection_data
    except Exception as e:
        logger.error(f"Error completing provider auth: {e}")
        return None

@mutation.field("disconnectProvider")
async def resolve_disconnect_provider(_, info, providerId: str) -> bool:
    """Disconnect a provider"""
    user = info.context.get("user")
    if not user:
        return False
    
    try:
        connection = await ProviderConnection.find_one({
            "user_id": str(user.id),
            "provider_id": providerId
        })
        
        if connection:
            connection.is_active = False
            await connection.save()
            return True
        
        return False
    except Exception as e:
        logger.error(f"Error disconnecting provider: {e}")
        return False

@mutation.field("updateUserProfile")
async def resolve_update_user_profile(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update user profile"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated_user = await user_service.update_user_profile(str(user.id), input)
    return updated_user.get_safe_data() if updated_user else None

@mutation.field("updatePreferredGames")
async def resolve_update_preferred_games(_, info, gameIds: list[str]) -> Optional[Dict[str, Any]]:
    """Update user's preferred games"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    # Delegate to service to map to favorited_games
    user_service = UserService()
    updated = await user_service.update_preferred_games(str(user.id), gameIds)
    return updated.get_safe_data() if updated else None

# Settings mutation resolvers
@mutation.field("updateSecuritySettings")
async def resolve_update_security_settings(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update user security settings"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.update_security_settings(str(user.id), input)
    return updated.get_safe_data() if updated else None

@mutation.field("updateNotificationSettings")
async def resolve_update_notification_settings(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update user notification settings"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.update_notification_settings(str(user.id), input)
    return updated.get_safe_data() if updated else None

@mutation.field("updateCommunicationSettings")
async def resolve_update_communication_settings(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update user communication settings"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.update_communication_settings(str(user.id), input)
    return updated.get_safe_data() if updated else None

@mutation.field("updatePrivacySettings")
async def resolve_update_privacy_settings(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update user privacy settings"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.update_privacy_settings(str(user.id), input)
    return updated.get_safe_data() if updated else None

# Game Collection mutation resolvers
@mutation.field("addToGameCollection")
async def resolve_add_to_game_collection(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Add a game to user's collection with metadata"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.add_to_game_collection(str(user.id), input)
    return updated.get_safe_data() if updated else None

@mutation.field("updateGameCollectionEntry")
async def resolve_update_game_collection_entry(_, info, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update an existing game collection entry"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.update_game_collection_entry(str(user.id), input)
    return updated.get_safe_data() if updated else None

@mutation.field("removeFromGameCollection")
async def resolve_remove_from_game_collection(_, info, gameId: str) -> Optional[Dict[str, Any]]:
    """Remove a game from user's collection"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    user_service = UserService()
    updated = await user_service.remove_from_game_collection(str(user.id), gameId)
    return updated.get_safe_data() if updated else None

# Game Provider mutation resolvers
@mutation.field("createGameProvider")
async def resolve_create_game_provider(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new game provider"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    # Add created_by field
    input["created_by"] = str(user.id)
    
    provider = GameProvider(**input)
    await provider.save()
    return provider.dict()

@mutation.field("updateGameProvider")
async def resolve_update_game_provider(_, info, id: str, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update an existing game provider"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    provider = await GameProvider.get(id)
    if not provider:
        raise Exception("Provider not found")
    
    # Update fields
    for key, value in input.items():
        if hasattr(provider, key):
            setattr(provider, key, value)
    
    provider.updated_at = datetime.now()
    await provider.save()
    return provider.dict()

@mutation.field("deleteGameProvider")
async def resolve_delete_game_provider(_, info, id: str) -> bool:
    """Delete a game provider"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    provider = await GameProvider.get(id)
    if not provider:
        return False
    
    await provider.delete()
    return True

@mutation.field("testProviderConnection")
async def resolve_test_provider_connection(_, info, providerId: str) -> Dict[str, Any]:
    """Test connection to a game provider"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    provider = await GameProvider.find_one({"provider_id": providerId})
    if not provider:
        return {
            "success": False,
            "providerId": providerId,
            "error": "Provider not found",
            "testedAt": datetime.now().isoformat()
        }
    
    # TODO: Implement actual connection testing logic
    # For now, return a mock success response
    return {
        "success": True,
        "providerId": providerId,
        "responseTime": 150,
        "statusCode": 200,
        "error": None,
        "testedAt": datetime.now().isoformat()
    }

@mutation.field("createProviderConnection")
async def resolve_create_provider_connection(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new provider connection"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    # Add created_by field
    input["created_by"] = str(user.id)
    
    connection = ProviderConnection(**input)
    await connection.save()
    return connection.dict()

@mutation.field("updateProviderConnection")
async def resolve_update_provider_connection(_, info, id: str, input: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Update an existing provider connection"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    connection = await ProviderConnection.get(id)
    if not connection:
        raise Exception("Connection not found")
    
    # Update fields
    for key, value in input.items():
        if hasattr(connection, key):
            setattr(connection, key, value)
    
    connection.updated_at = datetime.now()
    await connection.save()
    return connection.dict()

@mutation.field("deleteProviderConnection")
async def resolve_delete_provider_connection(_, info, id: str) -> bool:
    """Delete a provider connection"""
    user = info.context.get("user")
    if not user or user.role != "ADMIN":
        raise Exception("Admin access required")
    
    connection = await ProviderConnection.get(id)
    if not connection:
        return False
    
    await connection.delete()
    return True

# Subscription and Payment resolvers
@query.field("subscriptionTiers")
async def resolve_subscription_tiers(_, info) -> list[Dict[str, Any]]:
    """Get all available subscription tiers"""
    subscription_service = SubscriptionService()
    return subscription_service.get_all_tiers()

@query.field("currentSubscription")
async def resolve_current_subscription(_, info) -> Optional[Dict[str, Any]]:
    """Get current user's subscription details with enriched display information"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    subscription_service = SubscriptionService()
    status = await subscription_service.get_user_subscription_status(str(user.id))
    return status

@query.field("userPaymentMethods")
async def resolve_user_payment_methods(_, info) -> list[Dict[str, Any]]:
    """Get user's payment methods"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    # Get user's Stripe customer ID
    if not user.settings or not user.settings.subscription or not user.settings.subscription.stripe_customer_id:
        logger.info(f"No Stripe customer ID for user {user.id}, returning empty payment methods")
        return []
    
    stripe_service = StripeService()
    customer_id = user.settings.subscription.stripe_customer_id
    logger.info(f"Fetching payment methods for customer {customer_id}")
    payment_methods = await stripe_service.list_payment_methods(customer_id)
    logger.info(f"Found {len(payment_methods)} payment methods")
    
    # Get the default payment method for the customer
    try:
        if not customer_id.startswith("cus_mock_"):
            customer = stripe.Customer.retrieve(customer_id)
            default_payment_method_id = customer.get("invoice_settings", {}).get("default_payment_method")
        else:
            default_payment_method_id = None
    except:
        default_payment_method_id = None
    
    # Transform to GraphQL format
    return [
        {
            "id": pm["id"],
            "type": pm["type"],
            "last4": pm.get("card", {}).get("last4"),
            "brand": pm.get("card", {}).get("brand"),
            "expiryMonth": pm.get("card", {}).get("exp_month"),
            "expiryYear": pm.get("card", {}).get("exp_year"),
            "isDefault": pm["id"] == default_payment_method_id if default_payment_method_id else (payment_methods.index(pm) == 0),
            "createdAt": datetime.fromtimestamp(pm["created"]).isoformat()
        }
        for pm in payment_methods
    ]

@query.field("userBillingHistory")
async def resolve_user_billing_history(_, info, limit: int = 20) -> list[Dict[str, Any]]:
    """Get user's comprehensive billing history including invoices, charges, and refunds"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    # Get user's Stripe customer ID
    if not user.settings or not user.settings.subscription or not user.settings.subscription.stripe_customer_id:
        return []
    
    stripe_service = StripeService()
    customer_id = user.settings.subscription.stripe_customer_id
    billing_events = await stripe_service.get_billing_history(customer_id, limit)
    
    # Transform to GraphQL format
    result = []
    for event in billing_events:
        # Convert cents to dollars for amount fields
        amount = event.get("amount", 0) / 100 if event.get("amount") else 0
        amount_refunded = event.get("amount_refunded", 0) / 100 if event.get("amount_refunded") else 0
        
        # Handle different event types
        event_type = event.get("type", "unknown")
        
        # For refunds, show as negative amount
        if event_type == "refund":
            amount = -amount  # Show refunds as negative amounts
        
        result.append({
            "id": event["id"],
            "type": event_type,
            "amount": amount,
            "amountRefunded": amount_refunded if event_type != "refund" else None,
            "currency": event["currency"].upper(),
            "status": event["status"],
            "description": event.get("description") or f"{event_type.title()} payment",
            "invoiceUrl": event.get("hosted_invoice_url"),
            "paidAt": datetime.fromtimestamp(event["created"]).isoformat() if event.get("created") else None,
            "createdAt": datetime.fromtimestamp(event["created"]).isoformat(),
            "refunded": event.get("refunded", False),
            "chargeId": event.get("charge_id"),
            "reason": event.get("reason"),
            "receiptNumber": event.get("receipt_number"),
            "paymentMethod": event.get("payment_method"),
            "subscriptionId": event.get("subscription_id")
        })
    
    return result

@mutation.field("upgradeSubscription")
async def resolve_upgrade_subscription(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handle subscription changes (upgrades, downgrades, billing cycle changes, cancellations)
    
    UPGRADE: Immediate access, prorated billing (credit for unused time)
    DOWNGRADE: Scheduled for period end, keep current features until then
    CANCEL (to free): Scheduled for period end, keep current features until then
    BILLING CYCLE CHANGE: Immediate, prorated billing
    """
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    tier_name = input["tierName"]
    billing_cycle = input["billingCycle"]
    payment_method_id = input.get("paymentMethodId")
    
    subscription_service = SubscriptionService()
    stripe_service = StripeService()
    
    try:
        # Validate tier
        tier = subscription_service.get_tier_by_name(tier_name)
        if not tier:
            return {
                "success": False,
                "error": f"Invalid subscription tier: {tier_name}",
                "subscription": None,
                "requiresPaymentMethod": False,
                "clientSecret": None
            }
        
        # Initialize user settings if needed
        from ..db.models import UserSettings, SubscriptionSettings
        if not user.settings:
            user.settings = UserSettings()
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        current_subscription = user.settings.subscription
        current_tier_name = current_subscription.subscription_tier
        current_tier = subscription_service.get_tier_by_name(current_tier_name) or subscription_service.TIERS["free"]
        current_stripe_sub_id = current_subscription.stripe_subscription_id
        
        # Determine the type of change
        is_upgrade = tier.price > current_tier.price
        is_downgrade = tier.price < current_tier.price and tier_name != "free"
        is_cancellation = tier_name == "free" and current_tier_name != "free"
        is_billing_cycle_change = tier_name == current_tier_name and billing_cycle != current_subscription.billing_cycle
        
        # CASE 1: Cancellation (downgrade to Free) - Schedule for period end
        if is_cancellation and current_stripe_sub_id:
            result = await stripe_service.cancel_subscription(current_stripe_sub_id, at_period_end=True)
            
            if result.get("error"):
                return {
                    "success": False,
                    "error": result["error"],
                    "subscription": None,
                    "requiresPaymentMethod": False,
                    "clientSecret": None
                }
            
            # Schedule the tier change
            current_subscription.scheduled_tier_change = "free"
            current_subscription.scheduled_change_date = current_subscription.current_period_end
            current_subscription.cancel_at_period_end = True
            current_subscription.auto_renew = False
            await user.save()
            
            status = await subscription_service.get_user_subscription_status(str(user.id))
            return {
                "success": True,
                "subscription": status,
                "error": None,
                "requiresPaymentMethod": False,
                "clientSecret": None
            }
        
        # CASE 2: Downgrade - Schedule for period end (user keeps current features)
        if is_downgrade and current_stripe_sub_id:
            # Schedule the downgrade for period end
            current_subscription.scheduled_tier_change = tier_name
            current_subscription.scheduled_billing_cycle_change = billing_cycle
            current_subscription.scheduled_change_date = current_subscription.current_period_end
            await user.save()
            
            logger.info(f"Scheduled downgrade to {tier_name} at period end for user {user.id}")
            
            status = await subscription_service.get_user_subscription_status(str(user.id))
            return {
                "success": True,
                "subscription": status,
                "error": None,
                "requiresPaymentMethod": False,
                "clientSecret": None
            }
        
        # CASE 3 & 4: Upgrade or Billing Cycle Change - Immediate with proration
        if (is_upgrade or is_billing_cycle_change) and current_stripe_sub_id:
            # Get the new price ID
            price_id = tier.stripe_price_id_monthly if billing_cycle == "monthly" else tier.stripe_price_id_yearly
            
            if not price_id or not price_id.startswith("price_1"):
                return {
                    "success": False,
                    "error": "Invalid Stripe price configuration",
                    "subscription": None,
                    "requiresPaymentMethod": False,
                    "clientSecret": None
                }
            
            # Update the subscription in Stripe (with proration)
            update_result = await stripe_service.update_subscription(
                subscription_id=current_stripe_sub_id,
                new_price_id=price_id,
                proration_behavior="create_prorations"  # Automatically credits unused time
            )
            
            if update_result.get("error"):
                return {
                    "success": False,
                    "error": update_result["error"],
                    "subscription": None,
                    "requiresPaymentMethod": False,
                    "clientSecret": None
                }
            
            # Update user's subscription
            subscription_data = update_result["subscription"]
            updated_user = await subscription_service.update_user_subscription_from_stripe(
                str(user.id),
                tier_name,
                billing_cycle,
                subscription_data
            )
            
            if updated_user:
                status = await subscription_service.get_user_subscription_status(str(user.id))
                return {
                    "success": True,
                    "subscription": status,
                    "error": None,
                    "requiresPaymentMethod": False,
                    "clientSecret": None
                }
        
        # CASE 5: New subscription (first time upgrade from Free)
        # Ensure user has a Stripe customer ID
        customer_id = current_subscription.stripe_customer_id
        
        if not customer_id:
            # Create Stripe customer
            customer = await stripe_service.create_customer(
                str(user.id),
                user.email,
                f"{user.first_name} {user.last_name}".strip() if user.first_name or user.last_name else None
            )
            customer_id = customer["id"]
            current_subscription.stripe_customer_id = customer_id
            await user.save()
        
        # Get the appropriate price ID
        price_id = tier.stripe_price_id_monthly if billing_cycle == "monthly" else tier.stripe_price_id_yearly
        
        # If no price ID is configured, use mock mode
        if not price_id or not price_id.startswith("price_1"):
            logger.warning(f"No real Stripe price ID configured for {tier_name} {billing_cycle}, using mock mode")
            updated_user = await subscription_service.update_user_subscription_limits(str(user.id), tier_name, billing_cycle)
            if updated_user:
                # Get enriched subscription status
                status = await subscription_service.get_user_subscription_status(str(user.id))
                return {
                    "success": True,
                    "subscription": status,
                    "error": None,
                    "requiresPaymentMethod": payment_method_id is None,
                    "clientSecret": None
                }
        
        # Create new Stripe subscription
        subscription_result = await stripe_service.create_subscription(
            customer_id=customer_id,
            price_id=price_id,
            payment_method_id=payment_method_id
        )
        
        if subscription_result.get("error"):
            return {
                "success": False,
                "error": subscription_result["error"],
                "subscription": None,
                "requiresPaymentMethod": True,
                "clientSecret": subscription_result.get("client_secret")
            }
        
        # Update user's subscription with Stripe data
        subscription_data = subscription_result["subscription"]
        updated_user = await subscription_service.update_user_subscription_from_stripe(
            str(user.id),
            tier_name,
            billing_cycle,
            subscription_data
        )
        
        if updated_user:
            # Get enriched subscription status
            status = await subscription_service.get_user_subscription_status(str(user.id))
            return {
                "success": True,
                "subscription": status,
                "error": None,
                "requiresPaymentMethod": False,
                "clientSecret": subscription_result.get("client_secret")
            }
        
        return {
            "success": False,
            "error": "Failed to update subscription",
            "subscription": None,
            "requiresPaymentMethod": False,
            "clientSecret": None
        }
        
    except Exception as e:
        logger.error(f"Error upgrading subscription: {e}")
        return {
            "success": False,
            "error": str(e),
            "subscription": None,
            "requiresPaymentMethod": False,
            "clientSecret": None
        }

@mutation.field("cancelSubscription")
async def resolve_cancel_subscription(_, info) -> Dict[str, Any]:
    """
    Cancel user's subscription
    User keeps access until current period ends, then downgrades to Free
    """
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    try:
        stripe_service = StripeService()
        subscription_service = SubscriptionService()
        
        # Initialize settings if needed
        from ..db.models import UserSettings, SubscriptionSettings
        if not user.settings:
            user.settings = UserSettings()
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        subscription = user.settings.subscription
        stripe_sub_id = subscription.stripe_subscription_id
        
        # If there's a Stripe subscription, cancel it
        if stripe_sub_id and not stripe_sub_id.startswith("sub_mock_"):
            cancel_result = await stripe_service.cancel_subscription(
                subscription_id=stripe_sub_id,
                at_period_end=True  # Keep access until period ends
            )
            
            if cancel_result.get("error"):
                return {
                    "success": False,
                    "error": cancel_result["error"],
                    "subscription": None,
                    "requiresPaymentMethod": False,
                    "clientSecret": None
                }
        
        # Schedule downgrade to Free at period end
        subscription.cancel_at_period_end = True
        subscription.auto_renew = False
        subscription.scheduled_tier_change = "free"
        subscription.scheduled_change_date = subscription.current_period_end
        subscription.subscription_status = "active"  # Still active until period end
        
        await user.save()
        logger.info(f"Scheduled cancellation to Free at period end for user {user.id}")
        
        # Get enriched subscription status
        status = await subscription_service.get_user_subscription_status(str(user.id))
        
        return {
            "success": True,
            "subscription": status,
            "error": None,
            "requiresPaymentMethod": False,
            "clientSecret": None
        }
        
    except Exception as e:
        logger.error(f"Error canceling subscription: {e}")
        return {
            "success": False,
            "error": str(e),
            "subscription": None,
            "requiresPaymentMethod": False,
            "clientSecret": None
        }

@mutation.field("updateBillingCycle")
async def resolve_update_billing_cycle(_, info, billingCycle: str) -> Optional[Dict[str, Any]]:
    """Update user's billing cycle"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    if billingCycle not in ["monthly", "yearly"]:
        raise Exception("Invalid billing cycle")
    
    user_service = UserService()
    
    # Update subscription settings
    from ..db.models import UserSettings, SubscriptionSettings
    if not user.settings:
        user.settings = UserSettings()
    if not user.settings.subscription:
        user.settings.subscription = SubscriptionSettings()
    
    user.settings.subscription.billing_cycle = billingCycle
    await user.save()
    
    return user.get_safe_data()

@mutation.field("updateAutoRenew")
async def resolve_update_auto_renew(_, info, autoRenew: bool) -> Dict[str, Any]:
    """
    Update auto-renewal setting
    If turning auto-renew back ON and subscription was scheduled for cancellation, reactivate it
    """
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    try:
        stripe_service = StripeService()
        subscription_service = SubscriptionService()
        
        # Initialize settings if needed
        from ..db.models import UserSettings, SubscriptionSettings
        if not user.settings:
            user.settings = UserSettings()
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        subscription = user.settings.subscription
        stripe_sub_id = subscription.stripe_subscription_id
        
        # If turning auto-renew ON and subscription was cancelled, reactivate it
        if autoRenew and subscription.cancel_at_period_end and stripe_sub_id:
            if not stripe_sub_id.startswith("sub_mock_"):
                try:
                    # Reactivate subscription in Stripe
                    stripe.Subscription.modify(
                        stripe_sub_id,
                        cancel_at_period_end=False
                    )
                    logger.info(f"Reactivated subscription {stripe_sub_id}")
                except Exception as e:
                    logger.error(f"Error reactivating subscription: {e}")
                    return {
                        "success": False,
                        "error": f"Failed to reactivate subscription: {str(e)}",
                        "subscription": None,
                        "requiresPaymentMethod": False,
                        "clientSecret": None
                    }
            
            # Clear scheduled changes
            subscription.cancel_at_period_end = False
            subscription.scheduled_tier_change = None
            subscription.scheduled_billing_cycle_change = None
            subscription.scheduled_change_date = None
        
        # Update auto-renew setting
        subscription.auto_renew = autoRenew
        await user.save()
        
        logger.info(f"Updated auto-renew to {autoRenew} for user {user.id}")
        
        # Get enriched subscription status
        status = await subscription_service.get_user_subscription_status(str(user.id))
        
        return {
            "success": True,
            "subscription": status,
            "error": None,
            "requiresPaymentMethod": False,
            "clientSecret": None
        }
        
    except Exception as e:
        logger.error(f"Error updating auto-renew: {e}")
        return {
            "success": False,
            "error": str(e),
            "subscription": None,
            "requiresPaymentMethod": False,
            "clientSecret": None
        }

@mutation.field("addPaymentMethod")
async def resolve_add_payment_method(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Add a payment method to user's account"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    payment_method_id = input["paymentMethodId"]
    set_as_default = input.get("setAsDefault", False)
    
    try:
        stripe_service = StripeService()
        
        # Get or create Stripe customer
        customer_id = None
        if user.settings and user.settings.subscription:
            customer_id = user.settings.subscription.stripe_customer_id
        
        if not customer_id:
            # Create new Stripe customer
            customer = await stripe_service.create_customer(
                str(user.id),
                user.email,
                f"{user.first_name} {user.last_name}".strip() if user.first_name or user.last_name else None
            )
            customer_id = customer["id"]
            
            # Save customer ID to user
            from ..db.models import UserSettings, SubscriptionSettings
            if not user.settings:
                user.settings = UserSettings()
            if not user.settings.subscription:
                user.settings.subscription = SubscriptionSettings()
            user.settings.subscription.stripe_customer_id = customer_id
            await user.save()
        
        # Attach payment method to customer
        payment_method = await stripe_service.create_payment_method(customer_id, payment_method_id)
        
        # Set as default if requested or if it's the first payment method
        if set_as_default and not customer_id.startswith("cus_mock_"):
            try:
                stripe.Customer.modify(
                    customer_id,
                    invoice_settings={"default_payment_method": payment_method["id"]}
                )
                logger.info(f"Set payment method {payment_method['id']} as default for customer {customer_id}")
            except Exception as e:
                logger.warning(f"Could not set default payment method: {e}")
        
        return {
            "success": True,
            "paymentMethod": {
                "id": payment_method["id"],
                "type": payment_method["type"],
                "last4": payment_method.get("card", {}).get("last4"),
                "brand": payment_method.get("card", {}).get("brand"),
                "expiryMonth": payment_method.get("card", {}).get("exp_month"),
                "expiryYear": payment_method.get("card", {}).get("exp_year"),
                "isDefault": set_as_default,
                "createdAt": datetime.fromtimestamp(payment_method["created"]).isoformat()
            },
            "error": None,
            "clientSecret": None
        }
        
    except Exception as e:
        logger.error(f"Error adding payment method: {e}")
        return {
            "success": False,
            "paymentMethod": None,
            "error": str(e),
            "clientSecret": None
        }

@mutation.field("removePaymentMethod")
async def resolve_remove_payment_method(_, info, paymentMethodId: str) -> bool:
    """Remove a payment method from user's account"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    try:
        # TODO: Implement actual payment method removal with Stripe
        # For now, just return success
        return True
        
    except Exception as e:
        logger.error(f"Error removing payment method: {e}")
        return False

@mutation.field("setDefaultPaymentMethod")
async def resolve_set_default_payment_method(_, info, paymentMethodId: str) -> bool:
    """Set default payment method for user"""
    user = info.context.get("user")
    if not user:
        raise Exception("Not authenticated")
    
    try:
        # TODO: Implement actual default payment method setting with Stripe
        # For now, just return success
        return True
        
    except Exception as e:
        logger.error(f"Error setting default payment method: {e}")
        return False

# Export resolvers for schema
resolvers = [query, mutation, datetime_scalar, json_scalar]

__all__ = ["resolvers"] 