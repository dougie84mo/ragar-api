import secrets
import hashlib
import base64
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional, List
from urllib.parse import urlencode
import httpx

from ..config import settings
from ..db.models import GameConnection, GameProvider, GameProviderLegacy, Game, ConnectionType, ProviderType
from .game_provider_service import GameProviderService

class GameAuthService:
    """RAGAR Gaming Authentication Service - Python Edition"""
    
    def __init__(self):
        # NOTE: Keys are slugs used across the app
        self.supported_games = {
            "poe": {
                "name": "Path of Exile",
                "provider": GameProviderLegacy.POE,
                "auth_url": "https://www.pathofexile.com/oauth/authorize",
                "token_url": "https://www.pathofexile.com/oauth/token",
                "user_info_url": "https://api.pathofexile.com/account",
                "characters_url": "https://api.pathofexile.com/character",
                "scopes": ["account:profile", "account:characters"],
                "client_id": None,  # POE doesn't have public API yet
                "client_secret": None,
                "redirect_uri": f"{settings.frontend_url}/auth/callback/poe",
                "requires_oauth": True,
                "connection_type": "api"
            },
            "destiny2": {
                "name": "Destiny 2",
                "provider": GameProviderLegacy.DESTINY2,
                "join_url": "https://www.bungie.net/en/User/JoinUp",  # Platform selection page
                "auth_url": "https://www.bungie.net/en/OAuth/Authorize",  # OAuth endpoint
                "token_url": "https://www.bungie.net/Platform/App/OAuth/Token/",
                "user_info_url": "https://www.bungie.net/Platform/User/GetMembershipsForCurrentUser/",
                "characters_url": "https://www.bungie.net/Platform/Destiny2/{membershipType}/Profile/{destinyMembershipId}/",
                "scopes": ["ReadUserData"],
                "client_id": settings.bungie_client_id,
                "client_secret": settings.bungie_client_secret,
                "api_key": settings.bungie_api_key,
                "redirect_uri": f"{settings.frontend_url}/auth/gaming/destiny2",  # Our dedicated page
                "requires_oauth": True,
                "connection_type": "api",
                "requires_platform_selection": True,
                "platforms": ["playstation", "xbox", "steam", "twitch", "epic"]
            },
            "battle_net": {
                "name": "Battle.net",
                "provider": GameProviderLegacy.BATTLENET,
                "auth_url": "https://oauth.battle.net/authorize",
                "token_url": "https://oauth.battle.net/token",
                "user_info_url": "https://us.api.blizzard.com/account/user",
                "scopes": ["wow.profile", "d3.profile"],
                "client_id": settings.blizzard_client_id,
                "client_secret": settings.blizzard_client_secret,
                "redirect_uri": f"{settings.frontend_url}/auth/callback/battle_net",
                "requires_oauth": True,
                "connection_type": "api"
            },
            "steam": {
                "name": "Steam",
                "provider": GameProviderLegacy.STEAM,
                "auth_url": "https://steamcommunity.com/openid/login",
                "token_url": None,  # Steam uses OpenID, not OAuth
                "user_info_url": "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/",
                "characters_url": "https://api.steampowered.com/IPlayerService/GetRecentlyPlayedGames/v0001/",
                "scopes": [],  # Steam doesn't use scopes
                "client_id": None,  # Steam uses API key
                "client_secret": None,
                "api_key": settings.steam_api_key,
                "redirect_uri": f"{settings.frontend_url}/auth/callback/steam",
                "requires_oauth": False,  # Uses OpenID instead
                "connection_type": "api"
            },
            "epic_games": {
                "name": "Epic Games",
                "provider": GameProviderLegacy.EPIC,
                "auth_url": "https://www.epicgames.com/id/authorize",
                "token_url": "https://api.epicgames.dev/epic/oauth/v1/token",
                "user_info_url": "https://api.epicgames.dev/epic/oauth/v1/userinfo",
                "scopes": ["basic_profile"],
                "client_id": getattr(settings, 'epic_client_id', None),
                "client_secret": getattr(settings, 'epic_client_secret', None),
                "redirect_uri": f"{settings.frontend_url}/auth/callback/epic_games",
                "requires_oauth": True,
                "connection_type": "api"
            }
        }
        
        # In-memory OAuth sessions (use Redis in production)
        self.oauth_sessions: Dict[str, Dict[str, Any]] = {}
        
        # HTTP client for API requests
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    def generate_pkce(self) -> Dict[str, str]:
        """Generate PKCE code verifier and challenge for OAuth 2.1"""
        # Generate code verifier (43-128 characters)
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
        
        # Generate code challenge
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode('utf-8')).digest()
        ).decode('utf-8').rstrip('=')
        
        return {
            "code_verifier": code_verifier,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256"
        }
    
    async def get_supported_games_from_db(self) -> List[Dict[str, Any]]:
        """Get list of supported games from database providers"""
        games = []
        
        # Get all games with their associated providers
        all_games = await Game.find({"is_active": True}).to_list()
        
        for game in all_games:
            # Get the primary provider for this game
            primary_provider = None
            if game.primary_provider_id:
                primary_provider = await GameProviderService.get_provider_by_id(game.primary_provider_id)
            
            # If no primary provider, check platform providers
            if not primary_provider and game.platform_providers:
                for provider_id in game.platform_providers:
                    provider = await GameProviderService.get_provider_by_id(provider_id)
                    if provider and provider.connection_type != ConnectionType.DISABLED:
                        primary_provider = provider
                        break
            
            # Build game info
            if primary_provider:
                game_info = {
                    "id": game.slug or str(game.id),
                    "gameId": game.game_id,
                    "name": game.name,
                    "provider": primary_provider.slug,
                    "description": game.description or f"Connect your {game.name} account",
                    "iconUrl": f"/images/games/{game.slug}.png",
                    "connectionType": primary_provider.connection_type,
                    "requiresOAuth": primary_provider.connection_type in [
                        ConnectionType.OAUTH2, 
                        ConnectionType.OAUTH21_PKCE, 
                        ConnectionType.OPENID
                    ],
                    "scopes": primary_provider.oauth_config.get("default_scopes", []) if primary_provider.oauth_config else [],
                    "slug": game.slug,
                    "providerId": primary_provider.provider_id,
                    "providerName": primary_provider.name,
                    "isActive": game.is_active and primary_provider.is_active
                }
                games.append(game_info)
        
        return games

    def get_supported_games(self) -> List[Dict[str, Any]]:
        """Get list of supported games for frontend (legacy compatibility)"""
        games = []
        for game_id, config in self.supported_games.items():
            # Attempt to resolve UUID for this slug
            resolved_uuid = None
            try:
                # Lazy import to avoid circulars at import time
                from ..db.models import Game
                import anyio
                # Use anyio.from_thread to call async if inside sync context is not trivial; skip and let slug suffice
            except Exception:
                pass
            games.append({
                "id": game_id,
                "name": config["name"],
                # Keep provider value for compatibility but prefer slug id in new code paths
                "provider": config["provider"].value,
                "description": f"Connect your {config['name']} account",
                "iconUrl": f"/images/games/{game_id}.png",
                "connectionType": config["connection_type"],
                "requiresOAuth": config["requires_oauth"],
                "scopes": config.get("scopes", []),
                "slug": game_id,
                # gameId left null here; resolver layer can enrich if needed
                "gameId": None,
            })
        return games
    
    async def initiate_oauth_with_provider(self, user_id: str, provider_id: str, redirect_uri: str, scopes: Optional[List[str]] = None) -> Dict[str, Any]:
        """Initiate OAuth flow using database provider configuration"""
        provider = await GameProviderService.get_provider_by_id(provider_id)
        if not provider or not provider.is_active:
            raise ValueError(f"Provider {provider_id} not found or inactive")
        
        if provider.connection_type == ConnectionType.DISABLED:
            raise ValueError(f"Provider {provider.name} is disabled")
        
        if provider.connection_type not in [ConnectionType.OAUTH2, ConnectionType.OAUTH21_PKCE, ConnectionType.OPENID]:
            raise ValueError(f"Provider {provider.name} does not support OAuth")
        
        # Use the GameProviderService to build the auth URL
        auth_result = await GameProviderService.build_auth_url(
            provider_id=provider_id,
            redirect_uri=redirect_uri,
            user_id=user_id,
            scopes=scopes
        )
        
        if not auth_result["success"]:
            raise ValueError(auth_result["error"])
        
        # Store OAuth session
        session_id = secrets.token_urlsafe(16)
        self.oauth_sessions[session_id] = {
            "provider_id": provider_id,
            "user_id": user_id,
            "state": auth_result["state"],
            "pkce_data": auth_result.get("pkce_data"),
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10)
        }
        
        return {
            "auth_url": auth_result["auth_url"],
            "state": auth_result["state"],
            "session_id": session_id,
            "provider_name": auth_result["provider_name"]
        }

    async def initiate_oauth(self, user_id: str, game_id: str, platform: str = None) -> Dict[str, Any]:
        """Initiate OAuth flow for a specific game"""
        print(f"🎮 RAGAR: Initiating OAuth for {game_id} for user {user_id}")
        
        game_config = self.supported_games.get(game_id)
        if not game_config:
            raise ValueError(f"Unsupported game: {game_id}")
        
        # Handle Steam OpenID authentication
        if game_id == "steam":
            return await self.initiate_steam_openid(user_id)
        
        # For Destiny 2, we can use API-key only mode if no OAuth configured
        if game_id == "destiny2" and not game_config.get("client_id"):
            print(f"🎮 RAGAR: Using API-key mode for Destiny 2")
            return {
                "auth_url": None,
                "state": None,
                "api_key_mode": True,
                "message": "Destiny 2 public data access available with API key"
            }
        
        if not game_config.get("client_id") or not game_config.get("client_secret"):
            raise ValueError(f"Missing OAuth configuration for {game_id}")
        
        # Generate PKCE for security (Bungie supports PKCE)
        state = secrets.token_urlsafe(16)
        session_id = secrets.token_urlsafe(16)
        
        # Store OAuth session
        self.oauth_sessions[session_id] = {
            "game_id": game_id,
            "user_id": user_id,
            "state": state,
            "platform": platform,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10)
        }
        
        # Special handling for Bungie's two-step OAuth flow
        if game_id == "destiny2":
            return await self.initiate_bungie_oauth(game_config, session_id, state)
        
        # Standard OAuth flow for other games
        pkce = self.generate_pkce()
        self.oauth_sessions[session_id]["code_verifier"] = pkce["code_verifier"]
        
        # Build authorization URL
        auth_params = {
            "response_type": "code",
            "client_id": game_config["client_id"],
            "redirect_uri": game_config["redirect_uri"],
            "scope": " ".join(game_config["scopes"]),
            "state": f"{session_id}:{state}",
            "code_challenge": pkce["code_challenge"],
            "code_challenge_method": pkce["code_challenge_method"]
        }
        
        auth_url = f"{game_config['auth_url']}?{urlencode(auth_params)}"
        
        print(f"🎮 RAGAR: Generated auth URL for {game_id}")
        return {
            "auth_url": auth_url,
            "state": state,
            "session_id": session_id
        }
        
    async def initiate_bungie_oauth(self, game_config: Dict[str, Any], session_id: str, state: str) -> Dict[str, Any]:
        """Initiate Bungie's special OAuth flow with platform selection"""
        print(f"🎮 RAGAR: Initiating Bungie OAuth flow")
        
        # Bungie's flow: JoinUp page -> OAuth/Authorize -> callback
        # The 'bru' parameter tells Bungie where to redirect after platform selection
        oauth_params = {
            "response_type": "code",
            "client_id": game_config["client_id"],
            "state": f"{session_id}:{state}",
            "scope": " ".join(game_config["scopes"])
        }
        
        # The bru (Bungie Redirect URI) parameter points to the OAuth authorize endpoint
        bru_url = f"{game_config['auth_url']}?{urlencode(oauth_params)}"
        
        # Build the JoinUp URL that includes the bru parameter
        join_params = {
            "client_id": game_config["client_id"],
            "state": f"{session_id}:{state}",
            "response_type": "code",
            "bru": bru_url
        }
        
        # The full URL that starts the Bungie OAuth flow
        auth_url = f"{game_config['join_url']}?{urlencode(join_params)}"
        
        print(f"🎮 RAGAR: Generated Bungie JoinUp URL")
        return {
            "auth_url": auth_url,
            "state": state,
            "session_id": session_id,
            "flow_type": "bungie_joinup"
        }
    
    async def initiate_steam_openid(self, user_id: str) -> Dict[str, Any]:
        """Initiate Steam OpenID authentication"""
        if not settings.steam_api_key:
            raise ValueError("Steam API key not configured")
        
        state = secrets.token_urlsafe(16)
        session_id = secrets.token_urlsafe(16)
        
        # Store Steam session
        self.oauth_sessions[session_id] = {
            "game_id": "steam",
            "user_id": user_id,
            "state": state,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10)
        }
        
        # Build Steam OpenID URL
        openid_params = {
            "openid.ns": "http://specs.openid.net/auth/2.0",
            "openid.mode": "checkid_setup",
            "openid.return_to": f"{settings.frontend_url}/auth/callback/steam?state={session_id}:{state}",
            "openid.realm": settings.frontend_url,
            "openid.identity": "http://specs.openid.net/auth/2.0/identifier_select",
            "openid.claimed_id": "http://specs.openid.net/auth/2.0/identifier_select"
        }
        
        auth_url = f"https://steamcommunity.com/openid/login?{urlencode(openid_params)}"
        
        print(f"🎮 RAGAR: Generated Steam OpenID URL")
        return {
            "auth_url": auth_url,
            "state": state,
            "session_id": session_id
        }
    
    async def handle_oauth_callback(
        self, 
        user_id: str, 
        game_id: str, 
        code: str, 
        state: str
    ) -> Optional[GameConnection]:
        """Handle OAuth callback and exchange code for tokens"""
        print(f"🎮 RAGAR: Handling OAuth callback for {game_id}")
        
        # Handle Steam OpenID callback
        if game_id == "steam":
            return await self.handle_steam_callback(user_id, state)
        
        # Parse state to get session ID
        try:
            session_id, expected_state = state.split(":", 1)
        except ValueError:
            raise ValueError("Invalid state parameter")
        
        # Verify session
        session = self.oauth_sessions.get(session_id)
        if not session:
            raise ValueError("Invalid or expired OAuth session")
        
        if session["state"] != expected_state:
            raise ValueError("State mismatch")
        
        if session["user_id"] != user_id:
            raise ValueError("User mismatch")
        
        if session["expires_at"] < datetime.now(timezone.utc):
            raise ValueError("OAuth session expired")
        
        # Exchange code for tokens
        try:
            tokens = await self.exchange_code_for_tokens(
                game_id, code, session["code_verifier"]
            )
            
            # Get user profile from game API
            user_profile = await self.get_user_profile(game_id, tokens["access_token"])
            
            # Create or update game connection
            connection = await self.save_game_connection(
                user_id, game_id, tokens, user_profile
            )
            
            # Clean up session
            del self.oauth_sessions[session_id]
            
            return connection
            
        except Exception as e:
            print(f"❌ RAGAR: OAuth callback error: {e}")
            raise ValueError(f"Failed to complete OAuth: {str(e)}")
    
    async def handle_steam_callback(self, user_id: str, state: str) -> Optional[GameConnection]:
        """Handle Steam OpenID callback"""
        # Parse state to get session ID
        try:
            session_id, expected_state = state.split(":", 1)
        except ValueError:
            raise ValueError("Invalid state parameter")
        
        # Verify session
        session = self.oauth_sessions.get(session_id)
        if not session:
            raise ValueError("Invalid or expired Steam session")
        
        if session["state"] != expected_state:
            raise ValueError("State mismatch")
        
        if session["user_id"] != user_id:
            raise ValueError("User mismatch")
        
        # For Steam OpenID, we would need to verify the response
        # This is a simplified implementation - in production, you'd verify the OpenID response
        
        # Get Steam user profile
        user_profile = await self.get_steam_user_profile(user_id)
        
        # Create fake tokens for Steam (it doesn't use OAuth tokens)
        fake_tokens = {
            "access_token": "steam_api_key",
            "token_type": "api_key"
        }
        
        # Create or update game connection
        connection = await self.save_game_connection(
            user_id, "steam", fake_tokens, user_profile
        )
        
        # Clean up session
        del self.oauth_sessions[session_id]
        
        return connection
    
    async def get_steam_user_profile(self, steam_id: str) -> Dict[str, Any]:
        """Get Steam user profile using Steam Web API"""
        if not settings.steam_api_key:
            raise ValueError("Steam API key not configured")
        
        # This is a simplified implementation
        # In a real implementation, you'd extract the Steam ID from the OpenID response
        url = f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/"
        params = {
            "key": settings.steam_api_key,
            "steamids": steam_id
        }
        
        response = await self.http_client.get(url, params=params)
        
        if response.status_code != 200:
            raise ValueError(f"Failed to get Steam profile: {response.text}")
        
        return response.json()
    
    async def exchange_code_for_tokens(
        self, 
        game_id: str, 
        code: str, 
        code_verifier: str
    ) -> Dict[str, Any]:
        """Exchange authorization code for access tokens"""
        game_config = self.supported_games[game_id]
        
        token_data = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": game_config["redirect_uri"],
            "client_id": game_config["client_id"],
            "code_verifier": code_verifier
        }
        
        # Some APIs require client secret in body, others in header
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        
        if game_id == "destiny2":
            # Bungie API requires client credentials in header
            auth = (game_config["client_id"], game_config["client_secret"])
            response = await self.http_client.post(
                game_config["token_url"],
                data=token_data,
                headers=headers,
                auth=auth
            )
        else:
            # Other APIs might require client_secret in body
            token_data["client_secret"] = game_config["client_secret"]
            response = await self.http_client.post(
                game_config["token_url"],
                data=token_data,
                headers=headers
            )
        
        if response.status_code != 200:
            raise ValueError(f"Token exchange failed: {response.text}")
        
        return response.json()
    
    async def get_user_profile(self, game_id: str, access_token: str) -> Dict[str, Any]:
        """Get user profile from game API"""
        game_config = self.supported_games[game_id]
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        # Add API key for Bungie
        if game_id == "destiny2" and game_config.get("api_key"):
            headers["X-API-Key"] = game_config["api_key"]
        
        response = await self.http_client.get(
            game_config["user_info_url"],
            headers=headers
        )
        
        if response.status_code != 200:
            raise ValueError(f"Failed to get user profile: {response.text}")
        
        return response.json()
    
    async def get_user_characters(self, user_id: str, game_id: str) -> List[Dict[str, Any]]:
        """Get user's characters for a specific game"""
        connection = await GameConnection.find_one({
            "user_id": user_id,
            "game_id": game_id,
            "is_active": True
        })
        
        if not connection:
            raise ValueError("No active connection found for this game")
        
        if connection.is_token_expired():
            # Try to refresh token
            await self.refresh_access_token(connection)
        
        game_config = self.supported_games[game_id]
        
        headers = {
            "Authorization": f"Bearer {connection.access_token}",
            "Content-Type": "application/json"
        }
        
        # Add API key for Bungie
        if game_id == "destiny2" and game_config.get("api_key"):
            headers["X-API-Key"] = game_config["api_key"]
        
        # Build characters URL (may need user profile data)
        characters_url = game_config["characters_url"]
        if game_id == "destiny2" and connection.user_profile:
            # For Destiny 2, we need membership info
            memberships = connection.user_profile.get("Response", {}).get("destinyMemberships", [])
            if memberships:
                membership = memberships[0]  # Take first membership
                characters_url = characters_url.format(
                    membershipType=membership["membershipType"],
                    destinyMembershipId=membership["membershipId"]
                )
                characters_url += "?components=200"  # Characters component
        
        response = await self.http_client.get(characters_url, headers=headers)
        
        if response.status_code != 200:
            raise ValueError(f"Failed to get characters: {response.text}")
        
        characters_data = response.json()
        
        # Update connection with latest character data
        connection.characters = [characters_data]
        connection.last_sync = datetime.now(timezone.utc)
        connection.last_updated = datetime.now(timezone.utc)
        await connection.save()
        
        return [characters_data]
    
    async def save_game_connection(
        self,
        user_id: str,
        game_id: str,
        tokens: Dict[str, Any],
        user_profile: Dict[str, Any]
    ) -> GameConnection:
        """Save or update game connection"""
        game_config = self.supported_games[game_id]

        # Resolve canonical UUID game_id from slug
        resolved_game_id = await self._resolve_game_id_from_slug(game_id)
        
        # Calculate token expiration
        expires_at = None
        if "expires_in" in tokens:
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=tokens["expires_in"])
        
        # Check for existing connection
        existing = await GameConnection.find_one({
            "user_id": user_id,
            "game_id": resolved_game_id
        })
        
        if existing:
            # Update existing connection
            existing.access_token = tokens.get("access_token")
            existing.refresh_token = tokens.get("refresh_token")
            existing.token_type = tokens.get("token_type", "Bearer")
            existing.expires_at = expires_at
            existing.user_profile = user_profile
            existing.last_sync = datetime.now(timezone.utc)
            existing.last_updated = datetime.now(timezone.utc)
            existing.is_active = True
            existing.game_slug = game_id
            await existing.save()
            # Also mirror reference into the user's linked_games map
            try:
                from ..db.models import User
                user = await User.get(user_id)
                if user:
                    user.linked_games[game_id] = str(existing.id)
                    await user.save()
            except Exception:
                pass
            return existing
        else:
            # Create new connection
            connection = GameConnection(
                user_id=user_id,
                game_id=resolved_game_id,
                platform=None,
                access_token=tokens.get("access_token"),
                refresh_token=tokens.get("refresh_token"),
                token_type=tokens.get("token_type", "Bearer"),
                expires_at=expires_at,
                user_profile=user_profile,
                last_sync=datetime.now(timezone.utc),
                game_slug=game_id
            )
            await connection.save()
            # Also mirror reference into the user's linked_games map
            try:
                from ..db.models import User
                user = await User.get(user_id)
                if user:
                    user.linked_games[resolved_game_id] = str(connection.id)
                    await user.save()
            except Exception:
                pass
            return connection

    async def _resolve_game_id_from_slug(self, slug: str) -> str:
        """Return canonical Game.game_id (uuid string) for a given slug; if not found, return slug (fallback)."""
        try:
            game = await Game.find_one({"slug": slug})
            if game and game.game_id:
                return game.game_id
        except Exception:
            pass
        # Fallback to slug to avoid blocking; ideally seed games first
        return slug
    
    async def refresh_access_token(self, connection: GameConnection) -> None:
        """Refresh access token for a game connection"""
        if not connection.refresh_token:
            raise ValueError("No refresh token available")
        
        game_config = self.supported_games[connection.game_id]
        
        token_data = {
            "grant_type": "refresh_token",
            "refresh_token": connection.refresh_token,
            "client_id": game_config["client_id"],
            "client_secret": game_config["client_secret"]
        }
        
        response = await self.http_client.post(
            game_config["token_url"],
            data=token_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        
        if response.status_code != 200:
            raise ValueError("Failed to refresh token")
        
        tokens = response.json()
        
        # Update connection
        connection.access_token = tokens["access_token"]
        if "refresh_token" in tokens:
            connection.refresh_token = tokens["refresh_token"]
        if "expires_in" in tokens:
            connection.expires_at = datetime.now(timezone.utc) + timedelta(seconds=tokens["expires_in"])
        
        await connection.save()
    
    async def disconnect_game_account(self, user_id: str, game_id: str) -> bool:
        """Disconnect a gaming account"""
        connection = await GameConnection.find_one({
            "user_id": user_id,
            "game_id": game_id
        })
        
        if connection:
            connection.is_active = False
            await connection.save()
            return True
        
        return False
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.http_client.aclose() 