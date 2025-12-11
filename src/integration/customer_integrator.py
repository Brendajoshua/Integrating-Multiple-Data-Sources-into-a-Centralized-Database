"""
Customer data integration module.
Handles importing customer data from various sources.
"""

import pandas as pd
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import uuid
from pathlib import Path
from typing import Dict
from src.utils.database import DatabaseManager
from src.utils.config import Config
from src.integration.data_validator import CustomerValidator

logger = logging.getLogger(__name__)

class CustomerIntegrator:
    """Integrate customer data from source systems"""
    
    def __init__(self):
        self.validator = CustomerValidator()
        self.batch_id = str(uuid.uuid4())
    
    def integrate_from_csv(self, csv_path: Path) -> Dict:
        """Integrate customer data from CSV file"""
        log_id = self._start_etl_log("customer_csv_import", "CSV")
        
        try:
            logger.info(f"Starting customer CSV integration: {csv_path}")
            
            # Load CSV
            df = pd.read_csv(csv_path)
            logger.info(f"Loaded {len(df)} records from CSV")
            
            # Validate data
            validated_df, validation_report = self.validator.validate(df)
            
            if len(validated_df) == 0:
                raise ValueError("No valid customer records after validation")
            
            # Load to staging
            staging_count = self._load_to_staging(validated_df)
            
            # Merge to target
            result = self._merge_customers()
            
            # Update ETL log
            self._update_etl_log(
                log_id,
                records_processed=len(df),
                records_inserted=result['inserted'],
                records_updated=result['updated'],
                records_failed=result['failed'],
                status='completed'
            )
            
            # Log validation report
            logger.info(f"Validation report: {validation_report}")
            
            return {
                "status": "success",
                "processed": len(df),
                "inserted": result['inserted'],
                "updated": result['updated'],
                "failed": result['failed'],
                "validation": validation_report
            }
            
        except Exception as e:
            logger.error(f"Customer CSV integration failed: {e}", exc_info=True)
            self._update_etl_log(log_id, status='failed', error_message=str(e))
            return {"status": "failed", "error": str(e)}
    
    def integrate_from_api(self, api_endpoint: str, api_key: Optional[str] = None) -> Dict:
        """Integrate customer data from API"""
        log_id = self._start_etl_log("customer_api_import", "API")
        
        try:
            logger.info(f"Starting customer API integration: {api_endpoint}")
            
            # Import requests only when needed
            import requests
            
            headers = {}
            if api_key:
                headers['Authorization'] = f'Bearer {api_key}'
            
            # Fetch data from API
            response = requests.get(api_endpoint, headers=headers, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            customers = data.get('customers', [])
            
            if not customers:
                logger.warning("No customers returned from API")
                return {"status": "success", "message": "No data to import"}
            
            # Convert to DataFrame
            df = pd.DataFrame(customers)
            logger.info(f"Retrieved {len(df)} customers from API")
            
            # Process data
            validated_df, validation_report = self.validator.validate(df)
            
            if len(validated_df) > 0:
                self._load_to_staging(validated_df)
                result = self._merge_customers()
                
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
            logger.error(f"Customer API integration failed: {e}")
            self._update_etl_log(log_id, status='failed', error_message=str(e))
            return {"status": "failed", "error": str(e)}
    
    def _load_to_staging(self, df: pd.DataFrame) -> int:
        """Load validated data to staging table"""
        try:
            # Prepare data for staging
            staging_data = []
            for _, row in df.iterrows():
                staging_data.append((
                    int(row.get('customer_id', 0)),
                    str(row.get('first_name', '')),
                    str(row.get('last_name', '')),
                    str(row.get('email', '')),
                    str(row.get('phone', '')),
                    str(row.get('address', '')),
                    str(row.get('city', '')),
                    str(row.get('state', '')),
                    str(row.get('country', 'USA')),
                    str(row.get('postal_code', '')),
                    'CSV',  # source_system
                    self.batch_id,
                    True,  # is_valid
                    ''  # validation_errors
                ))
            
            # Insert into staging
            query = """
            INSERT INTO staging_customers 
            (source_customer_id, first_name, last_name, email, phone, address, 
             city, state, country, postal_code, source_system, batch_id, is_valid, validation_errors)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            count = DatabaseManager.execute_many(query, staging_data)
            logger.info(f"Loaded {count} records to staging_customers")
            
            return count
            
        except Exception as e:
            logger.error(f"Failed to load to staging: {e}")
            raise
    
    def _merge_customers(self) -> Dict:
        """Merge staging data into customers table"""
        try:
            with DatabaseManager.get_connection() as conn:
                with conn.cursor() as cursor:
                    
                    # Insert new customers
                    insert_query = """
                    INSERT INTO customers 
                    (customer_id, first_name, last_name, email, phone, address, 
                     city, state, country, postal_code)
                    SELECT 
                        sc.source_customer_id,
                        sc.first_name,
                        sc.last_name,
                        sc.email,
                        sc.phone,
                        sc.address,
                        sc.city,
                        sc.state,
                        sc.country,
                        sc.postal_code
                    FROM staging_customers sc
                    LEFT JOIN customers c ON sc.source_customer_id = c.customer_id
                    WHERE sc.is_valid = TRUE 
                        AND c.customer_id IS NULL
                    """
                    cursor.execute(insert_query)
                    inserted = cursor.rowcount
                    
                    # Update existing customers
                    update_query = """
                    UPDATE customers c
                    JOIN staging_customers sc ON c.customer_id = sc.source_customer_id
                    SET 
                        c.first_name = sc.first_name,
                        c.last_name = sc.last_name,
                        c.email = sc.email,
                        c.phone = sc.phone,
                        c.address = sc.address,
                        c.city = sc.city,
                        c.state = sc.state,
                        c.country = sc.country,
                        c.postal_code = sc.postal_code,
                        c.updated_at = CURRENT_TIMESTAMP
                    WHERE sc.is_valid = TRUE
                        AND (c.first_name != sc.first_name 
                             OR c.last_name != sc.last_name
                             OR c.email != sc.email
                             OR c.phone != sc.phone)
                    """
                    cursor.execute(update_query)
                    updated = cursor.rowcount
                    
                    # Count failed records
                    cursor.execute("""
                        SELECT COUNT(*) FROM staging_customers 
                        WHERE is_valid = FALSE AND batch_id = %s
                    """, (self.batch_id,))
                    failed = cursor.fetchone()[0]
                    
                    # Clean up staging
                    cursor.execute("DELETE FROM staging_customers WHERE batch_id = %s", (self.batch_id,))
                    
                    conn.commit()
                    
                    logger.info(f"Merged customers: {inserted} inserted, {updated} updated, {failed} failed")
                    
                    return {
                        "inserted": inserted,
                        "updated": updated,
                        "failed": failed,
                        "total": inserted + updated + failed
                    }
                    
        except Exception as e:
            logger.error(f"Failed to merge customers: {e}")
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
                    update_fields = []
                    params = []
                    
                    for key, value in kwargs.items():
                        if key == 'status':
                            update_fields.append("status = %s")
                            params.append(value)
                        elif key == 'error_message':
                            update_fields.append("error_message = %s")
                            params.append(str(value)[:1000])  # Limit length
                        elif key in ['records_processed', 'records_inserted', 'records_updated', 'records_failed']:
                            update_fields.append(f"{key} = %s")
                            params.append(value)
                    
                    update_fields.append("end_time = CURRENT_TIMESTAMP")
                    
                    if update_fields:
                        query = f"UPDATE etl_logs SET {', '.join(update_fields)} WHERE log_id = %s"
                        params.append(log_id)
                        cursor.execute(query, tuple(params))
                        conn.commit()
                        
        except Exception as e:
            logger.warning(f"Failed to update ETL log: {e}")