#!/usr/bin/env python3
"""
Stripe Products and Prices Setup Script
This script helps create Stripe products and prices for RAGAR subscription tiers.

Usage:
1. Make sure you have Stripe installed: pip install stripe
2. Set your Stripe API key in environment variables
3. Run: python scripts/setup_stripe_products.py

This will create:
- Products for each subscription tier
- Monthly and yearly prices for each tier
- Output the price IDs you need to add to your subscription service
"""

import os
import sys
from pathlib import Path

# Add the parent directory to Python path to import our modules
sys.path.append(str(Path(__file__).parent.parent))

try:
    import stripe
except ImportError:
    print("❌ Stripe package not installed. Install with: pip install stripe")
    sys.exit(1)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def setup_stripe_products():
    """Create Stripe products and prices for RAGAR subscription tiers"""
    
    # Use test keys for setup
    stripe.api_key = os.getenv("STRIPE_TEST_SECRET_KEY")
    
    if not stripe.api_key:
        print("❌ STRIPE_TEST_SECRET_KEY not found in environment variables")
        return
    
    print("🔧 Setting up Stripe products and prices...")
    print(f"🔑 Using Stripe API key: {stripe.api_key[:12]}...")
    
    # Define subscription tiers
    tiers = [
        {
            "id": "casual_gamer",
            "name": "Casual Gamer",
            "description": "Perfect for casual gaming with 20 collections, 20K tokens, and 2 game connections",
            "monthly_price": 500,  # $5.00 in cents
            "yearly_price": 4800,  # $48.00 in cents (20% discount)
        },
        {
            "id": "daily_gamer", 
            "name": "Daily Gamer",
            "description": "Advanced features for daily gamers with unlimited collections, 100K tokens, and 10 connections",
            "monthly_price": 2000,  # $20.00 in cents
            "yearly_price": 19200,  # $192.00 in cents (20% discount)
        },
        {
            "id": "hardcore_gamer",
            "name": "Hardcore Gamer", 
            "description": "Elite features for hardcore gamers with unlimited collections, 1M tokens, and 50 connections",
            "monthly_price": 5000,  # $50.00 in cents
            "yearly_price": 48000,  # $480.00 in cents (20% discount)
        }
    ]
    
    created_prices = {}
    
    for tier in tiers:
        print(f"\n📦 Creating product: {tier['name']}")
        
        try:
            # Create product
            product = stripe.Product.create(
                id=f"ragar_{tier['id']}",
                name=f"RAGAR {tier['name']}",
                description=tier['description'],
                metadata={
                    "tier": tier['id'],
                    "service": "ragar"
                }
            )
            
            print(f"✅ Product created: {product.id}")
            
            # Create monthly price
            monthly_price = stripe.Price.create(
                product=product.id,
                unit_amount=tier['monthly_price'],
                currency='usd',
                recurring={'interval': 'month'},
                nickname=f"{tier['name']} Monthly",
                metadata={
                    "tier": tier['id'],
                    "billing_cycle": "monthly"
                }
            )
            
            print(f"✅ Monthly price created: {monthly_price.id}")
            
            # Create yearly price
            yearly_price = stripe.Price.create(
                product=product.id,
                unit_amount=tier['yearly_price'],
                currency='usd',
                recurring={'interval': 'year'},
                nickname=f"{tier['name']} Yearly",
                metadata={
                    "tier": tier['id'],
                    "billing_cycle": "yearly"
                }
            )
            
            print(f"✅ Yearly price created: {yearly_price.id}")
            
            created_prices[tier['id']] = {
                'product_id': product.id,
                'monthly_price_id': monthly_price.id,
                'yearly_price_id': yearly_price.id
            }
            
        except stripe.error.StripeError as e:
            print(f"❌ Error creating {tier['name']}: {e}")
            continue
    
    # Output the price IDs for easy copying
    print("\n" + "="*60)
    print("🎉 SETUP COMPLETE!")
    print("="*60)
    print("\n📋 Copy these price IDs to your subscription service:")
    print("\nUpdate /srv/api/app/services/subscription_service.py with these values:")
    
    for tier_id, prices in created_prices.items():
        print(f"\n# {tier_id.replace('_', ' ').title()}")
        print(f'stripe_price_id_monthly="{prices["monthly_price_id"]}"')
        print(f'stripe_price_id_yearly="{prices["yearly_price_id"]}"')
    
    print("\n" + "="*60)
    print("🔗 Next Steps:")
    print("1. Update the price IDs in subscription_service.py")
    print("2. Test the subscription flow in your application")
    print("3. When ready for production, run this script with STRIPE_SECRET_KEY")
    print("="*60)

if __name__ == "__main__":
    setup_stripe_products()
