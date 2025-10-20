"""
Subscription Service - Business logic for subscription management
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from ..db.models import User, SubscriptionSettings
from .user_service import UserService

class SubscriptionTier:
    """Subscription tier configuration"""
    def __init__(
        self,
        id: str,
        name: str,
        display_name: str,
        price: float,
        max_collections: int,
        token_limit: int,
        max_connections: int,
        features: List[str],
        is_popular: bool = False,
        stripe_price_id_monthly: Optional[str] = None,
        stripe_price_id_yearly: Optional[str] = None
    ):
        self.id = id
        self.name = name
        self.display_name = display_name
        self.price = price
        self.max_collections = max_collections
        self.token_limit = token_limit
        self.max_connections = max_connections
        self.features = features
        self.is_popular = is_popular
        self.stripe_price_id_monthly = stripe_price_id_monthly
        self.stripe_price_id_yearly = stripe_price_id_yearly

class SubscriptionService:
    """Service for managing user subscriptions and tiers"""
    
    # Define subscription tiers
    TIERS = {
        "free": SubscriptionTier(
            id="free",
            name="free",
            display_name="Free",
            price=0.0,
            max_collections=5,
            token_limit=2000,
            max_connections=0,
            features=[
                "Up to 5 Game Collections",
                "2,000 Chat Tokens",
                "Basic AI Assistance",
                "Community Support"
            ]
        ),
        "casual_gamer": SubscriptionTier(
            id="casual_gamer",
            name="casual_gamer",
            display_name="Casual Gamer",
            price=5.0,
            max_collections=20,
            token_limit=20000,
            max_connections=2,
            features=[
                "Up to 20 Game Collections",
                "20,000 Chat Tokens",
                "2 Game Connections",
                "Advanced AI Features",
                "Priority Support",
                "Weekly Gaming Insights"
            ],
            is_popular=True,
            stripe_price_id_monthly="price_1SIgycHvtOhLZSJqApJDMLec",  # ✅ Real Stripe ID
            stripe_price_id_yearly="price_1SIgycHvtOhLZSJqd0sQfUzS"    # ✅ Real Stripe ID
        ),
        "daily_gamer": SubscriptionTier(
            id="daily_gamer",
            name="daily_gamer",
            display_name="Daily Gamer",
            price=20.0,
            max_collections=-1,  # Unlimited
            token_limit=100000,
            max_connections=10,
            features=[
                "Unlimited Game Collections",
                "100,000 Chat Tokens",
                "10 Game Connections",
                "Premium AI Features",
                "Real-time Game Data",
                "Custom Build Recommendations",
                "Priority Support"
            ],
            stripe_price_id_monthly="price_1SIgzXHvtOhLZSJq1l8QnZvC",  # ✅ Real Stripe ID
            stripe_price_id_yearly="price_1SIh0VHvtOhLZSJqKS9uLScX"    # ✅ Real Stripe ID
        ),
        "hardcore_gamer": SubscriptionTier(
            id="hardcore_gamer",
            name="hardcore_gamer",
            display_name="Hardcore Gamer",
            price=50.0,
            max_collections=-1,  # Unlimited
            token_limit=1000000,
            max_connections=50,
            features=[
                "Unlimited Game Collections",
                "1,000,000 Chat Tokens",
                "50 Game Connections",
                "Elite AI Features",
                "Advanced Analytics",
                "Custom Integrations",
                "Dedicated Support",
                "Beta Feature Access"
            ],
            stripe_price_id_monthly="price_1SIh2PHvtOhLZSJqQDjfFkTK",  # ✅ Real Stripe ID
            stripe_price_id_yearly="price_1SIh2PHvtOhLZSJqjzNzYSgi"   # ✅ Real Stripe ID
        )
    }
    
    def __init__(self):
        self.user_service = UserService()
    
    def get_all_tiers(self) -> List[Dict[str, Any]]:
        """Get all subscription tiers"""
        tiers = []
        for tier in self.TIERS.values():
            tiers.append({
                "id": tier.id,
                "name": tier.name,
                "displayName": tier.display_name,
                "price": tier.price,
                "billingCycle": "monthly",  # Default to monthly for display
                "maxCollections": tier.max_collections,
                "tokenLimit": tier.token_limit,
                "maxConnections": tier.max_connections,
                "features": tier.features,
                "isPopular": tier.is_popular,
                "stripePriceId": tier.stripe_price_id_monthly
            })
        return tiers
    
    def get_tier_by_name(self, tier_name: str) -> Optional[SubscriptionTier]:
        """Get subscription tier by name"""
        return self.TIERS.get(tier_name)
    
    def get_tier_limits(self, tier_name: str) -> Dict[str, int]:
        """Get limits for a specific tier"""
        tier = self.get_tier_by_name(tier_name)
        if not tier:
            # Default to free tier limits
            tier = self.TIERS["free"]
        
        return {
            "max_collections": tier.max_collections,
            "token_limit": tier.token_limit,
            "max_connections": tier.max_connections
        }
    
    async def update_user_subscription_limits(self, user_id: str, tier_name: str, billing_cycle: str = "monthly") -> Optional[User]:
        """Update user's subscription limits based on tier"""
        tier = self.get_tier_by_name(tier_name)
        if not tier:
            raise ValueError(f"Invalid subscription tier: {tier_name}")
        
        user = await User.get(user_id)
        if not user:
            return None
        
        # Update subscription settings
        from ..db.models import UserSettings
        if not user.settings:
            user.settings = UserSettings()
        
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        subscription = user.settings.subscription
        subscription.subscription_tier = tier_name
        subscription.billing_cycle = billing_cycle
        subscription.max_collections = tier.max_collections
        subscription.token_limit = tier.token_limit
        subscription.max_connections = tier.max_connections
        
        await user.save()
        return user
    
    async def update_user_subscription_from_stripe(
        self, 
        user_id: str, 
        tier_name: str, 
        billing_cycle: str,
        subscription_data: Dict[str, Any]
    ) -> Optional[User]:
        """Update user's subscription with data from Stripe"""
        from datetime import datetime, timezone
        
        tier = self.get_tier_by_name(tier_name)
        if not tier:
            raise ValueError(f"Invalid subscription tier: {tier_name}")
        
        user = await User.get(user_id)
        if not user:
            return None
        
        # Update subscription settings
        from ..db.models import UserSettings
        if not user.settings:
            user.settings = UserSettings()
        
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        subscription = user.settings.subscription
        subscription.subscription_tier = tier_name
        subscription.billing_cycle = billing_cycle
        subscription.max_collections = tier.max_collections
        subscription.token_limit = tier.token_limit
        subscription.max_connections = tier.max_connections
        
        # Update Stripe-specific fields
        subscription.stripe_subscription_id = subscription_data.get("id")
        subscription.stripe_customer_id = subscription_data.get("customer")
        
        # Update period dates
        if subscription_data.get("current_period_start"):
            subscription.current_period_start = datetime.fromtimestamp(
                subscription_data["current_period_start"], 
                tz=timezone.utc
            )
        if subscription_data.get("current_period_end"):
            subscription.current_period_end = datetime.fromtimestamp(
                subscription_data["current_period_end"], 
                tz=timezone.utc
            )
        
        subscription.cancel_at_period_end = subscription_data.get("cancel_at_period_end", False)
        subscription.auto_renew = not subscription_data.get("cancel_at_period_end", False)
        
        await user.save()
        return user
    
    def can_user_perform_action(self, user: User, action: str, current_count: int = 0) -> bool:
        """Check if user can perform an action based on their subscription limits"""
        if not user.settings or not user.settings.subscription:
            # Default to free tier
            tier_name = "free"
        else:
            tier_name = user.settings.subscription.subscription_tier
        
        tier = self.get_tier_by_name(tier_name)
        if not tier:
            tier = self.TIERS["free"]
        
        if action == "add_collection":
            if tier.max_collections == -1:  # Unlimited
                return True
            return current_count < tier.max_collections
        
        elif action == "add_connection":
            if tier.max_connections == -1:  # Unlimited
                return True
            return current_count < tier.max_connections
        
        elif action == "use_tokens":
            # This would need to track token usage over time
            # For now, just return True - implement token tracking later
            return True
        
        return False
    
    def get_upgrade_suggestions(self, current_tier: str) -> List[Dict[str, Any]]:
        """Get suggested upgrade tiers for current user"""
        tier_order = ["free", "casual_gamer", "daily_gamer", "hardcore_gamer"]
        
        try:
            current_index = tier_order.index(current_tier)
        except ValueError:
            current_index = 0
        
        suggestions = []
        for i in range(current_index + 1, len(tier_order)):
            tier_name = tier_order[i]
            tier = self.TIERS[tier_name]
            suggestions.append({
                "id": tier.id,
                "name": tier.name,
                "displayName": tier.display_name,
                "price": tier.price,
                "features": tier.features,
                "isPopular": tier.is_popular
            })
        
        return suggestions
    
    async def get_user_subscription_status(self, user_id: str) -> Dict[str, Any]:
        """Get comprehensive subscription status for user"""
        user = await User.get(user_id)
        if not user or not user.settings or not user.settings.subscription:
            # Return default free tier status
            tier = self.TIERS["free"]
            return {
                "tier": tier.name,
                "displayName": tier.display_name,
                "price": tier.price,
                "maxCollections": tier.max_collections,
                "tokenLimit": tier.token_limit,
                "maxConnections": tier.max_connections,
                "features": tier.features,
                "autoRenew": True,
                "billingCycle": "monthly",
                "isActive": True,
                "canUpgrade": True,
                "upgradeSuggestions": self.get_upgrade_suggestions("free")
            }
        
        subscription = user.settings.subscription
        tier = self.get_tier_by_name(subscription.subscription_tier)
        if not tier:
            tier = self.TIERS["free"]
        
        # Get scheduled change display name if applicable
        scheduled_display_name = None
        if subscription.scheduled_tier_change:
            scheduled_tier = self.get_tier_by_name(subscription.scheduled_tier_change)
            if scheduled_tier:
                scheduled_display_name = scheduled_tier.display_name
        
        return {
            "tier": tier.name,
            "displayName": tier.display_name,
            "price": tier.price,
            "maxCollections": subscription.max_collections,
            "tokenLimit": subscription.token_limit,
            "maxConnections": subscription.max_connections,
            "features": tier.features,
            "autoRenew": subscription.auto_renew,
            "billingCycle": subscription.billing_cycle,
            "currentPeriodStart": subscription.current_period_start,
            "currentPeriodEnd": subscription.current_period_end,
            "cancelAtPeriodEnd": subscription.cancel_at_period_end,
            "isActive": not subscription.cancel_at_period_end,
            "canUpgrade": subscription.subscription_tier != "hardcore_gamer",
            "upgradeSuggestions": self.get_upgrade_suggestions(subscription.subscription_tier),
            "scheduledTierChange": subscription.scheduled_tier_change,
            "scheduledChangeDisplayName": scheduled_display_name,
            "scheduledBillingCycleChange": subscription.scheduled_billing_cycle_change,
            "scheduledChangeDate": subscription.scheduled_change_date,
            "subscriptionStatus": subscription.subscription_status
        }
