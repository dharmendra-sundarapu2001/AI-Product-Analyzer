from pydantic_settings import BaseSettings
from typing import List
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # API Keys
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    CHATGPT_TOKEN: str = os.getenv("CHATGPT_TOKEN", "")
    
    # Database (Updated for psycopg2-binary and SQLAlchemy 2.0)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:root@localhost:5431/product_analysis")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "your-jwt-secret-here")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080
    
    # Google OAuth
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID", "")
    
    # CORS
    ALLOWED_HOSTS: List[str] = ["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"]
    
    # AI Models
    PRIMARY_AI_MODEL: str = "gemini-1.5-flash"
    FALLBACK_AI_MODEL: str = "gemini-2.0-flash-exp"
    OPENAI_MODEL: str = "gpt-4"
    
    # Web Scraping
    SCRAPING_DELAY: float = 1.0
    MAX_CONCURRENT_REQUESTS: int = 5
    REQUEST_TIMEOUT: int = 30
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 3600  # 1 hour
    
    # Application Settings
    MAX_SOURCES_PER_PRODUCT: int = 20
    MAX_REVIEWS_PER_SOURCE: int = 50
    MIN_REVIEW_LENGTH: int = 10
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": True
    }

settings = Settings()
