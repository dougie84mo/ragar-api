#!/usr/bin/env python3
"""
Game Provider Seed Data Script
Populates the GameProvider collection with essential gaming providers and platforms.
"""

import asyncio
import sys
import os
from datetime import datetime
from typing import Dict, Any, List

# Add the project root to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.db.models import GameProvider, Game, ProviderType, ConnectionType
from app.config import settings
from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

# Seed data for game providers
PROVIDER_SEED_DATA: List[Dict[str, Any]] = [
    # Platform Providers
    {
        "name": "Steam",
        "slug": "steam",
        "display_name": "Steam Platform",
        "provider_type": ProviderType.PLATFORM,
        "company_name": "Valve Corporation",
        "website_url": "https://store.steampowered.com",
        "support_url": "https://help.steampowered.com",
        "developer_portal_url": "https://partner.steamgames.com/",
        "connection_type": ConnectionType.OPENID,
        "is_active": True,
        "requires_approval": False,
        "oauth_config": {
            "auth_url": "https://steamcommunity.com/openid/login",
            "user_info_url": "https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/",
            "api_base_url": "https://api.steampowered.com",
            "default_scopes": [],
            "documentation_url": "https://steamcommunity.com/dev"
        },
        "supported_platforms": ["steam"],
        "regions": ["global"],
        "description": "Steam is a digital distribution platform for PC gaming",
        "logo_url": "/images/providers/steam-logo.png",
        "icon_url": "/images/providers/steam-icon.png",
        "notes": "Uses OpenID authentication. Requires Steam Web API key."
    },
    {
        "name": "Xbox Live",
        "slug": "xbox",
        "display_name": "Xbox Live Platform",
        "provider_type": ProviderType.PLATFORM,
        "company_name": "Microsoft Corporation",
        "website_url": "https://www.xbox.com",
        "support_url": "https://support.xbox.com",
        "developer_portal_url": "https://developer.microsoft.com/en-us/games/",
        "connection_type": ConnectionType.OAUTH21_PKCE,
        "is_active": True,
        "requires_approval": True,
        "oauth_config": {
            "auth_url": "https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize",
            "token_url": "https://login.microsoftonline.com/consumers/oauth2/v2.0/token",
            "user_info_url": "https://profile.xboxlive.com/users/me/profile/settings",
            "api_base_url": "https://xboxlive.com",
            "default_scopes": ["Xboxlive.signin", "Xboxlive.offline_access"],
            "documentation_url": "https://docs.microsoft.com/en-us/gaming/xbox-live/"
        },
        "supported_platforms": ["xbox", "pc"],
        "regions": ["global"],
        "description": "Xbox Live is Microsoft's online gaming service",
        "logo_url": "/images/providers/xbox-logo.png",
        "icon_url": "/images/providers/xbox-icon.png",
        "notes": "Requires Microsoft Partner Center registration and approval."
    },
    {
        "name": "PlayStation Network",
        "slug": "psn",
        "display_name": "PlayStation Network",
        "provider_type": ProviderType.PLATFORM,
        "company_name": "Sony Interactive Entertainment",
        "website_url": "https://www.playstation.com",
        "support_url": "https://www.playstation.com/support/",
        "developer_portal_url": "https://partners.playstation.net/",
        "connection_type": ConnectionType.OAUTH2,
        "is_active": True,
        "requires_approval": True,
        "oauth_config": {
            "auth_url": "https://ca.account.sony.com/api/authz/v3/oauth/authorize",
            "token_url": "https://ca.account.sony.com/api/authz/v3/oauth/token",
            "user_info_url": "https://us-prof.np.community.playstation.net/userProfile/v1/users/me/profile2",
            "api_base_url": "https://us-prof.np.community.playstation.net",
            "default_scopes": ["psn:s2s"],
            "documentation_url": "https://partners.playstation.net/"
        },
        "supported_platforms": ["playstation", "ps4", "ps5"],
        "regions": ["global"],
        "description": "PlayStation Network is Sony's online gaming service",
        "logo_url": "/images/providers/psn-logo.png",
        "icon_url": "/images/providers/psn-icon.png",
        "notes": "Requires PlayStation Partners registration and approval."
    },
    {
        "name": "Epic Games Store",
        "slug": "epic",
        "display_name": "Epic Games Store",
        "provider_type": ProviderType.PLATFORM,
        "company_name": "Epic Games, Inc.",
        "website_url": "https://store.epicgames.com",
        "support_url": "https://www.epicgames.com/help/",
        "developer_portal_url": "https://dev.epicgames.com/",
        "connection_type": ConnectionType.OAUTH21_PKCE,
        "is_active": True,
        "requires_approval": False,
        "oauth_config": {
            "auth_url": "https://www.epicgames.com/id/authorize",
            "token_url": "https://api.epicgames.dev/epic/oauth/v1/token",
            "user_info_url": "https://api.epicgames.dev/epic/oauth/v1/userinfo",
            "api_base_url": "https://api.epicgames.dev",
            "default_scopes": ["basic_profile"],
            "documentation_url": "https://dev.epicgames.com/docs/"
        },
        "supported_platforms": ["epic", "pc"],
        "regions": ["global"],
        "description": "Epic Games Store is Epic's digital game distribution platform",
        "logo_url": "/images/providers/epic-logo.png",
        "icon_url": "/images/providers/epic-icon.png",
        "notes": "OAuth 2.1 with PKCE support. Developer account required."
    },
    
    # Game Company Providers
    {
        "name": "Bungie",
        "slug": "bungie",
        "display_name": "Bungie (Destiny)",
        "provider_type": ProviderType.GAME_COMPANY,
        "company_name": "Bungie, Inc.",
        "website_url": "https://www.bungie.net",
        "support_url": "https://help.bungie.net/",
        "developer_portal_url": "https://www.bungie.net/en/Application",
        "connection_type": ConnectionType.OAUTH2,
        "is_active": True,
        "requires_approval": True,
        "oauth_config": {
            "auth_url": "https://www.bungie.net/en/OAuth/Authorize",
            "token_url": "https://www.bungie.net/Platform/App/OAuth/Token/",
            "user_info_url": "https://www.bungie.net/Platform/User/GetMembershipsForCurrentUser/",
            "api_base_url": "https://www.bungie.net/Platform",
            "default_scopes": ["ReadUserData"],
            "documentation_url": "https://bungie-net.github.io/"
        },
        "supported_platforms": ["playstation", "xbox", "steam", "epic", "stadia"],
        "regions": ["global"],
        "description": "Bungie API for Destiny 2 player data and statistics",
        "logo_url": "/images/providers/bungie-logo.png",
        "icon_url": "/images/providers/bungie-icon.png",
        "status_page_url": "https://twitter.com/BungieHelp",
        "notes": "Requires application approval. Supports cross-platform play tracking."
    },
    {
        "name": "Grinding Gear Games",
        "slug": "ggg",
        "display_name": "Grinding Gear Games (Path of Exile)",
        "provider_type": ProviderType.GAME_COMPANY,
        "company_name": "Grinding Gear Games Limited",
        "website_url": "https://www.pathofexile.com",
        "support_url": "https://www.pathofexile.com/support",
        "developer_portal_url": "https://www.pathofexile.com/developer/docs",
        "connection_type": ConnectionType.OAUTH21_PKCE,
        "is_active": True,
        "requires_approval": False,
        "oauth_config": {
            "auth_url": "https://www.pathofexile.com/oauth/authorize",
            "token_url": "https://www.pathofexile.com/oauth/token",
            "user_info_url": "https://api.pathofexile.com/account",
            "api_base_url": "https://api.pathofexile.com",
            "default_scopes": ["account:profile", "account:characters", "account:stashes"],
            "documentation_url": "https://www.pathofexile.com/developer/docs"
        },
        "supported_platforms": ["steam", "standalone"],
        "regions": ["global"],
        "description": "Path of Exile API for character and stash data",
        "logo_url": "/images/providers/poe-logo.png",
        "icon_url": "/images/providers/poe-icon.png",
        "status_page_url": "https://www.pathofexile.com/forum/view-forum/status-reports",
        "notes": "Clean OAuth 2.1 implementation with PKCE. 28-day access tokens, 90-day refresh tokens."
    },
    {
        "name": "Blizzard Entertainment",
        "slug": "blizzard",
        "display_name": "Blizzard Entertainment (Battle.net)",
        "provider_type": ProviderType.GAME_COMPANY,
        "company_name": "Blizzard Entertainment, Inc.",
        "website_url": "https://www.blizzard.com",
        "support_url": "https://us.battle.net/support/",
        "developer_portal_url": "https://develop.battle.net/",
        "connection_type": ConnectionType.OAUTH2,
        "is_active": True,
        "requires_approval": True,
        "oauth_config": {
            "auth_url": "https://oauth.battle.net/authorize",
            "token_url": "https://oauth.battle.net/token",
            "user_info_url": "https://us.api.blizzard.com/account/user",
            "api_base_url": "https://us.api.blizzard.com",
            "default_scopes": ["wow.profile", "d3.profile", "sc2.profile"],
            "documentation_url": "https://develop.battle.net/documentation"
        },
        "supported_platforms": ["battle.net", "pc"],
        "regions": ["us", "eu", "kr", "tw", "cn"],
        "description": "Battle.net API for Blizzard games (WoW, Diablo, StarCraft)",
        "logo_url": "/images/providers/blizzard-logo.png",
        "icon_url": "/images/providers/blizzard-icon.png",
        "status_page_url": "https://us.battle.net/support/en/article/breaking",
        "notes": "Requires Blizzard Developer account approval. Region-specific endpoints."
    },
    {
        "name": "Riot Games",
        "slug": "riot",
        "display_name": "Riot Games",
        "provider_type": ProviderType.GAME_COMPANY,
        "company_name": "Riot Games, Inc.",
        "website_url": "https://www.riotgames.com",
        "support_url": "https://support.riotgames.com/",
        "developer_portal_url": "https://developer.riotgames.com/",
        "connection_type": ConnectionType.API_KEY,
        "is_active": True,
        "requires_approval": True,
        "oauth_config": {
            "api_base_url": "https://americas.api.riotgames.com",
            "documentation_url": "https://developer.riotgames.com/docs/portal"
        },
        "supported_platforms": ["riot", "pc", "mobile"],
        "regions": ["americas", "asia", "europe"],
        "description": "Riot Games API for League of Legends, Valorant, TFT, and more",
        "logo_url": "/images/providers/riot-logo.png",
        "icon_url": "/images/providers/riot-icon.png",
        "status_page_url": "https://status.riotgames.com/",
        "notes": "Uses API key authentication. Rate limiting applies. Regional endpoints."
    }
]

