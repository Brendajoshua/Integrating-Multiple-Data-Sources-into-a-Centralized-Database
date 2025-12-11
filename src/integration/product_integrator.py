"""
Product data integration module.
Handles importing product data from external sources.
"""

import pandas as pd
import logging
from typing import Dict, Optional
from datetime import datetime
import uuid
from pathlib import Path
from src.utils.database import DatabaseManager
from src.utils.config import Config
from src.integration.data_validator import ProductValidator

logger = logging.getLogger(__name__)

class ProductIntegrator:
    """Integrate product data from external sources"""
    
    def __init__(self):
        self.validator = ProductValidator()
        self.batch_id = str(uuid.uuid4())
    
    def integrate_from_csv(self, csv_path: Path) -> Dict:
        """Integrate product data from CSV file"""
        log_id = self._start_etl_log("product_csv_import", "CSV")
        
        try:
            logger.info(f"Starting product CSV integration: {csv_path}")
            
            # Load CSV
            df = pd.read_csv(csv_path)
            logger.info(f"Loaded {len(df)} records from CSV")
            
            # Validate data
            validated_df, validation_report = self.validator.validate(df)
            
            if len(validated_df) == 0:
                raise ValueError("No valid product records after validation")
            
            # Load to staging
            staging_count = self._load_to_staging(validated_df)
            
            # Merge to target
            result = self._merge_products()
            
            # Update ETL log
            self._update_etl_log(
                log_id,
                records_processed=len(df),
                records_inserted=result['inserted'],
                records_updated=result['updated'],
                records_failed=result['failed'],
                status='completed'
            )
            
            logger.info(f"Product CSV integration completed: {result}")
            
            return {
                "status": "success",
                **result,
                "validation": validation_report
            }
            
        except Exception as e:
            logger.error(f"Product CSV integration failed: {e}", exc_info=True)
            self._update_etl_log(log_id, status='failed', error_message=str(e))
            return {"status": "failed", "error": str(e)}
    
    def integrate_from_api(self, api_endpoint: Optional[str] = None) -> Dict:
        """Integrate product data from API"""
        log_id = self._start_etl_log("product_api_import", "API")
        
        try:
            endpoint = api_endpoint or Config.PRODUCT_API_URL
            logger.info(f"Starting product API integration: {endpoint}")
            
            # Import requests
            import requests
            
            # Fetch data
            response = requests.get(endpoint, timeout=Config.API_TIMEOUT)
            response.raise_for_status()
            
            data = response.json()
            products = data.get('products', [])
            
            if not products:
                logger.warning("No products returned from API")
                return {"status": "success", "message": "No data to import"}
            
            # Convert to DataFrame
            df = pd.DataFrame(products)
            logger.info(f"Retrieved {len(df)} products from API")
            
            # Process data
            validated_df, validation_report = self.validator.validate(df)
            
            if len(validated_df) > 0:
                self._load_to_staging(validated_df)
                result = self._merge_products()
                
                self._update_etl_log(
                    log_id,
                    records_processed=len(df),
                    records_inserted=result['inserted'],
                    records_updated=result['updated'],
                    records_failed=result['failed'],
                    status='completed'
                )
                
                return {
                    "status": "success",
                    **result,
                    "validation": validation_report
                }
            else:
                raise ValueError("No valid data after validation")
                
        except Exception as e:
            logger.error(f"Product API integration failed: {e}")
            self._update_etl_log(log_id, status='failed', error_message=str(e))
            return {"status": "failed", "error": str(e)}
    
    def _load_to_staging(self, df: pd.DataFrame) -> int:
        """Load validated data to staging table"""
        try:
            staging_data = []
            
            for _, row in df.iterrows():
                staging_data.append((
                    str(row.get('product_id', '')),
                    str(row.get('product_name', row.get('name', row.get('title', '')))),
                    str(row.get('description', '')),
                    str(row.get('category', '')),
                    float(row.get('price', 0)),
                    int(row.get('stock_quantity', row.get('stock', row.get('quantity', 0)))),
                    str(row.get('brand', '')),
                    str(row.get('supplier_name', row.get('supplier', ''))),
                    'API',
                    self.batch_id,
                    True,
                    ''
                ))
            
            # Insert in batches
            batch_size = Config.BATCH_SIZE
            total_inserted = 0
            
            for i in range(0, len(staging_data), batch_size):
                batch = staging_data[i:i + batch_size]
                
                query = """
                INSERT INTO staging_products 
                (source_product_id, product_name, description, category, price, 
                 stock_quantity, brand, supplier_name, source_system, batch_id, is_valid, validation_errors)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                inserted = DatabaseManager.execute_many(query, batch)
                total_inserted += inserted
                logger.info(f"Batch inserted: {inserted} records")
            
            logger.info(f"Total loaded to staging: {total_inserted} records")
            return total_inserted
            
        except Exception as e:
            logger.error(f"Failed to load to staging: {e}")
            raise
    
    def _merge_products(self) -> Dict:
        """Merge staging data into products table"""
        try:
            with DatabaseManager.get_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Insert new products
                    insert_query = """
                    INSERT INTO products 
                    (product_id, product_name, description, category, price, 
                     stock_quantity, brand, supplier_name, source_system)
                    SELECT 
                        sp.source_product_id,
                        sp.product_name,
                        sp.description,
                        sp.category,
                        sp.price,
                        sp.stock_quantity,
                        sp.brand,
                        sp.supplier_name,
                        sp.source_system
                    FROM staging_products sp
                    LEFT JOIN products p ON sp.source_product_id = p.product_id
                    WHERE sp.is_valid = TRUE 
                        AND p.product_id IS NULL
                    """
                    cursor.execute(insert_query)
                    inserted = cursor.rowcount
                    
                    # Update existing products
                    update_query = """
                    UPDATE products p
                    JOIN staging_products sp ON p.product_id = sp.source_product_id
                    SET 
                        p.product_name = sp.product_name,
                        p.description = sp.description,
                        p.category = sp.category,
                        p.price = sp.price,
                        p.stock_quantity = sp.stock_quantity,
                        p.brand = sp.brand,
                        p.supplier_name = sp.supplier_name,
                        p.source_system = sp.source_system,
                        p.last_updated = CURRENT_TIMESTAMP
                    WHERE sp.is_valid = TRUE
                        AND (p.product_name != sp.product_name 
                             OR ABS(p.price - sp.price) > 0.01
                             OR p.stock_quantity != sp.stock_quantity
                             OR p.category != sp.category)
                    """
                    cursor.execute(update_query)
                    updated = cursor.rowcount
                    
                    # Count failed records
                    cursor.execute("""
                        SELECT COUNT(*) FROM staging_products 
                        WHERE is_valid = FALSE AND batch_id = %s
                    """, (self.batch_id,))
                    failed = cursor.fetchone()[0]
                    
                    # Clean up staging
                    cursor.execute("DELETE FROM staging_products WHERE batch_id = %s", (self.batch_id,))
                    
                    conn.commit()
                    
                    logger.info(f"Merged products: {inserted} inserted, {updated} updated, {failed} failed")
                    
                    return {
                        "inserted": inserted,
                        "updated": updated,
                        "failed": failed,
                        "total": inserted + updated + failed
                    }
                    
        except Exception as e:
            logger.error(f"Failed to merge products: {e}")
            return {"inserted": 0, "updated": 0, "failed": 0, "total": 0}
    
    def _start_etl_log(self, process_name: str, source_system: str) -> int:
        """Start ETL log entry"""
        try:
            with DatabaseManager.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO etl_logs (process_name, source_system, status)
                        VALUES (%s, %s, 'started')
                    """, (process_name, source_system))
                    log_id = cursor.lastrowid
                    conn.commit()
                    return log_id
        except Exception as e:
            logger.warning(f"Failed to create ETL log: {e}")
            return 0
    
    def _update_etl_log(self, log_id: int, **kwargs):
        """Update ETL log entry"""
        if log_id == 0:
            return
        
        try:
            with DatabaseManager.get_connection() as conn:
                with conn.cursor() as cursor:
                    update_fields = ["end_time = CURRENT_TIMESTAMP"]
                    params = []
                    
                    for key, value in kwargs.items():
                        if key == 'status':
                            update_fields.append("status = %s")
                            params.append(value)
                        elif key == 'error_message':
                            update_fields.append("error_message = %s")
                            params.append(str(value)[:1000])
                        elif key in ['records_processed', 'records_inserted', 'records_updated', 'records_failed']:
                            update_fields.append(f"{key} = %s")
                            params.append(value)
                    
                    query = f"UPDATE etl_logs SET {', '.join(update_fields)} WHERE log_id = %s"
                    params.append(log_id)
                    cursor.execute(query, tuple(params))
                    conn.commit()
                    
        except Exception as e:
            logger.warning(f"Failed to update ETL log: {e}")