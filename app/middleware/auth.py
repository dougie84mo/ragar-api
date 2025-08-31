from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional

from ..services.auth_service import AuthService
from ..db.models import User

# Security scheme for JWT tokens
security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Optional[User]:
    """Get current authenticated user from JWT token"""
    
    auth_service = AuthService()
    
    try:
        # Extract token from Authorization header
        token = credentials.credentials
        
        # Get user from token
        user = await auth_service.get_user_from_token(token)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return user
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Optional[User]:
    """Get current user if authenticated, None otherwise (optional auth)"""
    
    if not credentials:
        return None
    
    auth_service = AuthService()
    
    try:
        token = credentials.credentials
        user = await auth_service.get_user_from_token(token)
        return user
    except Exception:
        return None

def create_auth_context(user: Optional[User]) -> dict:
    """Create GraphQL context with authenticated user"""
    return {
        "user": user,
        "is_authenticated": user is not None
    } 