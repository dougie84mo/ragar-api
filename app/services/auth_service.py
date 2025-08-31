import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from passlib.context import CryptContext
from jose import jwt, JWTError
from pydantic import EmailStr

from ..config import settings
from ..db.models import User, GameProvider

class AuthService:
    """RAGAR Authentication Service - Python Edition"""
    
    def __init__(self):
        # Password hashing context (replaces bcrypt)
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        
        # JWT configuration
        self.jwt_secret = settings.jwt_secret
        self.jwt_expires_in = settings.jwt_expires_in
        self.jwt_algorithm = "HS256"
        
        # Reset token expiry (1 hour)
        self.reset_token_expiry = timedelta(hours=1)
    
    def generate_token(self, user: User) -> str:
        """Generate JWT token for user"""
        # Convert expires_in string to timedelta
        if self.jwt_expires_in.endswith('d'):
            days = int(self.jwt_expires_in[:-1])
            expire = datetime.now(timezone.utc) + timedelta(days=days)
        elif self.jwt_expires_in.endswith('h'):
            hours = int(self.jwt_expires_in[:-1])
            expire = datetime.now(timezone.utc) + timedelta(hours=hours)
        else:
            # Default to 7 days
            expire = datetime.now(timezone.utc) + timedelta(days=7)
        
        payload = {
            "sub": str(user.id),  # JWT standard uses 'sub' for subject (user ID)
            "email": user.email,
            "username": user.username,
            "role": user.role.value,  # Use actual user role from database
            "exp": expire,
            "iat": datetime.now(timezone.utc)
        }
        
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(
                token, 
                self.jwt_secret, 
                algorithms=[self.jwt_algorithm]
            )
            return payload
        except JWTError as e:
            raise ValueError("Invalid or expired token") from e
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt"""
        return self.pwd_context.hash(password)
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return self.pwd_context.verify(password, hashed_password)
    
    def validate_password(self, password: str) -> bool:
        """Validate password strength"""
        if len(password) < 8:
            return False
        
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    async def register_user(
        self,
        email: EmailStr,
        username: str,
        password: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Register a new user with email/password"""
        
        # Validate input
        if not email or not password or not username:
            raise ValueError("Email, password, and username are required")
        
        # Check if user already exists
        existing_user = await User.find_one({
            "$or": [
                {"email": email},
                {"username": username}
            ]
        })
        
        if existing_user:
            raise ValueError("User with this email or username already exists")
        
        # Validate password strength
        if not self.validate_password(password):
            raise ValueError(
                "Password must be at least 8 characters with uppercase, "
                "lowercase, number, and special character"
            )
        
        # Hash password
        hashed_password = self.hash_password(password)
        
        # Generate email verification token
        email_verification_token = secrets.token_urlsafe(32)
        
        # Create user
        user = User(
            email=email,
            username=username,
            password=hashed_password,
            first_name=first_name,
            last_name=last_name,
            email_verified=False,
        )
        
        await user.save()
        
        # Generate tokens
        token = self.generate_token(user)
        refresh_token = self.generate_refresh_token(user)
        
        return {
            "user": user,
            "token": token,
            "refresh_token": refresh_token,
            "email_verification_token": email_verification_token
        }
    
    async def login_user(self, email: EmailStr, password: str) -> Dict[str, Any]:
        """Login user with email/password"""
        
        # Find user by email
        user = await User.find_one({"email": email})
        if not user:
            raise ValueError("Invalid email or password")
        
        # Verify password
        if not self.verify_password(password, user.password):
            raise ValueError("Invalid email or password")
        
        # Check if user is active
        if not user.is_active:
            raise ValueError("Account is deactivated")
        
        # Update last login
        user.last_login = datetime.now(timezone.utc)
        await user.save()
        
        # Generate tokens
        token = self.generate_token(user)
        refresh_token = self.generate_refresh_token(user)
        
        return {
            "user": user,
            "token": token,
            "refresh_token": refresh_token
        }
    
    def generate_refresh_token(self, user: User) -> str:
        """Generate refresh token"""
        payload = {
            "sub": str(user.id),  # JWT standard uses 'sub' for subject (user ID)
            "type": "refresh",
            "exp": datetime.now(timezone.utc) + timedelta(days=30),  # 30 days
            "iat": datetime.now(timezone.utc)
        }
        
        return jwt.encode(payload, self.jwt_secret, algorithm=self.jwt_algorithm)
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Generate new access token from refresh token"""
        try:
            payload = jwt.decode(
                refresh_token,
                self.jwt_secret,
                algorithms=[self.jwt_algorithm]
            )
            
            if payload.get("type") != "refresh":
                raise ValueError("Invalid token type")
            
            user = await User.get(payload["sub"])
            if not user or not user.is_active:
                raise ValueError("User not found or inactive")
            
            # Generate new access token
            new_token = self.generate_token(user)
            
            return {
                "token": new_token,
                "user": user
            }
            
        except JWTError as e:
            raise ValueError("Invalid refresh token") from e
    
    async def get_user_from_token(self, token: str) -> Optional[User]:
        """Get user from JWT token"""
        try:
            payload = self.verify_token(token)
            user = await User.get(payload["sub"])
            return user if user and user.is_active else None
        except (ValueError, Exception):
            return None
    
    def generate_reset_token(self) -> str:
        """Generate password reset token"""
        return secrets.token_urlsafe(32)
    
    def generate_email_verification_token(self) -> str:
        """Generate email verification token"""
        return secrets.token_urlsafe(32) 