"""
Webhook endpoints for handling external service events
"""
from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
import logging
import json
import os
from typing import Dict, Any

from ..services.stripe_service import StripeService
from ..services.subscription_service import SubscriptionService
from ..services.user_service import UserService
from ..db.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/payments", tags=["payments"])

@router.post("/stripe-webhooks/test/fnldasfn")
async def handle_stripe_webhook_test(request: Request):
    """Handle Stripe webhook events for test environment"""
    return await handle_stripe_webhook(request, environment="test")

@router.post("/stripe-webhooks/live/seBEi9gTkWx6iTXb")
async def handle_stripe_webhook_live(request: Request):
    """Handle Stripe webhook events for live environment"""
    return await handle_stripe_webhook(request, environment="live")

async def handle_stripe_webhook(request: Request, environment: str = "test"):
    """Handle Stripe webhook events"""
    try:
        # Get the raw body and signature
        body = await request.body()
        signature = request.headers.get("stripe-signature")
        
        if not signature:
            logger.error("Missing Stripe signature header")
            raise HTTPException(status_code=400, detail="Missing signature header")
        
        stripe_service = StripeService()
        
        # Override webhook secret based on environment
        if environment == "live":
            stripe_service.webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
        else:
            stripe_service.webhook_secret = os.getenv("STRIPE_TEST_WEBHOOK_SECRET")
        
        # Verify webhook signature
        if not stripe_service.verify_webhook_signature(body, signature):
            logger.error("Invalid Stripe webhook signature")
            raise HTTPException(status_code=400, detail="Invalid signature")
        
        # Parse the event
        try:
            event_data = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook payload")
            raise HTTPException(status_code=400, detail="Invalid JSON")
        
        event_type = event_data.get("type")
        event_object = event_data.get("data", {}).get("object", {})
        
        logger.info(f"Processing Stripe webhook: {event_type}")
        
        # Handle different event types
        success = await process_stripe_event(event_type, event_object)
        
        if success:
            return JSONResponse(content={"status": "success"}, status_code=200)
        else:
            logger.error(f"Failed to process Stripe event: {event_type}")
            raise HTTPException(status_code=500, detail="Failed to process event")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error processing Stripe webhook: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

async def process_stripe_event(event_type: str, event_object: Dict[str, Any]) -> bool:
    """Process different types of Stripe events"""
    try:
        subscription_service = SubscriptionService()
        user_service = UserService()
        
        if event_type == "customer.subscription.created":
            return await handle_subscription_created(event_object, subscription_service, user_service)
        
        elif event_type == "customer.subscription.updated":
            return await handle_subscription_updated(event_object, subscription_service, user_service)
        
        elif event_type == "customer.subscription.deleted":
            return await handle_subscription_deleted(event_object, subscription_service, user_service)
        
        elif event_type == "invoice.payment_succeeded":
            return await handle_payment_succeeded(event_object, subscription_service, user_service)
        
        elif event_type == "invoice.payment_failed":
            return await handle_payment_failed(event_object, subscription_service, user_service)
        
        elif event_type == "customer.subscription.trial_will_end":
            return await handle_trial_will_end(event_object, subscription_service, user_service)
        
        else:
            logger.info(f"Unhandled Stripe event type: {event_type}")
            return True  # Return success for unhandled events
            
    except Exception as e:
        logger.error(f"Error processing Stripe event {event_type}: {e}")
        return False

async def handle_subscription_created(
    subscription: Dict[str, Any], 
    subscription_service: SubscriptionService,
    user_service: UserService
) -> bool:
    """Handle subscription creation"""
    try:
        customer_id = subscription.get("customer")
        subscription_id = subscription.get("id")
        status = subscription.get("status")
        
        logger.info(f"Subscription created: {subscription_id} for customer {customer_id}")
        
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer_id(customer_id, user_service)
        if not user:
            logger.error(f"User not found for Stripe customer: {customer_id}")
            return False
        
        # Update user's subscription settings
        from ..db.models import UserSettings, SubscriptionSettings
        if not user.settings:
            user.settings = UserSettings()
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        user.settings.subscription.stripe_subscription_id = subscription_id
        user.settings.subscription.stripe_customer_id = customer_id
        
        # Update subscription status based on Stripe data
        current_period_start = subscription.get("current_period_start")
        current_period_end = subscription.get("current_period_end")
        
        if current_period_start:
            user.settings.subscription.current_period_start = current_period_start
        if current_period_end:
            user.settings.subscription.current_period_end = current_period_end
        
        await user.save()
        logger.info(f"Updated subscription for user {user.id}")
        return True
        
    except Exception as e:
        logger.error(f"Error handling subscription created: {e}")
        return False

