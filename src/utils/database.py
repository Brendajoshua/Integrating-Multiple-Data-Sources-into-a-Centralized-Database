import mysql.connector
from mysql.connector import pooling, Error
import logging
from contextlib import contextmanager
from typing import Optional, Generator
from src.utils.config import Config

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manage database connections with connection pooling"""
    
    _connection_pool: Optional[pooling.MySQLConnectionPool] = None
    
    @classmethod
    def initialize_pool(cls):
        """Initialize connection pool"""
        try:
            cls._connection_pool = pooling.MySQLConnectionPool(
                pool_name="centralized_pool",
                pool_size=10,
                pool_reset_session=True,
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                database=Config.DB_NAME,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                autocommit=False
            )
            logger.info("Database connection pool initialized successfully")
        except Error as e:
            logger.error(f"Error initializing connection pool: {e}")
            raise
    
    @classmethod
    @contextmanager
    def get_connection(self) -> Generator[mysql.connector.connection.MySQLConnection, None, None]:
        """Get database connection from pool"""
        if self._connection_pool is None:
            self.initialize_pool()
        
        connection = None
        try:
            connection = self._connection_pool.get_connection()
            logger.debug("Database connection acquired from pool")
            yield connection
        except Error as e:
            logger.error(f"Error getting database connection: {e}")
            raise
        finally:
            if connection and connection.is_connected():
                connection.close()
                logger.debug("Database connection returned to pool")
    
    @classmethod
    @contextmanager
    def get_cursor(self, connection: Optional[mysql.connector.connection.MySQLConnection] = None):
        """Get database cursor with automatic commit/rollback"""
        close_connection = False
        if connection is None:
            connection = self._connection_pool.get_connection()
            close_connection = True
        
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            yield cursor
            connection.commit()
        except Error as e:
            connection.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if close_connection and connection.is_connected():
                connection.close()
    
    @classmethod
    def execute_query(self, query: str, params: tuple = None, fetch: bool = True):
        """Execute SQL query and return results"""
        try:
            with self.get_connection() as conn:
                with conn.cursor(dictionary=True) as cursor:
                    cursor.execute(query, params or ())
                    if fetch and cursor.description:
                        return cursor.fetchall()
                    return cursor.rowcount
        except Error as e:
            logger.error(f"Query execution failed: {e}")
            raise
    
    @classmethod
    def execute_many(self, query: str, data: list):
        """Execute bulk insert/update"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.executemany(query, data)
                    conn.commit()
                    return cursor.rowcount
        except Error as e:
            logger.error(f"Bulk execution failed: {e}")
            raise

# Initialize on import
DatabaseManager.initialize_pool()