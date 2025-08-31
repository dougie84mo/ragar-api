"""
Database Administration Service

Python-based database management tools to replace MongoDB JavaScript commands.
Provides safe, audited operations for user management and system administration.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from ..db.models import User, UserRole, GameConnection, TrainingDataset, AdminActivity

class DatabaseAdminService:
    """Python-based database administration service"""
    
    def __init__(self):
        pass
    
    # ==================== USER MANAGEMENT ====================
    
    async def list_users(
        self, 
        role: Optional[UserRole] = None,
        active_only: bool = True,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List users with optional filtering"""
        
        query = {}
        if role:
            query["role"] = role
        if active_only:
            query["is_active"] = True
        
        users = await User.find(query).limit(limit).to_list()
        return [user.get_safe_data() for user in users]
    
    async def find_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Find user by email address"""
        user = await User.find_one({"email": email})
        return user.get_safe_data() if user else None
    
    async def find_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Find user by username"""
        user = await User.find_one({"username": username})
        return user.get_safe_data() if user else None
    
    async def promote_user_to_admin(
        self, 
        user_email: str,
        admin_user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Promote user to admin role"""
        
        # Check if this is bootstrap mode (no admins exist)
        admin_count = await User.find({"role": UserRole.ADMIN}).count()
        is_bootstrap = admin_count == 0
        
        # If not bootstrap, verify admin permissions
        if not is_bootstrap and admin_user_id:
            admin_user = await User.get(admin_user_id)
            if not admin_user or admin_user.role != UserRole.ADMIN:
                raise ValueError("Admin access required to promote users")
        
        # Find target user
        user = await User.find_one({"email": user_email})
        if not user:
            raise ValueError(f"User not found: {user_email}")
        
        # Check if already admin
        if user.role == UserRole.ADMIN:
            return {
                "success": True,
                "message": f"User {user.username} is already an ADMIN",
                "user": user.get_safe_data(),
                "was_bootstrap": False
            }
        
        # Promote to admin
        old_role = user.role.value
        user.role = UserRole.ADMIN
        await user.save()
        
        # Log the action
        if admin_user_id:
            await self._log_admin_action(
                admin_user_id,
                "promote_user",
                "user",
                str(user.id),
                user.username,
                {"old_role": old_role, "new_role": "ADMIN", "target_email": user_email}
            )
        
        return {
            "success": True,
            "message": f"User {user.username} promoted to ADMIN",
            "user": user.get_safe_data(),
            "was_bootstrap": is_bootstrap
        }
    
    async def demote_admin_to_user(
        self, 
        user_email: str,
        admin_user_id: str
    ) -> Dict[str, Any]:
        """Demote admin to regular user (requires admin permissions)"""
        
        # Verify admin permissions
        admin_user = await User.get(admin_user_id)
        if not admin_user or admin_user.role != UserRole.ADMIN:
            raise ValueError("Admin access required to demote users")
        
        # Find target user
        user = await User.find_one({"email": user_email})
        if not user:
            raise ValueError(f"User not found: {user_email}")
        
        # Prevent self-demotion
        if str(user.id) == admin_user_id:
            raise ValueError("Cannot demote yourself")
        
        # Check if user is admin
        if user.role != UserRole.ADMIN:
            return {
                "success": True,
                "message": f"User {user.username} is not an admin",
                "user": user.get_safe_data()
            }
        
        # Ensure at least one admin remains
        admin_count = await User.find({"role": UserRole.ADMIN}).count()
        if admin_count <= 1:
            raise ValueError("Cannot demote the last admin user")
        
        # Demote to user
        user.role = UserRole.USER
        await user.save()
        
        # Log the action
        await self._log_admin_action(
            admin_user_id,
            "demote_user",
            "user",
            str(user.id),
            user.username,
            {"old_role": "ADMIN", "new_role": "USER", "target_email": user_email}
        )
        
        return {
            "success": True,
            "message": f"User {user.username} demoted to USER",
            "user": user.get_safe_data()
        }
    
    async def deactivate_user(
        self, 
        user_email: str,
        admin_user_id: str
    ) -> Dict[str, Any]:
        """Deactivate user account"""
        
        # Verify admin permissions
        admin_user = await User.get(admin_user_id)
        if not admin_user or admin_user.role != UserRole.ADMIN:
            raise ValueError("Admin access required to deactivate users")
        
        # Find target user
        user = await User.find_one({"email": user_email})
        if not user:
            raise ValueError(f"User not found: {user_email}")
        
        # Prevent self-deactivation
        if str(user.id) == admin_user_id:
            raise ValueError("Cannot deactivate yourself")
        
        # Deactivate
        user.is_active = False
        await user.save()
        
        # Log the action
        await self._log_admin_action(
            admin_user_id,
            "deactivate_user",
            "user",
            str(user.id),
            user.username,
            {"target_email": user_email}
        )
        
        return {
            "success": True,
            "message": f"User {user.username} deactivated",
            "user": user.get_safe_data()
        }
    
    async def activate_user(
        self, 
        user_email: str,
        admin_user_id: str
    ) -> Dict[str, Any]:
        """Activate user account"""
        
        # Verify admin permissions
        admin_user = await User.get(admin_user_id)
        if not admin_user or admin_user.role != UserRole.ADMIN:
            raise ValueError("Admin access required to activate users")
        
        # Find target user
        user = await User.find_one({"email": user_email})
        if not user:
            raise ValueError(f"User not found: {user_email}")
        
        # Activate
        user.is_active = True
        await user.save()
        
        # Log the action
        await self._log_admin_action(
            admin_user_id,
            "activate_user",
            "user",
            str(user.id),
            user.username,
            {"target_email": user_email}
        )
        
        return {
            "success": True,
            "message": f"User {user.username} activated",
            "user": user.get_safe_data()
        }
    
    # ==================== SYSTEM STATS ====================
    
    async def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        
        # User stats
        total_users = await User.find().count()
        active_users = await User.find({"is_active": True}).count()
        admin_users = await User.find({"role": UserRole.ADMIN}).count()
        verified_users = await User.find({"email_verified": True}).count()
        
        # Connection stats
        total_connections = await GameConnection.find().count()
        active_connections = await GameConnection.find({"is_active": True}).count()
        
        # Training data stats
        total_datasets = await TrainingDataset.find().count()
        active_datasets = await TrainingDataset.find({"status": "active"}).count()
        
        # Admin activity stats
        total_admin_actions = await AdminActivity.find().count()
        recent_actions = await AdminActivity.find({}).sort("-timestamp").limit(5).to_list()
        
        return {
            "users": {
                "total": total_users,
                "active": active_users,
                "admins": admin_users,
                "verified": verified_users
            },
            "connections": {
                "total": total_connections,
                "active": active_connections
            },
            "training_data": {
                "total_datasets": total_datasets,
                "active_datasets": active_datasets
            },
            "admin_activity": {
                "total_actions": total_admin_actions,
                "recent_actions": [
                    {
                        "action": action.action,
                        "resource_type": action.resource_type,
                        "resource_name": action.resource_name,
                        "timestamp": action.timestamp.isoformat()
                    }
                    for action in recent_actions
                ]
            }
        }
    
    async def cleanup_inactive_tokens(self, days_old: int = 30) -> Dict[str, Any]:
        """Clean up old inactive tokens and sessions"""
        from datetime import timedelta
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        
        # Find and deactivate old game connections
        old_connections = await GameConnection.find({
            "last_updated": {"$lt": cutoff_date},
            "is_active": True
        }).to_list()
        
        cleaned_count = 0
        for conn in old_connections:
            conn.is_active = False
            await conn.save()
            cleaned_count += 1
        
        return {
            "success": True,
            "cleaned_connections": cleaned_count,
            "cutoff_date": cutoff_date.isoformat()
        }
    
    # ==================== HELPER METHODS ====================
    
    async def _log_admin_action(
        self,
        admin_user_id: str,
        action: str,
        resource_type: str,
        resource_id: str = None,
        resource_name: str = None,
        details: Dict[str, Any] = None
    ):
        """Log admin action for audit trail"""
        activity = AdminActivity(
            user_id=admin_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=resource_name,
            details=details or {}
        )
        await activity.save()