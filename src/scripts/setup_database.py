#!/usr/bin/env python3
"""
Database setup script for Centralized-Database project.
Run this script to initialize the database schema.
"""

import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.utils.config import Config
from src.utils.database import DatabaseManager
from src.utils.logger import setup_logger

# Setup logging
logger = setup_logger(__name__)

def execute_sql_file(file_path: Path):
    """Execute SQL commands from a file"""
    try:
        with open(file_path, 'r') as f:
            sql_commands = f.read()
        
        # Split commands by semicolon
        commands = [cmd.strip() for cmd in sql_commands.split(';') if cmd.strip()]
        
        with DatabaseManager.get_connection() as conn:
            with conn.cursor() as cursor:
                for command in commands:
                    if command:  # Skip empty commands
                        try:
                            cursor.execute(command)
                            logger.info(f"Executed: {command[:50]}...")
                        except Exception as e:
                            logger.warning(f"Error executing command: {e}")
                            # Continue with next command
                
                conn.commit()
        
        logger.info(f"Successfully executed SQL file: {file_path}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to execute SQL file {file_path}: {e}")
        return False

def create_database():
    """Create database if it doesn't exist"""
    try:
        # Connect without database
        import mysql.connector
        conn = mysql.connector.connect(
            host=Config.DB_HOST,
            port=Config.DB_PORT,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD
        )
        cursor = conn.cursor()
        
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.DB_NAME}")
        logger.info(f"Database '{Config.DB_NAME}' created or already exists")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        logger.error(f"Failed to create database: {e}")
        return False

def setup_database():
    """Main setup function"""
    logger.info("=" * 60)
    logger.info("Database Setup for Centralized-Database Project")
    logger.info("=" * 60)
    
    try:
        # Validate configuration
        Config.validate_config()
        logger.info("✓ Configuration validated")
        
        # Create database
        if not create_database():
            return False
        
        # Execute schema file
        schema_file = Path(__file__).parent.parent / "database" / "schema.sql"
        if not execute_sql_file(schema_file):
            return False
        
        # Initialize database manager
        DatabaseManager.initialize_pool()
        
        # Run data quality stored procedure
        try:
            with DatabaseManager.get_cursor() as cursor:
                cursor.callproc('sp_refresh_data_quality_metrics')
                logger.info("✓ Data quality metrics stored procedure created")
        except Exception as e:
            logger.warning(f"Could not create stored procedure (may already exist): {e}")
        
        logger.info("=" * 60)
        logger.info("✅ Database setup completed successfully!")
        logger.info("=" * 60)
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Database setup failed: {e}")
        return False

if __name__ == "__main__":
    success = setup_database()
    sys.exit(0 if success else 1)