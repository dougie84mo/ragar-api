from typing import Dict, Any, Optional, List
from datetime import datetime, timezone

from ..db.models import User
from .auth_service import AuthService
from ..utils.validators import (
    validate_email, 
    validate_phone, 
    validate_boolean,
    validate_choice,
    PROFILE_VISIBILITY_OPTIONS
)

class UserService:
    """RAGAR User Service - Python Edition"""
    
    def __init__(self):
        self.auth_service = AuthService()
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        try:
            return await User.get(user_id)
        except Exception:
            return None
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return await User.find_one({"email": email})
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return await User.find_one({"username": username})
    
    async def update_user_profile(
        self, 
        user_id: str, 
        updates: Dict[str, Any]
    ) -> Optional[User]:
        """Update user profile information including nested Profile and GamingProfile"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Handle email update with validation
        if "email" in updates and updates["email"] != user.email:
            new_email = updates["email"]
            # Validate email format
            is_valid, error = validate_email(new_email)
            if not is_valid:
                raise ValueError(f"Email validation error: {error}")
            # Check if email is already taken
            existing_user = await self.get_user_by_email(new_email)
            if existing_user and str(existing_user.id) != user_id:
                raise ValueError("This email address is already registered to another account. Please use a different email address.")
            user.email = new_email
        
        # Handle username update with validation
        if "username" in updates and updates["username"] != user.username:
            new_username = updates["username"]
            # Check if username is already taken
            existing_user = await self.get_user_by_username(new_username)
            if existing_user and str(existing_user.id) != user_id:
                raise ValueError("Username is already taken")
            user.username = new_username
        
        # Update top-level user fields (map camelCase to snake_case)
        if "firstName" in updates:
            user.first_name = updates["firstName"]
        if "lastName" in updates:
            user.last_name = updates["lastName"]
        if "avatarUrl" in updates:
            user.avatar_url = updates.get("avatarUrl")
        
        # Legacy support for snake_case
        if "first_name" in updates:
            user.first_name = updates["first_name"]
        if "last_name" in updates:
            user.last_name = updates["last_name"]
        if "avatar_url" in updates:
            user.avatar_url = updates.get("avatar_url")
        
        # Update Profile nested object
        if "profile" in updates and isinstance(updates["profile"], dict):
            profile_data = updates["profile"]
            # Convert camelCase to snake_case for Python model
            field_mapping = {
                "displayName": "display_name",
                "avatarThumb": "avatar_thumb",
                "avatarFull": "avatar_full",
                "favoriteClass": "favorite_class",
                "socialLinks": "social_links",
                "profileBanner": "profile_banner"
            }
            
            for key, value in profile_data.items():
                # Map camelCase to snake_case
                python_key = field_mapping.get(key, key)
                if hasattr(user.profile, python_key):
                    setattr(user.profile, python_key, value)
        
        # Update GamingProfile nested object
        if "gamingProfile" in updates and isinstance(updates["gamingProfile"], dict):
            gaming_data = updates["gamingProfile"]
            # Convert camelCase to snake_case
            field_mapping = {
                "favoriteGame": "favorite_game",
                "favoriteGames": "favorite_games",
                "skillLevel": "skill_level",
                "gamingHoursPerWeek": "gaming_hours_per_week",
                "preferredGenres": "preferred_genres",
                "streamingPlatforms": "streaming_platforms"
            }
            
            for key, value in gaming_data.items():
                python_key = field_mapping.get(key, key)
                if hasattr(user.gaming_profile, python_key):
                    setattr(user.gaming_profile, python_key, value)
        
        # Backward compatibility: Update legacy fields
        if "gaming_profiles" in updates:
            user.gaming_profiles = updates["gaming_profiles"]
        if "favorited_games" in updates:
            user.favorited_games = updates["favorited_games"]
        if "linked_games" in updates:
            user.linked_games = updates["linked_games"]
        
        await user.save()
        return user
    
    async def update_preferred_games(
        self, 
        user_id: str, 
        game_ids: List[str]
    ) -> Optional[User]:
        """Update user's preferred games"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Now mapped to favorited_games (uuid list)
        user.favorited_games = game_ids
        await user.save()
        return user
    
    async def deactivate_user(self, user_id: str) -> bool:
        """Deactivate user account"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_active = False
        await user.save()
        return True
    
    async def activate_user(self, user_id: str) -> bool:
        """Activate user account"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_active = True
        await user.save()
        return True
    
    async def verify_email(self, user_id: str) -> bool:
        """Mark user email as verified"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_verified = True
        await user.save()
        return True
    
    async def change_password(
        self, 
        user_id: str, 
        current_password: str, 
        new_password: str
    ) -> bool:
        """Change user password"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        # Verify current password
        if not self.auth_service.verify_password(current_password, user.password):
            raise ValueError("Current password is incorrect")
        
        # Validate new password
        if not self.auth_service.validate_password(new_password):
            raise ValueError(
                "New password must be at least 8 characters with uppercase, "
                "lowercase, number, and special character"
            )
        
        # Hash and save new password
        user.password = self.auth_service.hash_password(new_password)
        await user.save()
        return True
    
    async def update_user_role(
        self, 
        user_id: str, 
        new_role: str,
        admin_user_id: str = None
    ) -> Optional[User]:
        """Update user role (admin operation)"""
        from ..db.models import UserRole
        
        # If admin_user_id provided, verify admin access
        if admin_user_id:
            admin_user = await self.get_user_by_id(admin_user_id)
            if not admin_user or admin_user.role != UserRole.ADMIN:
                raise ValueError("Admin access required to change user roles")
        
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Validate role
        try:
            role_enum = UserRole(new_role)
        except ValueError:
            raise ValueError(f"Invalid role: {new_role}. Valid roles: {[r.value for r in UserRole]}")
        
        user.role = role_enum
        await user.save()
        return user
    
    async def get_user_stats(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user statistics and gaming data"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Get connected games count
        from ..db.models import GameConnection
        connected_games = await GameConnection.find({
            "user_id": user_id,
            "is_active": True
        }).count()
        
        return {
            "user_id": str(user.id),
            "username": user.username,
            "email": user.email,
            "role": user.role.value,
            "joined_date": user.created_at,
            "last_login": user.last_login,
            "connected_games": connected_games,
            "preferred_games": user.favorited_games,
            "gaming_profiles": user.gaming_profiles,
            "is_verified": user.is_verified,
            "is_active": user.is_active
        }
    
    # Game Collection Management Methods
    
    async def add_to_game_collection(self, user_id: str, collection_data: Dict[str, Any]) -> Optional[User]:
        """Add a game to user's collection with metadata"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        from ..db.models import GameCollectionEntry
        
        game_id = collection_data.get("gameId")
        if not game_id:
            raise ValueError("gameId is required")
        
        # Check if game is already in collection
        existing_entry = next((entry for entry in user.collected_games if entry.game_id == game_id), None)
        if existing_entry:
            raise ValueError("Game is already in collection")
        
        # Create new collection entry
        new_entry = GameCollectionEntry(
            game_id=game_id,
            personal_notes=collection_data.get("personalNotes"),
            user_prompt_name=collection_data.get("userPromptName"),
            priority=collection_data.get("priority", 1),
            date_added=datetime.now(timezone.utc)
        )
        
        user.collected_games.append(new_entry)
        await user.save()
        return user
    
    async def update_game_collection_entry(self, user_id: str, update_data: Dict[str, Any]) -> Optional[User]:
        """Update an existing game collection entry"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        game_id = update_data.get("gameId")
        if not game_id:
            raise ValueError("gameId is required")
        
        # Find the entry to update
        entry_index = next((i for i, entry in enumerate(user.collected_games) if entry.game_id == game_id), None)
        if entry_index is None:
            raise ValueError("Game not found in collection")
        
        # Update the entry
        entry = user.collected_games[entry_index]
        if "personalNotes" in update_data:
            entry.personal_notes = update_data["personalNotes"]
        if "userPromptName" in update_data:
            entry.user_prompt_name = update_data["userPromptName"]
        if "priority" in update_data:
            entry.priority = update_data["priority"]
        if "isActive" in update_data:
            entry.is_active = update_data["isActive"]
        
        await user.save()
        return user
    
    async def remove_from_game_collection(self, user_id: str, game_id: str) -> Optional[User]:
        """Remove a game from user's collection"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Find and remove the entry
        original_count = len(user.collected_games)
        user.collected_games = [entry for entry in user.collected_games if entry.game_id != game_id]
        
        if len(user.collected_games) == original_count:
            raise ValueError("Game not found in collection")
        
        await user.save()
        return user
    
    # Settings Management Methods
    
    async def update_security_settings(self, user_id: str, settings_data: Dict[str, Any]) -> Optional[User]:
        """Update user security settings with validation"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Validate boolean for twoFactorEnabled
        if "twoFactorEnabled" in settings_data:
            is_valid, error = validate_boolean(settings_data["twoFactorEnabled"])
            if not is_valid:
                raise ValueError(f"Two-factor enabled validation error: {error}")
            user.settings.security.two_factor_enabled = settings_data["twoFactorEnabled"]
        
        # Validate boolean for loginNotifications
        if "loginNotifications" in settings_data:
            is_valid, error = validate_boolean(settings_data["loginNotifications"])
            if not is_valid:
                raise ValueError(f"Login notifications validation error: {error}")
            user.settings.security.login_notifications = settings_data["loginNotifications"]
        
        await user.save()
        return user
    
    async def update_notification_settings(self, user_id: str, settings_data: Dict[str, Any]) -> Optional[User]:
        """Update user notification settings with validation"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Validate all boolean notification settings
        boolean_fields = [
            ("emailNotifications", "email_notifications"),
            ("pushNotifications", "push_notifications"),
            ("smsNotifications", "sms_notifications"),
            ("gameUpdates", "game_updates"),
            ("weeklyDigest", "weekly_digest"),
            ("marketingEmails", "marketing_emails"),
            ("soundEnabled", "sound_enabled")
        ]
        
        for camel_case, snake_case in boolean_fields:
            if camel_case in settings_data:
                is_valid, error = validate_boolean(settings_data[camel_case])
                if not is_valid:
                    raise ValueError(f"{camel_case} validation error: {error}")
                setattr(user.settings.notifications, snake_case, settings_data[camel_case])
        
        await user.save()
        return user
    
    async def update_communication_settings(self, user_id: str, settings_data: Dict[str, Any]) -> Optional[User]:
        """Update user communication settings with validation"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Validate and update email if provided
        if "emailAddress" in settings_data:
            new_email = settings_data["emailAddress"]
            if new_email != user.email:
                # Validate email format
                is_valid, error = validate_email(new_email)
                if not is_valid:
                    raise ValueError(f"Email validation error: {error}")
                # Check if email is already taken
                existing_user = await self.get_user_by_email(new_email)
                if existing_user and str(existing_user.id) != user_id:
                    raise ValueError("This email address is already registered to another account. Please use a different email address.")
                user.email = new_email
        
        # Validate phone number if provided
        if "phoneNumber" in settings_data:
            phone = settings_data["phoneNumber"]
            is_valid, error = validate_phone(phone)
            if not is_valid:
                raise ValueError(f"Phone validation error: {error}")
            
            # Check for duplicate phone number if not empty
            if phone and phone.strip():
                existing_user = await User.find_one({"settings.communication.phone_number": phone})
                if existing_user and str(existing_user.id) != user_id:
                    raise ValueError("This phone number is already registered to another account. Please use a different phone number.")
            
            user.settings.communication.phone_number = phone
        
        # Validate boolean for smsEnabled
        if "smsEnabled" in settings_data:
            is_valid, error = validate_boolean(settings_data["smsEnabled"])
            if not is_valid:
                raise ValueError(f"SMS enabled validation error: {error}")
            user.settings.communication.sms_enabled = settings_data["smsEnabled"]
        
        await user.save()
        return user
    
    async def update_privacy_settings(self, user_id: str, settings_data: Dict[str, Any]) -> Optional[User]:
        """Update user privacy settings with validation"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Validate profile visibility choice
        if "profileVisibility" in settings_data:
            is_valid, error = validate_choice(
                settings_data["profileVisibility"], 
                PROFILE_VISIBILITY_OPTIONS
            )
            if not is_valid:
                raise ValueError(f"Profile visibility validation error: {error}")
            user.settings.privacy.profile_visibility = settings_data["profileVisibility"]
        
        # Validate boolean for dataSharing
        if "dataSharing" in settings_data:
            is_valid, error = validate_boolean(settings_data["dataSharing"])
            if not is_valid:
                raise ValueError(f"Data sharing validation error: {error}")
            user.settings.privacy.data_sharing = settings_data["dataSharing"]
        
        # Validate boolean for analyticsOptOut
        if "analyticsOptOut" in settings_data:
            is_valid, error = validate_boolean(settings_data["analyticsOptOut"])
            if not is_valid:
                raise ValueError(f"Analytics opt-out validation error: {error}")
            user.settings.privacy.analytics_opt_out = settings_data["analyticsOptOut"]
        
        await user.save()
        return user 