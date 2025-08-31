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
    try:
        # Create MongoDB connection
        database.client = AsyncIOMotorClient(settings.mongodb_uri)
        database.database = database.client[settings.database_name]
        
        # Test the connection
        await database.client.admin.command('ping')
        logging.info("🔮 RAGAR: MongoDB connection established")
        
        # Initialize Beanie with all document models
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