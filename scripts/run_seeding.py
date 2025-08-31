#!/usr/bin/env python3
"""
Simple runner script for database seeding operations.
Run this from the backend directory: python scripts/run_seeding.py
"""

import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

async def main():
    """Run the game provider seeding"""
    try:
        print("🌱 Running Game Provider Seeding...")
        from seed_game_providers import main as seed_main
        await seed_main()
        print("✅ Seeding completed!")
    except Exception as e:
        print(f"❌ Seeding failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
