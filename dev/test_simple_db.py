import asyncio
import sys
import os

# Add the backend directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.config import settings
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import Document, init_beanie
from typing import Optional
from datetime import datetime

# Simple test model without complex dependencies
class SimpleUser(Document):
    username: str
    email: str
    created_at: datetime = datetime.now()
    
    class Settings:
        name = "test_users"

async def test_simple_database():
    """Test with a simple model to isolate the issue"""
    
    print("🔧 Simple Database Test")
    print("======================")
    
    try:
        # Create connection
        print("🔌 Creating MongoDB connection...")
        client = AsyncIOMotorClient(settings.mongodb_uri)
        
        # Test ping
        print("🏓 Testing connection...")
        await client.admin.command('ping')
        print("✅ MongoDB connection successful!")
        
        # Get database
        database = client[settings.database_name]
        
        # Try initializing with simple model
        print("🔮 Testing Beanie with simple model...")
        await init_beanie(
            database=database, 
            document_models=[SimpleUser]
        )
        print("✅ Simple Beanie initialization successful!")
        
        # Test creating a simple user
        print("👤 Testing simple user creation...")
        simple_user = SimpleUser(
            username="test_user", 
            email="test@example.com"
        )
        await simple_user.save()
        print("✅ Simple user created!")
        
        # Query the user
        found_user = await SimpleUser.find_one({"email": "test@example.com"})
        if found_user:
            print(f"✅ Found user: {found_user.username}")
            # Clean up
            await found_user.delete()
            print("✅ Test user deleted")
        
        client.close()
        print("✅ Simple database test passed!")
        
        # Now try with the real User model
        print("\n🔧 Testing Real User Model")
        print("==========================")
        
        # Re-connect for real test
        client = AsyncIOMotorClient(settings.mongodb_uri)
        database = client[settings.database_name]
        
        # Import real models
        from app.db.models import User
        
        print("🔮 Testing with real User model...")
        await init_beanie(
            database=database, 
            document_models=[User]
        )
        print("✅ Real User model initialization successful!")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {type(e).__name__}: {e}")
        import traceback
        print(f"🔍 Traceback:\n{traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_simple_database())