#!/usr/bin/env python3
"""
Seed Game Tags (Genres and Categories) from predefined data

This script populates the GameTag collection with the comprehensive genre and category data
provided in the backend/dataref/game_tag_seed.json file.
"""

import asyncio
import json
import os
from pathlib import Path

from app.db.client import init_database, close_database
from app.db.models import GameTag
from app.config import settings

async def load_seed_data():
    """Load seed data from JSON file"""
    script_dir = Path(__file__).parent
    seed_file = script_dir.parent / "dataref" / "game_tag_seed.json"
    
    if not seed_file.exists():
        raise FileNotFoundError(f"Seed file not found: {seed_file}")
    
    with open(seed_file, 'r', encoding='utf-8') as f:
        return json.load(f)

async def seed_game_tags():
    """Seed the GameTag collection"""
    try:
        # Load seed data
        tag_data = await load_seed_data()
        print(f"📋 Loaded {len(tag_data)} game tags from seed file")
        
        # Insert or update tags
        inserted_count = 0
        updated_count = 0
        
        for tag_info in tag_data:
            # Check if tag already exists by external_id
            existing_tag = await GameTag.find_one({"external_id": tag_info["id"]})
            
            if existing_tag:
                # Update existing tag
                existing_tag.name = tag_info["name"]
                existing_tag.type = tag_info["type"]
                await existing_tag.save()
                updated_count += 1
                print(f"  ✏️  Updated: {tag_info['name']} ({tag_info['type']})")
            else:
                # Create new tag
                tag = GameTag(
                    external_id=tag_info["id"],
                    name=tag_info["name"],
                    slug=tag_info["name"].lower().replace(" ", "-").replace("(", "").replace(")", "").replace("/", "-").replace("'", ""),
                    type=tag_info["type"]
                )
                await tag.save()
                inserted_count += 1
                print(f"  ✅ Inserted: {tag_info['name']} ({tag_info['type']})")
        
        print(f"\n🎯 Game Tags seeding completed!")
        print(f"   📈 Inserted: {inserted_count} new tags")
        print(f"   🔄 Updated: {updated_count} existing tags")
        print(f"   📊 Total: {inserted_count + updated_count} tags processed")
        
        # Show summary by type
        genres_count = await GameTag.find({"type": "Genre"}).count()
        categories_count = await GameTag.find({"type": "Category"}).count()
        
        print(f"\n📋 Collection Summary:")
        print(f"   🎭 Genres: {genres_count}")
        print(f"   📂 Categories: {categories_count}")
        print(f"   📊 Total Tags: {genres_count + categories_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error seeding game tags: {e}")
        return False

async def verify_seeding():
    """Verify the seeding was successful"""
    try:
        total_tags = await GameTag.find().count()
        genres = await GameTag.find({"type": "Genre"}).to_list()
        categories = await GameTag.find({"type": "Category"}).to_list()
        
        print(f"\n🔍 Verification Results:")
        print(f"   📊 Total Tags: {total_tags}")
        print(f"   🎭 Genres: {len(genres)}")
        print(f"   📂 Categories: {len(categories)}")
        
        if genres:
            print(f"\n🎭 Sample Genres:")
            for genre in genres[:5]:
                print(f"     • {genre.name} (ID: {genre.external_id})")
                
        if categories:
            print(f"\n📂 Sample Categories:")
            for category in categories[:5]:
                print(f"     • {category.name} (ID: {category.external_id})")
        
        return total_tags > 0
        
    except Exception as e:
        print(f"❌ Error verifying seeding: {e}")
        return False

async def connect_db():
    """Initialize database connection"""
    try:
        await init_database()
        print(f"🔗 Connected to MongoDB: {settings.mongodb_uri}")
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

async def main():
    """Main seeding function"""
    print("🎮 RAGAR Game Tags Seeding Script")
    print("=" * 50)
    
    # Initialize database
    if not await connect_db():
        return
    
    try:
        # Perform seeding
        success = await seed_game_tags()
        
        if success:
            # Verify seeding
            await verify_seeding()
            print("\n✅ Game Tags seeding completed successfully!")
        else:
            print("\n❌ Game Tags seeding failed!")
            
    except Exception as e:
        print(f"❌ Seeding failed: {e}")
        
    finally:
        await close_database()
        print("\n🔒 Database connection closed")

if __name__ == "__main__":
    asyncio.run(main())