async def handle_subscription_updated(
    subscription: Dict[str, Any], 
    subscription_service: SubscriptionService,
    user_service: UserService
) -> bool:
    """Handle subscription updates"""
    try:
        customer_id = subscription.get("customer")
        subscription_id = subscription.get("id")
        status = subscription.get("status")
        cancel_at_period_end = subscription.get("cancel_at_period_end", False)
        
        logger.info(f"Subscription updated: {subscription_id} status: {status}")
        
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer_id(customer_id, user_service)
        if not user:
            logger.error(f"User not found for Stripe customer: {customer_id}")
            return False
        
        # Update subscription settings
        from ..db.models import UserSettings, SubscriptionSettings
        if not user.settings:
            user.settings = UserSettings()
        if not user.settings.subscription:
            user.settings.subscription = SubscriptionSettings()
        
        # Update cancellation status
        user.settings.subscription.cancel_at_period_end = cancel_at_period_end
        user.settings.subscription.auto_renew = not cancel_at_period_end
        
        # Update period dates
        current_period_start = subscription.get("current_period_start")
        current_period_end = subscription.get("current_period_end")
        
        if current_period_start:
            user.settings.subscription.current_period_start = current_period_start
        if current_period_end:
            user.settings.subscription.current_period_end = current_period_end
        
        # If subscription is canceled, downgrade to free tier
        if status == "canceled":
            await subscription_service.update_user_subscription_limits(str(user.id), "free")
        
        await user.save()
        logger.info(f"Updated subscription status for user {user.id}")
        return True
        
    except Exception as e:
        logger.error(f"Error handling subscription updated: {e}")
        return False

async def handle_subscription_deleted(
    subscription: Dict[str, Any], 
    subscription_service: SubscriptionService,
    user_service: UserService
) -> bool:
    """Handle subscription deletion/cancellation"""
    try:
        customer_id = subscription.get("customer")
        subscription_id = subscription.get("id")
        
        logger.info(f"Subscription deleted: {subscription_id}")
        
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer_id(customer_id, user_service)
        if not user:
            logger.error(f"User not found for Stripe customer: {customer_id}")
            return False
        
        # Downgrade user to free tier
        await subscription_service.update_user_subscription_limits(str(user.id), "free")
        
        # Clear Stripe subscription ID
        if user.settings and user.settings.subscription:
            user.settings.subscription.stripe_subscription_id = None
            user.settings.subscription.cancel_at_period_end = True
            user.settings.subscription.auto_renew = False
        
        await user.save()
        logger.info(f"Downgraded user {user.id} to free tier")
        return True
        
    except Exception as e:
        logger.error(f"Error handling subscription deleted: {e}")
        return False

async def handle_payment_succeeded(
    invoice: Dict[str, Any], 
    subscription_service: SubscriptionService,
    user_service: UserService
) -> bool:
    """Handle successful payment"""
    try:
        customer_id = invoice.get("customer")
        subscription_id = invoice.get("subscription")
        amount_paid = invoice.get("amount_paid", 0)
        
        logger.info(f"Payment succeeded: ${amount_paid/100:.2f} for customer {customer_id}")
        
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer_id(customer_id, user_service)
        if not user:
            logger.error(f"User not found for Stripe customer: {customer_id}")
            return False
        
        # TODO: Store billing history in database
        # For now, just log the successful payment
        logger.info(f"Payment of ${amount_paid/100:.2f} processed for user {user.id}")
        
        # Ensure subscription is active if payment succeeded
        if user.settings and user.settings.subscription:
            user.settings.subscription.cancel_at_period_end = False
            await user.save()
        
        return True
        
    except Exception as e:
        logger.error(f"Error handling payment succeeded: {e}")
        return False

async def handle_payment_failed(
    invoice: Dict[str, Any], 
    subscription_service: SubscriptionService,
    user_service: UserService
) -> bool:
    """Handle failed payment"""
    try:
        customer_id = invoice.get("customer")
        subscription_id = invoice.get("subscription")
        amount_due = invoice.get("amount_due", 0)
        
        logger.warning(f"Payment failed: ${amount_due/100:.2f} for customer {customer_id}")
        
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer_id(customer_id, user_service)
        if not user:
            logger.error(f"User not found for Stripe customer: {customer_id}")
            return False
        
        # TODO: Implement dunning management
        # - Send notification email
        # - Update subscription status
        # - Implement retry logic
        
        logger.info(f"Payment failure recorded for user {user.id}")
        return True
        
    except Exception as e:
        logger.error(f"Error handling payment failed: {e}")
        return False

async def handle_trial_will_end(
    subscription: Dict[str, Any], 
    subscription_service: SubscriptionService,
    user_service: UserService
) -> bool:
    """Handle trial ending soon"""
    try:
        customer_id = subscription.get("customer")
        trial_end = subscription.get("trial_end")
        
        logger.info(f"Trial ending soon for customer {customer_id}")
        
        # Find user by Stripe customer ID
        user = await find_user_by_stripe_customer_id(customer_id, user_service)
        if not user:
            logger.error(f"User not found for Stripe customer: {customer_id}")
            return False
        
        # TODO: Send trial ending notification email
        logger.info(f"Trial ending notification for user {user.id}")
        return True
        
    except Exception as e:
        logger.error(f"Error handling trial will end: {e}")
        return False

async def find_user_by_stripe_customer_id(customer_id: str, user_service: UserService) -> User:
    """Find user by Stripe customer ID"""
    try:
        # Search for user with matching Stripe customer ID
        users = await User.find(
            {"settings.subscription.stripe_customer_id": customer_id}
        ).to_list()
        
        if users:
            return users[0]
        
        return None
        
    except Exception as e:
        logger.error(f"Error finding user by Stripe customer ID {customer_id}: {e}")
        return None

# Health check endpoint for webhooks
@router.get("/health")
async def webhook_health():
    """Health check for webhook endpoints"""
    return {"status": "healthy", "service": "webhooks"}
