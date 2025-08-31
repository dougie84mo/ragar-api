"""Game Provider Service for managing authentication providers and platform integrations."""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import logging
from urllib.parse import urlencode, parse_qs
import secrets
import base64
import hashlib

from ..db.models import GameProvider, ProviderConnection, Game, User, ConnectionType, ProviderType

logger = logging.getLogger(__name__)

class GameProviderService:
    """Service for managing game providers and their authentication configurations."""
    
    @staticmethod
    async def get_all_providers(provider_type: Optional[str] = None, active_only: bool = True) -> List[GameProvider]:
        """Get all game providers, optionally filtered by type."""
        query = {}
        if active_only:
            query["is_active"] = True
        if provider_type:
            query["provider_type"] = provider_type
            
        return await GameProvider.find(query).to_list()
    
    @staticmethod
    async def get_provider_by_id(provider_id: str) -> Optional[GameProvider]:
        """Get a provider by ID."""
        return await GameProvider.find_one({"provider_id": provider_id})
    
    @staticmethod
    async def get_provider_by_slug(slug: str) -> Optional[GameProvider]:
        """Get a provider by slug."""
        return await GameProvider.find_one({"slug": slug})
    
    @staticmethod
    async def create_provider(provider_data: Dict[str, Any], created_by: str) -> GameProvider:
        """Create a new game provider."""
        provider_data["created_by"] = created_by
        provider_data["created_at"] = datetime.utcnow()
        provider_data["updated_at"] = datetime.utcnow()
        
        # Generate slug if not provided
        if "slug" not in provider_data:
            provider_data["slug"] = provider_data["name"].lower().replace(" ", "-")
        
        provider = GameProvider(**provider_data)
        await provider.save()
        return provider
    
    @staticmethod
    async def update_provider(provider_id: str, update_data: Dict[str, Any]) -> Optional[GameProvider]:
        """Update an existing provider."""
        provider = await GameProviderService.get_provider_by_id(provider_id)
        if not provider:
            return None
            
        update_data["updated_at"] = datetime.utcnow()
        
        # Update the provider
        for key, value in update_data.items():
            if hasattr(provider, key):
                setattr(provider, key, value)
        
        await provider.save()
        return provider
    
    @staticmethod
    async def delete_provider(provider_id: str) -> bool:
        """Soft delete a provider by setting is_active to False."""
        provider = await GameProviderService.get_provider_by_id(provider_id)
        if not provider:
            return False
            
        provider.is_active = False
        provider.updated_at = datetime.utcnow()
        await provider.save()
        return True
    
    @staticmethod
    async def test_provider_connection(provider_id: str) -> Dict[str, Any]:
        """Test a provider's connection configuration."""
        provider = await GameProviderService.get_provider_by_id(provider_id)
        if not provider:
            return {"success": False, "error": "Provider not found"}
        
        if provider.connection_type == ConnectionType.DISABLED:
            return {"success": False, "error": "Provider is disabled"}
        
        try:
            # Basic validation of OAuth configuration
            if provider.connection_type in [ConnectionType.OAUTH2, ConnectionType.OAUTH21_PKCE, ConnectionType.OPENID]:
                if not provider.oauth_config:
                    return {"success": False, "error": "OAuth configuration missing"}
                
                oauth_config = provider.oauth_config
                required_fields = ["client_id", "auth_url", "token_url"]
                
                for field in required_fields:
                    if not oauth_config.get(field):
                        return {"success": False, "error": f"Missing required OAuth field: {field}"}
            
            # Update test status
            provider.last_tested = datetime.utcnow()
            provider.test_status = "success"
            await provider.save()
            
            return {
                "success": True, 
                "message": f"Provider {provider.name} configuration is valid",
                "tested_at": provider.last_tested.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Provider test failed for {provider_id}: {str(e)}")
            
            # Update test status
            provider.last_tested = datetime.utcnow()
            provider.test_status = "failed"
            await provider.save()
            
            return {"success": False, "error": str(e)}
    
    @staticmethod
    async def get_supported_platforms() -> List[str]:
        """Get list of all supported platforms from active providers."""
        providers = await GameProvider.find({"is_active": True, "provider_type": ProviderType.PLATFORM}).to_list()
        platforms = []
        for provider in providers:
            if provider.supported_platforms:
                platforms.extend(provider.supported_platforms)
        return list(set(platforms))  # Remove duplicates
    
    @staticmethod
    async def get_providers_for_game(game_id: str) -> List[GameProvider]:
        """Get all providers that support a specific game."""
        game = await Game.get(game_id)
        if not game:
            return []
        
        provider_ids = []
        if game.primary_provider_id:
            provider_ids.append(game.primary_provider_id)
        if game.platform_providers:
            provider_ids.extend(game.platform_providers)
        if game.data_providers:
            provider_ids.extend(game.data_providers)
        
        if not provider_ids:
            return []
        
        return await GameProvider.find({"provider_id": {"$in": provider_ids}, "is_active": True}).to_list()
    
    @staticmethod
    def generate_oauth_state() -> str:
        """Generate a secure random state parameter for OAuth flows."""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def generate_pkce_challenge() -> Dict[str, str]:
        """Generate PKCE code verifier and challenge for OAuth 2.1."""
        # Generate code verifier (43-128 characters)
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
        
        # Generate code challenge (SHA256 hash of verifier)
        challenge_bytes = hashlib.sha256(code_verifier.encode('utf-8')).digest()
        code_challenge = base64.urlsafe_b64encode(challenge_bytes).decode('utf-8').rstrip('=')
        
        return {
            "code_verifier": code_verifier,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256"
        }
    
    @staticmethod
    async def build_auth_url(provider_id: str, redirect_uri: str, user_id: str, scopes: Optional[List[str]] = None) -> Dict[str, Any]:
        """Build OAuth authorization URL for a provider."""
        provider = await GameProviderService.get_provider_by_id(provider_id)
        if not provider or not provider.is_active:
            return {"success": False, "error": "Provider not found or inactive"}
        
        if provider.connection_type == ConnectionType.DISABLED:
            return {"success": False, "error": "Provider authentication is disabled"}
        
        if not provider.oauth_config:
            return {"success": False, "error": "Provider OAuth configuration missing"}
        
        oauth_config = provider.oauth_config
        
        # Generate state parameter
        state = GameProviderService.generate_oauth_state()
        
        # Build base parameters
        params = {
            "client_id": oauth_config["client_id"],
            "redirect_uri": redirect_uri,
            "state": state,
            "response_type": "code"
        }
        
        # Add scopes
        if scopes:
            params["scope"] = " ".join(scopes)
        elif provider.oauth_config.get("default_scopes"):
            params["scope"] = " ".join(provider.oauth_config["default_scopes"])
        
        # Add PKCE for OAuth 2.1
        pkce_data = None
        if provider.connection_type == ConnectionType.OAUTH21_PKCE:
            pkce_data = GameProviderService.generate_pkce_challenge()
            params["code_challenge"] = pkce_data["code_challenge"]
            params["code_challenge_method"] = pkce_data["code_challenge_method"]
        
        # Build authorization URL
        auth_url = f"{oauth_config['auth_url']}?{urlencode(params)}"
        
        return {
            "success": True,
            "auth_url": auth_url,
            "state": state,
            "pkce_data": pkce_data,
            "provider_name": provider.name
        }

    @staticmethod
    async def get_games_by_provider(provider_id: str) -> List[Game]:
        """Get all games associated with a provider."""
        games = await Game.find({
            "$or": [
                {"primary_provider_id": provider_id},
                {"platform_providers": provider_id},
                {"data_providers": provider_id}
            ]
        }).to_list()
        
        return games
