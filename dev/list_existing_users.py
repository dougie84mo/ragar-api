import asyncio
import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.db.client import init_database
from app.db.models import User

async def list_all_users():
    """List all users in the database"""
    
    try:
        # Initialize database
        await init_database()
        print("🔮 Database initialized successfully")
        
        # Get all users
        users = await User.find_all().to_list()
        print(f"📊 Found {len(users)} users in database:")
        print("=" * 50)
        
        for i, user in enumerate(users, 1):
            print(f"{i}. Email: {user.email}")
            print(f"   Username: {user.username}")
            print(f"   Active: {user.is_active}")
            print(f"   Verified: {user.email_verified}")
            print(f"   Created: {user.created_at}")
            print(f"   Role: {user.role}")
            print("-" * 30)
        
        if len(users) == 0:
            print("📝 Database is empty - you can register a new user")
        else:
            print("\n💡 Options:")
            print("1. Try logging in with one of these existing accounts")
            print("2. Register with a different email/username")
            print("3. Delete existing users if they're test accounts")
        
        return users
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return []

if __name__ == "__main__":
    users = asyncio.run(list_all_users())