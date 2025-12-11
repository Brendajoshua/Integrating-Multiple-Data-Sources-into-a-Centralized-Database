import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

class Config:
    """Application configuration"""
    
    # Database configuration
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", 3306))
    DB_NAME = os.getenv("DB_NAME", "centralized_db")
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "password123")
    
    # File paths
    PROJECT_ROOT = Path(__file__).parent.parent.parent
    DATA_DIR = PROJECT_ROOT / "data"
    SOURCE_DIR = DATA_DIR / "source"
    EXPORT_DIR = DATA_DIR / "exports"
    LOGS_DIR = PROJECT_ROOT / "logs"
    
    # API configuration
    PRODUCT_API_URL = os.getenv("PRODUCT_API_URL", "https://dummyjson.com/products")
    API_TIMEOUT = int(os.getenv("API_TIMEOUT", 30))
    
    # Integration settings
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", 1000))
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", 3))
    
    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE = LOGS_DIR / "centralized_db.log"
    
    @classmethod
    def validate_config(cls):
        """Validate configuration"""
        required_vars = ["DB_HOST", "DB_NAME", "DB_USER"]
        missing = [var for var in required_vars if not getattr(cls, var)]
        
        if missing:
            raise ValueError(f"Missing required configuration: {missing}")
        
        # Create directories
        cls.DATA_DIR.mkdir(exist_ok=True)
        cls.SOURCE_DIR.mkdir(exist_ok=True)
        cls.EXPORT_DIR.mkdir(exist_ok=True)
        cls.LOGS_DIR.mkdir(exist_ok=True)
        
        return True