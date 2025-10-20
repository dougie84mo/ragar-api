#!/usr/bin/env python3
"""
Reset User Subscription to Free Tier

This script resets a user's subscription to Free tier and clears all Stripe data.
Useful for testing or when a subscription is manually refunded in Stripe.

Usage:
    python scripts/reset_user_subscription.py user@email.com
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.client import init_database
from app.db.models import User, SubscriptionSettings

async def reset_user_subscription(email: str):
    """Reset user's subscription to free tier"""
    
    # Initialize database
    await init_database()
    
    # Find user
    user = await User.find_one({"email": email})
    if not user:
        print(f"❌ User not found: {email}")
        return
    
    print(f"Found user: {user.username} ({user.email})")
    
    # Reset subscription to Free tier
    if not user.settings:
        from app.db.models import UserSettings
        user.settings = UserSettings()
    
    if not user.settings.subscription:
        user.settings.subscription = SubscriptionSettings()
    
    # Reset to Free tier defaults
    subscription = user.settings.subscription
    subscription.subscription_tier = "free"
    subscription.billing_cycle = "monthly"
    subscription.max_collections = 5
    subscription.token_limit = 2000
    subscription.max_connections = 0
    subscription.auto_renew = True
    subscription.cancel_at_period_end = False
    subscription.current_period_start = None
    subscription.current_period_end = None
    subscription.stripe_subscription_id = None
    # Keep stripe_customer_id so they can purchase again easily
    subscription.scheduled_tier_change = None
    subscription.scheduled_billing_cycle_change = None
    subscription.scheduled_change_date = None
    subscription.subscription_status = "active"
    
    await user.save()
    
    print(f"✅ Subscription reset to Free tier for {user.username}")
    print(f"\nCurrent subscription:")
    print(f"  Tier: {subscription.subscription_tier}")
    print(f"  Collections: {subscription.max_collections}")
    print(f"  Tokens: {subscription.token_limit}")
    print(f"  Connections: {subscription.max_connections}")
    print(f"  Stripe Customer ID: {subscription.stripe_customer_id or 'None'}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/reset_user_subscription.py user@email.com")
        sys.exit(1)
    
    email = sys.argv[1]
    asyncio.run(reset_user_subscription(email))

