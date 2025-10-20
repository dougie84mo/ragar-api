#!/usr/bin/env python3
"""
MongoDB Atlas Connection Test with Multiple SSL Configurations
Tests different SSL configurations to find one that works
"""

import asyncio
import ssl
from motor.motor_asyncio import AsyncIOMotorClient
import logging

logging.basicConfig(level=logging.INFO)

# Your MongoDB credentials (from .env)
USERNAME = "douglasrich9215"
PASSWORD = "J3jJAr9damLDSlu7"
DATABASE = "gamer_ai"

# Different connection string formats to try
CONNECTION_CONFIGS = [
    {
        "name": "Standard Connection (No SRV) with SSL Bypass",
        "uri": f"mongodb://{USERNAME}:{PASSWORD}@ac-kb2eh7r-shard-00-00.lmbzf7c.mongodb.net:27017,ac-kb2eh7r-shard-00-01.lmbzf7c.mongodb.net:27017,ac-kb2eh7r-shard-00-02.lmbzf7c.mongodb.net:27017/{DATABASE}?ssl=true&replicaSet=atlas-co8zzl-shard-0&authSource=admin&retryWrites=true&w=majority&tlsAllowInvalidCertificates=true",
        "options": {
            "ssl": True,
            "ssl_cert_reqs": ssl.CERT_NONE,
            "tlsAllowInvalidCertificates": True,
            "tlsAllowInvalidHostnames": True,
            "connectTimeoutMS": 30000,
            "serverSelectionTimeoutMS": 30000,
        }
    },
    {
        "name": "SRV Connection with SSL Bypass", 
        "uri": f"mongodb+srv://{USERNAME}:{PASSWORD}@cluster0.lmbzf7c.mongodb.net/{DATABASE}?retryWrites=true&w=majority&tlsAllowInvalidCertificates=true",
        "options": {
            "ssl": True,
            "ssl_cert_reqs": ssl.CERT_NONE,
            "tlsAllowInvalidCertificates": True,
            "tlsAllowInvalidHostnames": True,
            "connectTimeoutMS": 30000,
            "serverSelectionTimeoutMS": 30000,
        }
    },
    {
        "name": "Minimal SSL Configuration",
        "uri": f"mongodb://{USERNAME}:{PASSWORD}@ac-kb2eh7r-shard-00-00.lmbzf7c.mongodb.net:27017/{DATABASE}?ssl=true&authSource=admin",
        "options": {
            "ssl": True,
            "connectTimeoutMS": 30000,
            "serverSelectionTimeoutMS": 30000,
        }
    }
]

async def test_connection(config):
    """Test a specific MongoDB connection configuration"""
    print(f"\n🔧 Testing: {config['name']}")
    print(f"URI: {config['uri'][:80]}...")
    
    try:
        client = AsyncIOMotorClient(config['uri'], **config['options'])
        
        # Test connection
        await client.admin.command('ping')
        print(f"✅ Connection successful!")
        
        # Test database access
        db = client[DATABASE]
        collections = await db.list_collection_names()
        print(f"✅ Database accessible. Collections: {len(collections)}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

async def main():
    print("🔧 MongoDB Atlas Connection Test")
    print("=" * 50)
    
    success_count = 0
    
    for config in CONNECTION_CONFIGS:
        success = await test_connection(config)
        if success:
            success_count += 1
            print(f"✅ SUCCESS: {config['name']} works!")
            break  # Use the first working configuration
    
    print(f"\n📊 Results: {success_count}/{len(CONNECTION_CONFIGS)} configurations worked")
    
    if success_count == 0:
        print("\n❌ All configurations failed. Recommendations:")
        print("1. Check MongoDB Atlas network access settings")
        print("2. Verify IP whitelist includes your server IP")
        print("3. Confirm credentials are correct")
        print("4. Check if cluster is paused")

if __name__ == "__main__":
    asyncio.run(main())