# Seed data for games
GAME_SEED_DATA: List[Dict[str, Any]] = [
    {
        "name": "Destiny 2",
        "slug": "destiny2",
        "franchise": "Destiny",
        "series_number": 2,
        "description": "A free-to-play online-only multiplayer first-person shooter",
        "status": "released",
        "api_available": True,
        "developer": "Bungie",
        "publisher": "Bungie",
        "primary_provider_id": None,  # Will be set to Bungie's provider_id after creation
        "platform_providers": [],     # Will be populated with Steam, PlayStation, Xbox, etc.
        "data_providers": []          # Will include Bungie
    },
    {
        "name": "Path of Exile",
        "slug": "poe",
        "franchise": "Path of Exile",
        "series_number": 1,
        "description": "A free-to-play online action RPG",
        "status": "released",
        "api_available": True,
        "developer": "Grinding Gear Games",
        "publisher": "Grinding Gear Games",
        "primary_provider_id": None,  # Will be set to GGG's provider_id
        "platform_providers": [],     # Steam
        "data_providers": []          # GGG
    },
    {
        "name": "World of Warcraft",
        "slug": "wow",
        "franchise": "Warcraft",
        "description": "A massively multiplayer online role-playing game",
        "status": "released",
        "api_available": True,
        "developer": "Blizzard Entertainment",
        "publisher": "Blizzard Entertainment",
        "primary_provider_id": None,  # Will be set to Blizzard's provider_id
        "platform_providers": [],     # Battle.net
        "data_providers": []          # Blizzard
    },
    {
        "name": "League of Legends",
        "slug": "lol",
        "franchise": "League of Legends",
        "description": "A multiplayer online battle arena video game",
        "status": "released",
        "api_available": True,
        "developer": "Riot Games",
        "publisher": "Riot Games",
        "primary_provider_id": None,  # Will be set to Riot's provider_id
        "platform_providers": [],     # Riot
        "data_providers": []          # Riot
    }
]

