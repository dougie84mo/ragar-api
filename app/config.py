from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    """Application configuration from environment variables"""
    
    # Database
    mongodb_uri: str = Field(..., env="MONGODB_URI")
    database_name: str = Field(default="gamer_ai", env="DATABASE_NAME")
    
    # Authentication - matching your exact .env
    jwt_secret: str = Field(..., env="JWT_SECRET")
    jwt_expires_in: str = Field(default="7d", env="JWT_EXPIRES_IN")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    
    # OpenAI/AI Configuration
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    
    # Pinecone Vector Database
    pinecone_api_key: str = Field(..., env="PINECONE_API_KEY")
    pinecone_environment: str = Field(default="gcp-starter", env="PINECONE_ENVIRONMENT")
    pinecone_index_name: str = Field(default="gamer-ai-knowledge", env="PINECONE_INDEX_NAME")
    
    # Gaming APIs - exact match to your config
    bungie_api_key: str = Field(..., env="BUNGIE_API_KEY")
    bungie_client_id: Optional[str] = Field(None, env="BUNGIE_CLIENT_ID")
    bungie_client_secret: Optional[str] = Field(None, env="BUNGIE_CLIENT_SECRET")
    
    blizzard_client_id: str = Field(..., env="BLIZZARD_CLIENT_ID")
    blizzard_client_secret: str = Field(..., env="BLIZZARD_CLIENT_SECRET")
    
    steam_api_key: Optional[str] = Field(None, env="STEAM_API_KEY")
    
    # Epic Games API Configuration
    epic_client_id: Optional[str] = Field(None, env="EPIC_CLIENT_ID")
    epic_client_secret: Optional[str] = Field(None, env="EPIC_CLIENT_SECRET")
    
    # Server Configuration
    port: int = Field(default=4000, env="PORT")  # Matching your port 4000
    node_env: str = Field(default="development", env="NODE_ENV")
    frontend_url: str = Field(default="http://localhost:5173", env="FRONTEND_URL")
    
    # Rate Limiting
    rate_limit_window_ms: int = Field(default=900000, env="RATE_LIMIT_WINDOW_MS")
    rate_limit_max_requests: int = Field(default=100, env="RATE_LIMIT_MAX_REQUESTS")
    
    # Logging
    log_level: str = Field(default="info", env="LOG_LEVEL")
    
    # Neural-Net Configuration (Advanced)
    neural_similarity_threshold: float = Field(default=0.7, env="NEURAL_SIMILARITY_THRESHOLD")
    neural_cross_game_insights: bool = Field(default=True, env="NEURAL_CROSS_GAME_INSIGHTS")
    neural_training_enabled: bool = Field(default=True, env="NEURAL_TRAINING_ENABLED")
    
    # Python-specific settings
    host: str = Field(default="0.0.0.0", env="HOST")
    debug: bool = Field(default=True, env="DEBUG")  # Enable debug in development
    
    # Neural-Net Configuration
    neural_net_model: str = Field(default="gpt-4-turbo-preview", env="NEURAL_NET_MODEL")
    neural_net_max_tokens: int = Field(default=1500, env="NEURAL_NET_MAX_TOKENS")
    neural_net_temperature: float = Field(default=0.7, env="NEURAL_NET_TEMPERATURE")
    
    class Config:
        env_file = ".env"
        case_sensitive = False

# Global settings instance
settings = Settings() 