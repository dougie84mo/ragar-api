#!/usr/bin/env python3
"""
Check what's currently in the database
"""

import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.db.models import Game, GameProvider, ProviderConnection, User
from app.db.client import init_database

async def check_database():
    """Check current database contents"""
    await init_database()
    
    print("🎮 RAGAR DATABASE STATUS")
    print("=" * 50)
    
    # Check Games
    print("\n�� GAMES TABLE:")
    print("-" * 30)
    games = await Game.find({}).to_list()
    print(f"Total Games: {len(games)}")
    
    for i, game in enumerate(games, 1):
        print(f"\n{i}. {game.name}")
        print(f"   📝 Slug: {game.slug}")
        print(f"   🆔 Game ID: {game.game_id}")
        print(f"   🏢 Primary Provider: {game.primary_provider_id or 'None'}")
        print(f"   �� Platform Providers: {game.platform_providers or []}")
        print(f"   📊 Data Providers: {game.data_providers or []}")
        print(f"   ��️  Franchise: {game.franchise or 'None'}")
        print(f"   🔢 Series Number: {game.series_number or 'None'}")
        print(f"   📊 Status: {game.status}")
        print(f"   📊 API Available: {game.api_available}")
        print(f"   📅 Created: {game.created_at}")
    
    # Check Providers
    print("\n🏢 GAME PROVIDERS TABLE:")
    print("-" * 30)
    providers = await GameProvider.find({}).to_list()
    print(f"Total Providers: {len(providers)}")
    
    for i, provider in enumerate(providers, 1):
        print(f"\n{i}. {provider.name}")
        print(f"   📝 Slug: {provider.slug}")
        print(f"   🆔 Provider ID: {provider.provider_id}")
        print(f"   �� Company: {provider.company_name or 'None'}")
        print(f"   🎯 Type: {provider.provider_type}")
        print(f"   �� Connection Type: {provider.connection_type}")
        print(f"   ✅ Active: {provider.is_active}")
        print(f"   �� Website: {provider.website_url or 'None'}")
    
    # Check Provider Connections
    print("\n🔗 PROVIDER CONNECTIONS TABLE:")
    print("-" * 30)
    connections = await ProviderConnection.find({}).to_list()
    print(f"Total Connections: {len(connections)}")
    
    if connections:
        for i, conn in enumerate(connections, 1):
            print(f"\n{i}. Connection: {conn.connection_name}")
            print(f"   �� Provider ID: {conn.provider_id}")
            print(f"   👤 User ID: {conn.user_id}")
            print(f"   ✅ Active: {conn.is_active}")
            print(f"   🔗 Type: {conn.connection_type}")
            print(f"   📅 Connected: {conn.connected_at}")
    else:
        print("   No provider connections found")
    
    # Check Users
    print("\n�� USERS TABLE:")
    print("-" * 30)
    users = await User.find({}).to_list()
    print(f"Total Users: {len(users)}")
    
    for i, user in enumerate(users, 1):
        print(f"\n{i}. {user.username}")
        print(f"   �� Email: {user.email}")
        print(f"   🆔 User ID: {user.id}")
        print(f"   ✅ Active: {user.is_active}")
        print(f"   ��️  Role: {user.role}")
    
    print("\n" + "=" * 50)
    print("✅ Database check completed!")

if __name__ == "__main__":
    asyncio.run(check_database())