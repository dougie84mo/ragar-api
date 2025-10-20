"""
Validation utilities for backend input validation
"""
import re
from typing import Tuple

# Email validation regex (RFC 5322 simplified)
EMAIL_REGEX = re.compile(
    r'^[a-zA-Z0-9.!#$%&\'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?'
    r'(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$'
)

# US phone number regex for format: 1-(###)-###-####
US_PHONE_REGEX = re.compile(r'^1-\(\d{3}\)-\d{3}-\d{4}$')


def validate_email(email: str) -> Tuple[bool, str]:
    """
    Validate email address structure
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not email or not email.strip():
        return False, "Email address is required"
    
    email = email.strip()
    
    if len(email) > 254:
        return False, "Email address is too long (max 254 characters)"
    
    if not EMAIL_REGEX.match(email):
        return False, "Invalid email format. Please enter a valid email address."
    
    return True, ""


def validate_phone(phone: str) -> Tuple[bool, str]:
    """
    Validate US phone number structure (format: 1-(###)-###-####)
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not phone or not phone.strip():
        # Phone is optional
        return True, ""
    
    phone = phone.strip()
    
    # Check if it matches the US phone format: 1-(###)-###-####
    if not US_PHONE_REGEX.match(phone):
        return False, "Invalid phone number format. Use: 1-(###)-###-####"
    
    return True, ""


def validate_boolean(value: any) -> Tuple[bool, str]:
    """
    Validate boolean input
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not isinstance(value, bool):
        return False, f"Invalid boolean value. Expected true or false, got {type(value).__name__}"
    
    return True, ""


def validate_choice(value: str, allowed_options: list) -> Tuple[bool, str]:
    """
    Validate choice/select input against allowed options
    
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not value or not value.strip():
        return False, "Please select an option"
    
    if value not in allowed_options:
        return False, f"Invalid option. Allowed values: {', '.join(allowed_options)}"
    
    return True, ""


# Allowed values for various settings
PROFILE_VISIBILITY_OPTIONS = ['public', 'friends', 'private']
SUBSCRIPTION_TIER_OPTIONS = ['free', 'pro', 'premium']
BILLING_CYCLE_OPTIONS = ['monthly', 'yearly']
THEME_OPTIONS = ['light', 'dark', 'system']

