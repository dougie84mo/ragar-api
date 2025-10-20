from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import logging

from ..config import settings
from .models import (
    GameConnection, 
    User, 
    Build, 
    ChatSession, 
    GameData, 
    KnowledgeBase,
    TrainingDataset,
    TrainingPipeline,
    AdminActivity,
    Platform,
    GameTag,
    Game,
    GameVersion,
    GameProvider,
    ProviderConnection,
)

logger = logging.getLogger(__name__)

class Database:
    client: AsyncIOMotorClient = None
    database = None

# Global database instance
database = Database()

async def init_database():
    """Initialize database connection and models"""
    
    # Try different SSL configurations
    ssl_configs = [
        {
            "name": "TLS Insecure (Skip all SSL verification)",
            "config": {
                "tls": True,
                "tlsInsecure": True,  # This alone should skip all verification
                "connectTimeoutMS": 10000,  # Reduced timeout
                "socketTimeoutMS": 10000,
                "serverSelectionTimeoutMS": 10000,
            }
        },
        {
            "name": "TLS Allow Invalid Certificates",
            "config": {
                "tls": True,
                "tlsAllowInvalidCertificates": True,
                "tlsAllowInvalidHostnames": True,
                "connectTimeoutMS": 10000,
                "socketTimeoutMS": 10000,
                "serverSelectionTimeoutMS": 10000,
            }
        },
        {
            "name": "SSL Allow Invalid Certificates",
            "config": {
                "ssl": True,
                "tlsAllowInvalidCertificates": True,
                "connectTimeoutMS": 10000,
                "socketTimeoutMS": 10000,
                "serverSelectionTimeoutMS": 10000,
            }
        },
        {
            "name": "Basic SSL",
            "config": {
                "ssl": True,
                "connectTimeoutMS": 10000,
                "socketTimeoutMS": 10000,
                "serverSelectionTimeoutMS": 10000,
            }
        }
    ]
    
    for ssl_config in ssl_configs:
        try:
            logging.info(f"🔮 RAGAR: Trying {ssl_config['name']}...")
            logging.info(f"🔮 RAGAR: Database URI: {settings.mongodb_uri[:50]}...")
            logging.info(f"🔮 RAGAR: Database Name: {settings.database_name}")
            
            # Create MongoDB connection with current SSL configuration
            database.client = AsyncIOMotorClient(
                settings.mongodb_uri,
                **ssl_config['config']
            )
            database.database = database.client[settings.database_name]
            
            # Test the connection with timeout
            logging.info("🔮 RAGAR: Testing MongoDB connection...")
            
            # Use asyncio.wait_for to add an additional timeout layer
            import asyncio
            try:
                await asyncio.wait_for(
                    database.client.admin.command('ping'), 
                    timeout=10.0  # 10 second timeout
                )
                logging.info(f"✅ RAGAR: MongoDB connection successful with {ssl_config['name']}!")
                break  # Success! Exit the loop
            except asyncio.TimeoutError:
                raise Exception("Connection timeout after 10 seconds")
            
        except Exception as config_error:
            logging.warning(f"⚠️ RAGAR: {ssl_config['name']} failed: {str(config_error)}")
            if database.client:
                database.client.close()
                database.client = None
            continue  # Try next configuration
    
    # If we get here and no client is connected, all configs failed
    if not database.client:
        raise Exception("All SSL configurations failed. Unable to connect to MongoDB Atlas.")
    
    try:
        
        # Test database access
        logging.info(f"🔮 RAGAR: Testing database '{settings.database_name}' access...")
        collections = await database.database.list_collection_names()
        logging.info(f"🔮 RAGAR: Database accessible. Found {len(collections)} existing collections: {collections}")
        
        # Initialize Beanie with all document models
        logging.info("🔮 RAGAR: Initializing Beanie document models...")
        await init_beanie(
            database=database.database, 
            document_models=[
                GameConnection, 
                User, 
                Build, 
                ChatSession, 
                GameData, 
                KnowledgeBase,
                TrainingDataset,
                TrainingPipeline,
                AdminActivity,
                Platform,
                GameTag,
                Game,
                GameVersion,
                GameProvider,
                ProviderConnection,
            ]
        )
        
        logging.info("✅ RAGAR: All database models initialized successfully")
        logging.info("🧠 RAGAR: Ready for neural gaming intelligence!")
        
    except Exception as error:
        logging.error(f"❌ RAGAR: Database initialization failed: {error}")
        logging.error(f"❌ RAGAR: Error type: {type(error).__name__}")
        import traceback
        logging.error(f"❌ RAGAR: Full traceback: {traceback.format_exc()}")
        
        logging.info("🔧 RAGAR: MongoDB Setup Required!")
        logging.info("==================================================")
        logging.info("To fix this, you have two options:")
        logging.info("")
        logging.info("📦 Option 1: Install MongoDB locally")
        logging.info("   Download: https://www.mongodb.com/try/download/community")
        logging.info("   Or use Docker: docker run -d -p 27017:27017 mongo")
        logging.info("")
        logging.info("☁️ Option 2: Use MongoDB Atlas (Free tier)")
        logging.info("   1. Create account: https://cloud.mongodb.com/")
        logging.info("   2. Create cluster and get connection string")
        logging.info("   3. Set MONGODB_URI in backend/.env")
        logging.info("")
        logging.info("🔮 RAGAR will continue with limited functionality...")
        logging.info("==================================================")
        raise

async def close_database():
    """Close database connection"""
    if database.client:
        database.client.close()
        logging.info("🔮 RAGAR: Database connection closed")

async def get_database():
    """Get database instance"""
    return database.database 