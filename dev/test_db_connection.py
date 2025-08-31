import asyncio
import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.config import settings
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.db.models import User

async def test_database_connection():
    """Test database connection step by step"""
    
    print("🔧 RAGAR Database Connection Test")
    print("================================")
    
    # Step 1: Check MongoDB URI
    print(f"📝 MongoDB URI: {settings.mongodb_uri[:50]}...")
    print(f"📝 Database Name: {settings.database_name}")
    
    try:
        # Step 2: Create connection
        print("🔌 Creating MongoDB connection...")
        client = AsyncIOMotorClient(settings.mongodb_uri)
        
        # Step 3: Test ping
        print("🏓 Testing connection with ping...")
        await client.admin.command('ping')
        print("✅ MongoDB connection successful!")
        
        # Step 4: Get database
        database = client[settings.database_name]
        print(f"✅ Database '{settings.database_name}' accessed")
        
        # Step 5: Initialize Beanie
        print("🔮 Initializing Beanie ODM...")
        await init_beanie(
            database=database, 
            document_models=[User]  # Just test with User model first
        )
        print("✅ Beanie initialization successful!")
        
        # Step 6: Test User query
        print("👤 Testing User model query...")
        user_count = await User.count()
        print(f"✅ Found {user_count} users in database")
        
        # Step 7: List all users
        if user_count > 0:
            print("📋 User list:")
            users = await User.find_all().to_list()
            for user in users:
                print(f"   - {user.email} ({user.username}) - Active: {user.is_active}")
        
        # Close connection
        client.close()
        print("✅ Database test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {type(e).__name__}: {e}")
        print(f"🔍 Full error: {str(e)}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_database_connection())