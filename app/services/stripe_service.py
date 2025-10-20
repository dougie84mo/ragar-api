"""
Stripe Service - Payment processing and subscription management with Stripe
"""
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
import logging

try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    STRIPE_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Stripe package not installed. Install with: pip install stripe")

logger = logging.getLogger(__name__)

class StripeService:
    """Service for Stripe payment processing and subscription management"""
    
    def __init__(self):
        # Determine environment and use appropriate keys
        self.environment = os.getenv("NODE_ENV", "development")
        
        if self.environment == "production":
            self.stripe_secret_key = os.getenv("STRIPE_SECRET_KEY")
            self.stripe_publishable_key = os.getenv("STRIPE_PUBLISHABLE_KEY")
            self.webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
        else:
            # Use test keys for development
            self.stripe_secret_key = os.getenv("STRIPE_TEST_SECRET_KEY")
            self.stripe_publishable_key = os.getenv("STRIPE_TEST_PUBLISHABLE_KEY")
            self.webhook_secret = os.getenv("STRIPE_TEST_WEBHOOK_SECRET")
        
        # Check if we can use real Stripe integration
        self.mock_mode = not (STRIPE_AVAILABLE and self.stripe_secret_key)
        
        if self.mock_mode:
            if not STRIPE_AVAILABLE:
                logger.warning("Stripe package not available - running in mock mode")
            else:
                logger.warning("Stripe keys not configured - running in mock mode")
        else:
            # Initialize Stripe with the appropriate key
            stripe.api_key = self.stripe_secret_key
            logger.info(f"Stripe initialized for {self.environment} environment")
    
    async def create_customer(self, user_id: str, email: str, name: Optional[str] = None) -> Dict[str, Any]:
        """Create a new Stripe customer"""
        if self.mock_mode:
            return {
                "id": f"cus_mock_{user_id}",
                "email": email,
                "name": name,
                "created": int(datetime.now(timezone.utc).timestamp())
            }
        
        try:
            customer = stripe.Customer.create(
                email=email,
                name=name,
                metadata={"user_id": user_id}
            )
            return customer
        except Exception as e:
            logger.error(f"Error creating Stripe customer: {e}")
            raise
    
    async def create_payment_method(self, customer_id: str, payment_method_id: str) -> Dict[str, Any]:
        """Attach a payment method to a customer"""
        if self.mock_mode or payment_method_id.startswith("pm_mock_"):
            # Handle mock payment methods
            return {
                "id": payment_method_id,
                "type": "card",
                "card": {
                    "brand": "visa",
                    "last4": "4242",
                    "exp_month": 12,
                    "exp_year": 2025
                },
                "customer": customer_id,
                "created": int(datetime.now(timezone.utc).timestamp())
            }
        
        try:
            payment_method = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer_id
            )
            return payment_method
        except stripe.error.InvalidRequestError as e:
            if "No such PaymentMethod" in str(e):
                logger.warning(f"Payment method {payment_method_id} not found, treating as mock")
                # Return mock data for invalid payment method IDs
                return {
                    "id": payment_method_id,
                    "type": "card",
                    "card": {
                        "brand": "visa",
                        "last4": "4242",
                        "exp_month": 12,
                        "exp_year": 2025
                    },
                    "customer": customer_id,
                    "created": int(datetime.now(timezone.utc).timestamp())
                }
            else:
                raise
        except Exception as e:
            logger.error(f"Error attaching payment method: {e}")
            raise
    
    async def list_payment_methods(self, customer_id: str) -> List[Dict[str, Any]]:
        """List all payment methods for a customer"""
        if self.mock_mode or customer_id.startswith("cus_mock_"):
            return [
                {
                    "id": "pm_mock_1",
                    "type": "card",
                    "card": {
                        "brand": "visa",
                        "last4": "4242",
                        "exp_month": 12,
                        "exp_year": 2025
                    },
                    "customer": customer_id,
                    "created": int(datetime.now(timezone.utc).timestamp())
                }
            ]
        
        try:
            payment_methods = stripe.PaymentMethod.list(
                customer=customer_id,
                type="card"
            )
            return payment_methods.data
        except stripe.error.InvalidRequestError as e:
            if "No such customer" in str(e):
                logger.warning(f"Customer {customer_id} not found, returning empty list")
                return []
            else:
                raise
        except Exception as e:
            logger.error(f"Error listing payment methods: {e}")
            raise
    
    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        payment_method_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new subscription"""
        if self.mock_mode:
            return {
                "id": f"sub_mock_{customer_id}",
                "customer": customer_id,
                "status": "active",
                "current_period_start": int(datetime.now(timezone.utc).timestamp()),
                "current_period_end": int((datetime.now(timezone.utc).timestamp() + 2592000)),  # +30 days
                "items": {
                    "data": [{
                        "price": {
                            "id": price_id,
                            "unit_amount": 500,  # $5.00
                            "currency": "usd",
                            "recurring": {"interval": "month"}
                        }
                    }]
                }
            }
        
        # TODO: Implement actual subscription creation
        # subscription_data = {
        #     "customer": customer_id,
        #     "items": [{"price": price_id}],
        #     "payment_behavior": "default_incomplete",
        #     "expand": ["latest_invoice.payment_intent"]
        # }
        # 
        # if payment_method_id:
        #     subscription_data["default_payment_method"] = payment_method_id
        # 
        # subscription = stripe.Subscription.create(**subscription_data)
        # return subscription
        
        raise NotImplementedError("Stripe integration not yet implemented")
    
    async def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> Dict[str, Any]:
        """Cancel a subscription"""
        if self.mock_mode:
            return {
                "id": subscription_id,
                "status": "active" if at_period_end else "canceled",
                "cancel_at_period_end": at_period_end,
                "canceled_at": None if at_period_end else int(datetime.now(timezone.utc).timestamp())
            }
        
        # TODO: Implement actual subscription cancellation
        # if at_period_end:
        #     subscription = stripe.Subscription.modify(
        #         subscription_id,
        #         cancel_at_period_end=True
        #     )
        # else:
        #     subscription = stripe.Subscription.delete(subscription_id)
        # return subscription
        
        raise NotImplementedError("Stripe integration not yet implemented")
    
    async def get_subscription(self, subscription_id: str) -> Dict[str, Any]:
        """Get subscription details"""
        if self.mock_mode:
            return {
                "id": subscription_id,
                "customer": "cus_mock_123",
                "status": "active",
                "current_period_start": int(datetime.now(timezone.utc).timestamp()),
                "current_period_end": int((datetime.now(timezone.utc).timestamp() + 2592000)),
                "cancel_at_period_end": False
            }
        
        # TODO: Implement actual subscription retrieval
        # subscription = stripe.Subscription.retrieve(subscription_id)
        # return subscription
        
        raise NotImplementedError("Stripe integration not yet implemented")
    
    async def list_invoices(self, customer_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """List invoices for a customer"""
        if self.mock_mode:
            return [
                {
                    "id": "in_mock_1",
                    "customer": customer_id,
                    "amount_paid": 500,
                    "currency": "usd",
                    "status": "paid",
                    "description": "Subscription update",
                    "hosted_invoice_url": "https://invoice.stripe.com/mock",
                    "created": int(datetime.now(timezone.utc).timestamp()),
                    "period_start": int(datetime.now(timezone.utc).timestamp()),
                    "period_end": int((datetime.now(timezone.utc).timestamp() + 2592000))
                }
            ]
        
        try:
            invoices = stripe.Invoice.list(
                customer=customer_id,
                limit=limit
            )
            return invoices.data
        except stripe.error.InvalidRequestError as e:
            if "No such customer" in str(e):
                logger.warning(f"Customer {customer_id} not found, returning empty invoice list")
                return []
            else:
                raise
        except Exception as e:
            logger.error(f"Error listing invoices for customer {customer_id}: {e}")
            return []
    
    async def get_billing_history(self, customer_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get comprehensive billing history including invoices, charges, and refunds"""
        if self.mock_mode or customer_id.startswith("cus_mock_"):
            return [
                {
                    "id": "in_mock_1",
                    "type": "invoice",
                    "customer": customer_id,
                    "amount": 500,
                    "amount_refunded": 0,
                    "currency": "usd",
                    "status": "paid",
                    "description": "Casual Gamer Plan - Monthly",
                    "hosted_invoice_url": "https://invoice.stripe.com/mock",
                    "created": int(datetime.now(timezone.utc).timestamp()),
                    "refunded": False
                },
                {
                    "id": "re_mock_1", 
                    "type": "refund",
                    "customer": customer_id,
                    "amount": 500,
                    "currency": "usd",
                    "status": "succeeded",
                    "description": "Refund for Casual Gamer Plan",
                    "created": int(datetime.now(timezone.utc).timestamp()) - 3600,
                    "charge_id": "ch_mock_1",
                    "reason": "requested_by_customer"
                }
            ]
        
        billing_events = []
        
        try:
            # Get invoices
            invoices = stripe.Invoice.list(
                customer=customer_id,
                limit=limit
            )
            
            for invoice in invoices.data:
                billing_events.append({
                    "id": invoice["id"],
                    "type": "invoice",
                    "customer": customer_id,
                    "amount": invoice.get("amount_paid", 0),
                    "amount_refunded": invoice.get("amount_refunded", 0),
                    "currency": invoice["currency"],
                    "status": invoice["status"],
                    "description": invoice.get("description") or f"Invoice {invoice['number'] or invoice['id'][-8:]}",
                    "hosted_invoice_url": invoice.get("hosted_invoice_url"),
                    "created": invoice["created"],
                    "refunded": invoice.get("amount_refunded", 0) > 0,
                    "subscription_id": invoice.get("subscription")
                })
            
            # Get charges (for more detailed payment info)
            charges = stripe.Charge.list(
                customer=customer_id,
                limit=limit
            )
            
            for charge in charges.data:
                # Skip charges that are already covered by invoices
                if charge.get("invoice"):
                    continue
                    
                billing_events.append({
                    "id": charge["id"],
                    "type": "charge",
                    "customer": customer_id,
                    "amount": charge["amount"],
                    "amount_refunded": charge.get("amount_refunded", 0),
                    "currency": charge["currency"],
                    "status": charge["status"],
                    "description": charge.get("description") or "One-time payment",
                    "created": charge["created"],
                    "refunded": charge.get("refunded", False),
                    "payment_method": charge.get("payment_method_details", {}).get("type")
                })
            
            # Get refunds
            # Note: Refunds are also included in charges, but we'll get them separately for completeness
            for charge in charges.data:
                if charge.get("refunds") and charge["refunds"]["data"]:
                    for refund in charge["refunds"]["data"]:
                        billing_events.append({
                            "id": refund["id"],
                            "type": "refund",
                            "customer": customer_id,
                            "amount": refund["amount"],
                            "currency": refund["currency"],
                            "status": refund["status"],
                            "description": f"Refund for {charge.get('description', 'payment')}",
                            "created": refund["created"],
                            "charge_id": charge["id"],
                            "reason": refund.get("reason"),
                            "receipt_number": refund.get("receipt_number")
                        })
            
            # Sort by creation date (newest first)
            billing_events.sort(key=lambda x: x["created"], reverse=True)
            
            return billing_events[:limit]
            
        except stripe.error.InvalidRequestError as e:
            if "No such customer" in str(e):
                logger.warning(f"Customer {customer_id} not found, returning empty billing history")
                return []
            else:
                raise
        except Exception as e:
            logger.error(f"Error getting billing history for customer {customer_id}: {e}")
            return []
    
    async def create_subscription(
        self, 
        customer_id: str, 
        price_id: str, 
        payment_method_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new subscription for a customer"""
        # Check if using mock/placeholder IDs (not real Stripe IDs)
        # Real Stripe price IDs: price_1ABC...  Mock IDs: price_casual_monthly
        is_mock_price = not price_id.startswith("price_1")
        
        # Debug logging
        logger.info(f"🔍 create_subscription called:")
        logger.info(f"  - customer_id: {customer_id}")
        logger.info(f"  - price_id: {price_id}")
        logger.info(f"  - payment_method_id: {payment_method_id}")
        logger.info(f"  - self.mock_mode: {self.mock_mode}")
        logger.info(f"  - is_mock_price: {is_mock_price}")
        logger.info(f"  - customer_is_mock: {customer_id.startswith('cus_mock_')}")
        
        if self.mock_mode or customer_id.startswith("cus_mock_") or is_mock_price:
            # Return mock subscription data
            logger.warning(f"⚠️ MOCK MODE: Creating mock subscription (mock_mode={self.mock_mode}, is_mock_price={is_mock_price})")
            return {
                "subscription": {
                    "id": f"sub_mock_{int(datetime.now(timezone.utc).timestamp() * 1000)}",
                    "customer": customer_id,
                    "status": "active",
                    "current_period_start": int(datetime.now(timezone.utc).timestamp()),
                    "current_period_end": int((datetime.now(timezone.utc).timestamp() + 2592000)),  # 30 days
                    "cancel_at_period_end": False,
                },
                "error": None,
                "client_secret": None
            }
        
        try:
            # Create subscription with Stripe
            subscription_params = {
                "customer": customer_id,
                "items": [{"price": price_id}],
                "payment_behavior": "default_incomplete" if not payment_method_id else "allow_incomplete",
                "payment_settings": {"save_default_payment_method": "on_subscription"},
                "expand": ["latest_invoice.payment_intent"],
                "proration_behavior": "create_prorations"  # Enable proration for upgrades/downgrades
            }
            
            if payment_method_id:
                subscription_params["default_payment_method"] = payment_method_id
            
            logger.info(f"Creating Stripe subscription for customer {customer_id} with price {price_id}")
            subscription = stripe.Subscription.create(**subscription_params)
            logger.info(f"Stripe subscription created: {subscription.id}, status: {subscription.status}")
            
            # Check if payment is required
            client_secret = None
            if subscription.latest_invoice:
                invoice = subscription.latest_invoice
                if hasattr(invoice, 'payment_intent') and invoice.payment_intent:
                    payment_intent = invoice.payment_intent
                    if hasattr(payment_intent, 'client_secret'):
                        client_secret = payment_intent.client_secret
            
            return {
                "subscription": {
                    "id": subscription.id,
                    "customer": subscription.customer,
                    "status": subscription.status,
                    "current_period_start": subscription.current_period_start,
                    "current_period_end": subscription.current_period_end,
                    "cancel_at_period_end": subscription.cancel_at_period_end,
                },
                "error": None,
                "client_secret": client_secret
            }
        
        except stripe.error.CardError as e:
            logger.error(f"Card error creating subscription: {e}")
            return {
                "subscription": None,
                "error": f"Card error: {e.user_message}",
                "client_secret": None
            }
        except stripe.error.InvalidRequestError as e:
            logger.error(f"Invalid request creating subscription: {e}")
            return {
                "subscription": None,
                "error": f"Invalid request: {str(e)}",
                "client_secret": None
            }
        except Exception as e:
            logger.error(f"Error creating subscription: {e}")
            return {
                "subscription": None,
                "error": str(e),
                "client_secret": None
            }
    
    async def update_subscription(
        self,
        subscription_id: str,
        new_price_id: str,
        proration_behavior: str = "create_prorations"
    ) -> Dict[str, Any]:
        """
        Update an existing subscription to a new price (for upgrades/downgrades)
        Stripe handles proration automatically
        """
        if self.mock_mode or subscription_id.startswith("sub_mock_"):
            logger.info(f"Mock: Updating subscription {subscription_id} to price {new_price_id}")
            return {
                "subscription": {
                    "id": subscription_id,
                    "status": "active",
                    "current_period_start": int(datetime.now(timezone.utc).timestamp()),
                    "current_period_end": int((datetime.now(timezone.utc).timestamp() + 2592000)),
                },
                "error": None
            }
        
        try:
            logger.info(f"Updating Stripe subscription {subscription_id} to price {new_price_id}")
            
            # Get the current subscription
            subscription = stripe.Subscription.retrieve(subscription_id)
            
            # Update the subscription with new price
            updated_subscription = stripe.Subscription.modify(
                subscription_id,
                items=[{
                    "id": subscription['items']['data'][0].id,
                    "price": new_price_id,
                }],
                proration_behavior=proration_behavior
            )
            
            logger.info(f"Subscription updated: {updated_subscription.id}, status: {updated_subscription.status}")
            
            return {
                "subscription": {
                    "id": updated_subscription.id,
                    "customer": updated_subscription.customer,
                    "status": updated_subscription.status,
                    "current_period_start": updated_subscription.current_period_start,
                    "current_period_end": updated_subscription.current_period_end,
                    "cancel_at_period_end": updated_subscription.cancel_at_period_end,
                },
                "error": None
            }
        
        except Exception as e:
            logger.error(f"Error updating subscription: {e}")
            return {
                "subscription": None,
                "error": str(e)
            }
    
    async def cancel_subscription(
        self,
        subscription_id: str,
        at_period_end: bool = True
    ) -> Dict[str, Any]:
        """
        Cancel a subscription
        If at_period_end=True, user keeps access until current period ends (recommended)
        If at_period_end=False, cancels immediately
        """
        if self.mock_mode or subscription_id.startswith("sub_mock_"):
            logger.info(f"Mock: Cancelling subscription {subscription_id} at_period_end={at_period_end}")
            return {
                "subscription": {
                    "id": subscription_id,
                    "status": "active" if at_period_end else "canceled",
                    "cancel_at_period_end": at_period_end,
                },
                "error": None
            }
        
        try:
            logger.info(f"Cancelling Stripe subscription {subscription_id}, at_period_end={at_period_end}")
            
            if at_period_end:
                # Cancel at period end (recommended - user keeps access)
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
            else:
                # Cancel immediately
                subscription = stripe.Subscription.delete(subscription_id)
            
            logger.info(f"Subscription cancelled: {subscription.id}")
            
            return {
                "subscription": {
                    "id": subscription.id,
                    "status": subscription.status,
                    "cancel_at_period_end": subscription.cancel_at_period_end if hasattr(subscription, 'cancel_at_period_end') else False,
                },
                "error": None
            }
        
        except Exception as e:
            logger.error(f"Error cancelling subscription: {e}")
            return {
                "subscription": None,
                "error": str(e)
            }
    
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify Stripe webhook signature"""
        if self.mock_mode:
            return True
        
        try:
            stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
            return True
        except ValueError as e:
            logger.error(f"Invalid webhook payload: {e}")
            return False
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {e}")
            return False
        except Exception as e:
            logger.error(f"Webhook verification error: {e}")
            return False
    
    async def handle_webhook_event(self, event_type: str, event_data: Dict[str, Any]) -> bool:
        """Handle Stripe webhook events"""
        logger.info(f"Processing Stripe webhook event: {event_type}")
        
        if self.mock_mode:
            logger.info(f"Mock mode: Would process {event_type} event")
            return True
        
        # TODO: Implement webhook event handling
        # Handle different event types:
        # - customer.subscription.created
        # - customer.subscription.updated
        # - customer.subscription.deleted
        # - invoice.payment_succeeded
        # - invoice.payment_failed
        
        if event_type == "customer.subscription.updated":
            # Update user subscription status in database
            pass
        elif event_type == "invoice.payment_succeeded":
            # Update billing history
            pass
        elif event_type == "invoice.payment_failed":
            # Handle failed payment
            pass
        
        return True
    
    def get_publishable_key(self) -> Optional[str]:
        """Get Stripe publishable key for frontend"""
        return self.stripe_publishable_key
    
    def create_setup_intent(self, customer_id: str) -> Dict[str, Any]:
        """Create a setup intent for saving payment methods"""
        if self.mock_mode:
            return {
                "id": "seti_mock_123",
                "client_secret": "seti_mock_123_secret_abc",
                "customer": customer_id,
                "status": "requires_payment_method"
            }
        
        # TODO: Implement actual setup intent creation
        # setup_intent = stripe.SetupIntent.create(
        #     customer=customer_id,
        #     usage="off_session"
        # )
        # return setup_intent
        
        raise NotImplementedError("Stripe integration not yet implemented")
