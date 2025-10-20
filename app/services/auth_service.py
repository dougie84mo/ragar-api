import secrets
import re
import html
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
    
    def sanitize_input(self, input_str: str, max_length: int = None) -> str:
        """Sanitize user input to prevent XSS and other attacks"""
        if not input_str:
            return ""
        
        # Remove null bytes and control characters
        sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', str(input_str))
        
        # HTML escape to prevent XSS
        sanitized = html.escape(sanitized)
        
        # Remove potentially dangerous patterns
        dangerous_patterns = [
            r'<script[^>]*>.*?</script>',  # Script tags
            r'javascript:',               # JavaScript URLs
            r'on\w+\s*=',                # Event handlers
            r'data:text/html',           # Data URLs
            r'vbscript:',                # VBScript URLs
        ]
        
        for pattern in dangerous_patterns:
            sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE | re.DOTALL)
        
        # Trim whitespace
        sanitized = sanitized.strip()
        
        # Apply length limit
        if max_length and len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
    
    def validate_email_format(self, email: str) -> bool:
        """Validate email format with strict regex"""
        if not email or len(email) > 64:
            return False
        
        # RFC 5322 compliant email regex (simplified but secure)
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(email_pattern, email))
    
    def validate_username(self, username: str) -> bool:
        """Validate username format - only alphanumeric, hyphens, underscores, and spaces allowed"""
        if not username or len(username.strip()) == 0 or len(username) > 64:
            return False
        
        # Check if username contains only allowed characters
        allowed_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_ ')
        return all(c in allowed_chars for c in username)
    
    async def register_user(
        self,
        email: EmailStr,
        username: str,
        password: str,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Register a new user with email/password"""
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"🔐 AUTH SERVICE DEBUG: Starting user registration for {email}")
        
        # Sanitize all inputs
        email = self.sanitize_input(str(email), 64).lower()
        username = self.sanitize_input(username, 64)
        password = self.sanitize_input(password, 100)
        
        if first_name:
            first_name = self.sanitize_input(first_name, 50)
        if last_name:
            last_name = self.sanitize_input(last_name, 50)
        
        # Validate input
        if not email or not password or not username:
            logger.error(f"🔐 AUTH SERVICE ERROR: Missing required fields - email: {bool(email)}, password: {bool(password)}, username: {bool(username)}")
            raise ValueError("Email, password, and username are required")
        
        # Validate email format
        if not self.validate_email_format(email):
            logger.error(f"🔐 AUTH SERVICE ERROR: Invalid email format: {email}")
            raise ValueError("INVALID_EMAIL_FORMAT")
        
        # Validate username format
        if not self.validate_username(username):
            logger.error(f"🔐 AUTH SERVICE ERROR: Invalid username format: {username}")
            raise ValueError("INVALID_USERNAME_FORMAT")
        
        # Check if user already exists - separate checks for specific error messages
        logger.info(f"🔐 AUTH SERVICE DEBUG: Checking for existing user with email: {email} or username: {username}")
        try:
            # Check for existing email
            existing_email_user = await User.find_one({"email": email})
            # Check for existing username
            existing_username_user = await User.find_one({"username": username})
            
            logger.info(f"🔐 AUTH SERVICE DEBUG: Email check completed. Found: {bool(existing_email_user)}")
            logger.info(f"🔐 AUTH SERVICE DEBUG: Username check completed. Found: {bool(existing_username_user)}")
        except Exception as db_error:
            logger.error(f"🔐 AUTH SERVICE ERROR: Database query failed: {str(db_error)}")
            raise ValueError(f"Database connection error: {str(db_error)}")
        
        # Provide specific error messages for better UX
        if existing_email_user and existing_username_user:
            # Both email and username exist (could be same user or different users)
            logger.warning(f"🔐 AUTH SERVICE WARNING: Both email and username already exist")
            raise ValueError("DUPLICATE_EMAIL_AND_USERNAME")
        elif existing_email_user:
            logger.warning(f"🔐 AUTH SERVICE WARNING: Email already exists: {email}")
            raise ValueError("DUPLICATE_EMAIL")
        elif existing_username_user:
            logger.warning(f"🔐 AUTH SERVICE WARNING: Username already exists: {username}")
            raise ValueError("DUPLICATE_USERNAME")
        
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
        logger.info(f"🔐 AUTH SERVICE DEBUG: Creating new user object for {email}")
        try:
            user = User(
                email=email,
                username=username,
                password=hashed_password,
                first_name=first_name,
                last_name=last_name,
                email_verified=False,
            )
            logger.info(f"🔐 AUTH SERVICE DEBUG: User object created successfully")
            
            logger.info(f"🔐 AUTH SERVICE DEBUG: Saving user to database...")
            await user.save()
            logger.info(f"🔐 AUTH SERVICE DEBUG: User saved successfully with ID: {user.id}")
        except Exception as save_error:
            logger.error(f"🔐 AUTH SERVICE ERROR: Failed to save user: {str(save_error)}")
            raise ValueError(f"Failed to create user account: {str(save_error)}")
        
        # Generate tokens
        token = self.generate_token(user)
        refresh_token = self.generate_refresh_token(user)
        
        return {
            "user": user,
            "token": token,
            "refresh_token": refresh_token,
            "email_verification_token": email_verification_token
        }
    
    async def login_user(self, email_or_username: str, password: str) -> Dict[str, Any]:
        """Login user with email/username and password"""
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"🔐 LOGIN DEBUG: Attempting login with identifier: {email_or_username}")
        
        # Sanitize inputs
        email_or_username = self.sanitize_input(email_or_username, 64).lower()
        password = self.sanitize_input(password, 100)
        
        if not email_or_username or not password:
            logger.error(f"🔐 LOGIN DEBUG: Missing credentials after sanitization")
            raise ValueError("Invalid email/username or password")
        
        # Try to find user by email first, then by username
        user = None
        
        # Check if the input looks like an email (contains @)
        if "@" in email_or_username:
            logger.info(f"🔐 LOGIN DEBUG: Input appears to be email, searching by email")
            user = await User.find_one({"email": email_or_username})
        
        # If not found by email or doesn't look like email, try username
        if not user:
            logger.info(f"🔐 LOGIN DEBUG: Searching by username")
            user = await User.find_one({"username": email_or_username})
        
        if not user:
            logger.warning(f"🔐 LOGIN DEBUG: No user found for identifier: {email_or_username}")
            raise ValueError("Invalid email/username or password")
        
        logger.info(f"🔐 LOGIN DEBUG: User found: {user.email} (username: {user.username})")
        
        # Verify password
        if not self.verify_password(password, user.password):
            logger.warning(f"🔐 LOGIN DEBUG: Password verification failed for user: {user.email}")
            raise ValueError("Invalid email/username or password")
        
        # Check if user is active
        if not user.is_active:
            logger.warning(f"🔐 LOGIN DEBUG: Account is deactivated for user: {user.email}")
            raise ValueError("Account is deactivated")
        
        # Update last login
        user.last_login = datetime.now(timezone.utc)
        await user.save()
        
        logger.info(f"🔐 LOGIN DEBUG: Login successful for user: {user.email}")
        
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
    
    async def generate_unique_gaming_username(self) -> str:
        """Generate a unique gaming username with pattern: [gaming_prefix]_[6-9_alphanumeric]"""
        gaming_prefixes = [
            'gamer', 'warrior', 'guardian', 'healer', 
            'sorcerer', 'knight', 'fighter', 'wizard'
        ]
        
        max_attempts = 50
        for _ in range(max_attempts):
            # Choose random prefix
            prefix = secrets.choice(gaming_prefixes)
            
            # Generate 6-9 alphanumeric characters
            suffix_length = secrets.randbelow(4) + 6  # 6-9 characters
            suffix = ''.join(secrets.choice('abcdefghijklmnopqrstuvwxyz0123456789') 
                           for _ in range(suffix_length))
            
            username = f"{prefix}_{suffix}"
            
            # Check if username already exists
            existing_user = await User.find_one({"username": username})
            if not existing_user:
                return username
        
        # Fallback if all attempts failed
        timestamp = str(int(datetime.now().timestamp()))[-6:]
        return f"gamer_{timestamp}"
    
    async def register_google_user(
        self,
        email: EmailStr,
        google_id: str,
        name: Optional[str] = None,
        picture: Optional[str] = None
    ) -> Dict[str, Any]:
        """Register a new user via Google OAuth"""
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"🔐 GOOGLE AUTH DEBUG: Starting Google user registration for {email}")
        
        # Sanitize inputs
        email = self.sanitize_input(str(email), 64).lower()
        google_id = self.sanitize_input(google_id, 100)
        
        if name:
            name = self.sanitize_input(name, 100)
        if picture:
            picture = self.sanitize_input(picture, 500)
        
        # Validate email format
        if not self.validate_email_format(email):
            logger.error(f"🔐 GOOGLE AUTH ERROR: Invalid email format: {email}")
            raise ValueError("INVALID_EMAIL_FORMAT")
        
        # Check if user already exists
        existing_user = await User.find_one({"email": email})
        if existing_user:
            # Update existing user with Google OAuth info
            existing_user.oauth_providers["google"] = {
                "id": google_id,
                "email": email,
                "connected_at": datetime.now(timezone.utc)
            }
            if picture:
                existing_user.profile.avatar = picture
            await existing_user.save()
            
            # Generate tokens
            token = self.generate_token(existing_user)
            refresh_token = self.generate_refresh_token(existing_user)
            
            return {
                "user": existing_user,
                "token": token,
                "refresh_token": refresh_token,
                "is_new_user": False
            }
        
        # Generate unique gaming username
        username = await self.generate_unique_gaming_username()
        
        # Split name if provided
        first_name = None
        last_name = None
        if name:
            name_parts = name.split(' ', 1)
            first_name = name_parts[0]
            if len(name_parts) > 1:
                last_name = name_parts[1]
        
        # Create new user
        try:
            user = User(
                email=email,
                username=username,
                password=self.hash_password(secrets.token_urlsafe(32)),  # Random password
                first_name=first_name,
                last_name=last_name,
                email_verified=True,  # Google emails are pre-verified
                auth_method="google",
                oauth_providers={
                    "google": {
                        "id": google_id,
                        "email": email,
                        "connected_at": datetime.now(timezone.utc)
                    }
                }
            )
            
            if picture:
                user.profile.avatar = picture
            
            await user.save()
            logger.info(f"🔐 GOOGLE AUTH DEBUG: User created successfully with username: {username}")
            
            # Generate tokens
            token = self.generate_token(user)
            refresh_token = self.generate_refresh_token(user)
            
            return {
                "user": user,
                "token": token,
                "refresh_token": refresh_token,
                "is_new_user": True,
                "generated_username": username
            }
            
        except Exception as save_error:
            logger.error(f"🔐 GOOGLE AUTH ERROR: Failed to save user: {str(save_error)}")
            raise ValueError(f"Failed to create user account: {str(save_error)}") 