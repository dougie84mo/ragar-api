from typing import Dict, Any, Optional, List
from datetime import datetime, timezone

from ..db.models import User
from .auth_service import AuthService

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
        """Update user profile information"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Update allowed fields
        allowed_fields = [
            "first_name", "last_name", "avatar_url",
            "gaming_profiles", "favorited_games", "linked_games"
        ]
        
        for field, value in updates.items():
            if field in allowed_fields and hasattr(user, field):
                setattr(user, field, value)
        
        user.updated_at = datetime.now(timezone.utc)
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
        user.updated_at = datetime.now(timezone.utc)
        await user.save()
        return user
    
    async def deactivate_user(self, user_id: str) -> bool:
        """Deactivate user account"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_active = False
        user.updated_at = datetime.now(timezone.utc)
        await user.save()
        return True
    
    async def activate_user(self, user_id: str) -> bool:
        """Activate user account"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_active = True
        user.updated_at = datetime.now(timezone.utc)
        await user.save()
        return True
    
    async def verify_email(self, user_id: str) -> bool:
        """Mark user email as verified"""
        user = await self.get_user_by_id(user_id)
        if not user:
            return False
        
        user.is_verified = True
        user.updated_at = datetime.now(timezone.utc)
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
        user.updated_at = datetime.now(timezone.utc)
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
        user.updated_at = datetime.now(timezone.utc)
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