async def init_database():
    """Initialize database connection"""
    try:
        client = AsyncIOMotorClient(settings.mongodb_uri)
        await init_beanie(
            database=client[settings.database_name],
            document_models=[GameProvider, Game]
        )
        print("✅ Database connection initialized")
        return client
    except Exception as e:
        print(f"❌ Failed to initialize database: {e}")
        raise

async def seed_providers():
    """Seed the GameProvider collection"""
    print("🌱 Seeding game providers...")
    
    created_count = 0
    updated_count = 0
    
    for provider_data in PROVIDER_SEED_DATA:
        try:
            # Check if provider already exists
            existing = await GameProvider.find_one({"slug": provider_data["slug"]})
            
            if existing:
                print(f"   📝 Updating provider: {provider_data['name']}")
                # Update existing provider with new data
                for key, value in provider_data.items():
                    if key != "provider_id":  # Don't update the ID
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                await existing.save()
                updated_count += 1
            else:
                print(f"   ➕ Creating provider: {provider_data['name']}")
                # Create new provider
                provider_data["created_at"] = datetime.utcnow()
                provider_data["updated_at"] = datetime.utcnow()
                provider = GameProvider(**provider_data)
                await provider.save()
                created_count += 1
                
        except Exception as e:
            print(f"   ❌ Failed to seed provider {provider_data['name']}: {e}")
    
    print(f"✅ Providers seeded: {created_count} created, {updated_count} updated")
    return created_count, updated_count

