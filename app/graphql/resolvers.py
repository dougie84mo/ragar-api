from ariadne import QueryType, MutationType, ScalarType
from datetime import datetime
import json
import logging
from typing import Any, Dict, Optional

from ..services.auth_service import AuthService
from ..services.game_auth_service import GameAuthService
from ..services.user_service import UserService
from ..db.models import GameConnection, User, Game, GameProvider, ProviderConnection, GameTag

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
    auth_service = AuthService()
    try:
        result = await auth_service.register_user(
            email=input["email"],
            username=input["username"],
            password=input["password"],
            first_name=input.get("firstName"),
            last_name=input.get("lastName")
        )
        return {
            "success": True,
            "token": result["token"],
            "refreshToken": result["refresh_token"],
            "user": result["user"].get_safe_data(),
            "error": None
        }
    except Exception as e:
        return {
            "success": False,
            "token": None,
            "refreshToken": None,
            "user": None,
            "error": str(e)
        }

@mutation.field("login")
async def resolve_login(_, info, input: Dict[str, Any]) -> Dict[str, Any]:
    """Login user"""
    auth_service = AuthService()
    try:
        print(f"🔐 LOGIN DEBUG: Attempting login for email: {input['email']}")
        result = await auth_service.login_user(
            email=input["email"],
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

# Export resolvers for schema
resolvers = [query, mutation, datetime_scalar, json_scalar]

__all__ = ["resolvers"] 