async def seed_games():
    """Seed the Game collection and link with providers"""
    print("🎮 Seeding games...")
    
    # First, get all providers for linking
    providers = await GameProvider.find({}).to_list()
    provider_map = {p.slug: p.provider_id for p in providers}
    
    created_count = 0
    updated_count = 0
    
    for game_data in GAME_SEED_DATA:
        try:
            # Set up provider relationships
            if game_data["slug"] == "destiny2":
                game_data["primary_provider_id"] = provider_map.get("bungie")
                game_data["platform_providers"] = [
                    provider_map.get("steam"),
                    provider_map.get("psn"),
                    provider_map.get("xbox"),
                    provider_map.get("epic")
                ]
                game_data["data_providers"] = [provider_map.get("bungie")]
            elif game_data["slug"] == "poe":
                game_data["primary_provider_id"] = provider_map.get("ggg")
                game_data["platform_providers"] = [provider_map.get("steam")]
                game_data["data_providers"] = [provider_map.get("ggg")]
            elif game_data["slug"] == "wow":
                game_data["primary_provider_id"] = provider_map.get("blizzard")
                game_data["platform_providers"] = [provider_map.get("blizzard")]
                game_data["data_providers"] = [provider_map.get("blizzard")]
            elif game_data["slug"] == "lol":
                game_data["primary_provider_id"] = provider_map.get("riot")
                game_data["platform_providers"] = [provider_map.get("riot")]
                game_data["data_providers"] = [provider_map.get("riot")]
            
            # Filter out None values
            game_data["platform_providers"] = [p for p in game_data["platform_providers"] if p]
            game_data["data_providers"] = [p for p in game_data["data_providers"] if p]
            
            # Check if game already exists
            existing = await Game.find_one({"slug": game_data["slug"]})
            
            if existing:
                print(f"   📝 Updating game: {game_data['name']}")
                # Update existing game
                for key, value in game_data.items():
                    if key != "game_id":  # Don't update the ID
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                await existing.save()
                updated_count += 1
            else:
                print(f"   ➕ Creating game: {game_data['name']}")
                # Create new game
                game_data["created_at"] = datetime.utcnow()
                game_data["updated_at"] = datetime.utcnow()
                game = Game(**game_data)
                await game.save()
                created_count += 1
                
        except Exception as e:
            print(f"   ❌ Failed to seed game {game_data['name']}: {e}")
    
    print(f"✅ Games seeded: {created_count} created, {updated_count} updated")
    return created_count, updated_count

async def verify_seeding():
    """Verify that seeding was successful"""
    print("🔍 Verifying seeded data...")
    
    provider_count = await GameProvider.count()
    game_count = await Game.count()
    active_providers = await GameProvider.find({"is_active": True}).count()
    
    print(f"   📊 Total providers: {provider_count}")
    print(f"   📊 Active providers: {active_providers}")
    print(f"   📊 Total games: {game_count}")
    
    # Show some example data
    print("   📋 Sample providers:")
    sample_providers = await GameProvider.find({"is_active": True}).limit(3).to_list()
    for provider in sample_providers:
        print(f"      - {provider.name} ({provider.provider_type}) [{provider.connection_type}]")
    
    print("   📋 Sample games:")
    sample_games = await Game.find({"is_active": True}).limit(3).to_list()
    for game in sample_games:
        provider_name = "None"
        if game.primary_provider_id:
            provider = await GameProvider.find_one({"provider_id": game.primary_provider_id})
            if provider:
                provider_name = provider.name
        print(f"      - {game.name} (Primary: {provider_name})")

async def main():
    """Main seeding function"""
    print("🚀 Starting Game Provider seeding process...")
    print(f"   📡 MongoDB URI: {settings.mongodb_uri}")
    print(f"   🗄️  Database: {settings.database_name}")
    
    client = None
    try:
        # Initialize database
        client = await init_database()
        
        # Seed providers first
        provider_stats = await seed_providers()
        
        # Then seed games (which reference providers)
        game_stats = await seed_games()
        
        # Verify everything worked
        await verify_seeding()
        
        print("🎉 Seeding completed successfully!")
        print(f"   📈 Summary: {provider_stats[0] + game_stats[0]} items created, {provider_stats[1] + game_stats[1]} updated")
        
    except Exception as e:
        print(f"💥 Seeding failed: {e}")
        raise
    finally:
        if client:
            client.close()
            print("🔌 Database connection closed")

if __name__ == "__main__":
    asyncio.run(main())
