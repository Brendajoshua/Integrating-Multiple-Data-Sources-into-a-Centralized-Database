#!/usr/bin/env python3
"""
ETL Runner for Centralized-Database project.
Run the complete ETL process for customer and product data.
"""

import argparse
import logging
import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.utils.config import Config
from src.utils.logger import setup_logger
from src.integration.customer_integrator import CustomerIntegrator
from src.integration.product_integrator import ProductIntegrator
from src.scripts.data_generator import generate_sample_data

# Setup logging
logger = setup_logger(__name__)

def run_customer_etl(source_type: str = 'csv') -> bool:
    """Run customer data ETL process"""
    logger.info("=" * 60)
    logger.info("Customer Data ETL Process")
    logger.info("=" * 60)
    
    integrator = CustomerIntegrator()
    
    try:
        if source_type == 'csv':
            csv_path = Config.SOURCE_DIR / "customers.csv"
            
            if not csv_path.exists():
                logger.warning(f"Customer CSV not found at {csv_path}")
                logger.info("Generating sample customer data...")
                generate_sample_data(type='customers')
            
            result = integrator.integrate_from_csv(csv_path)
        elif source_type == 'api':
            # Example API endpoint - replace with actual
            api_endpoint = "https://api.example.com/customers"
            result = integrator.integrate_from_api(api_endpoint)
        else:
            logger.error(f"Unknown source type: {source_type}")
            return False
        
        if result['status'] == 'success':
            logger.info(f"✅ Customer ETL completed successfully!")
            logger.info(f"   Processed: {result.get('processed', 0)}")
            logger.info(f"   Inserted: {result.get('inserted', 0)}")
            logger.info(f"   Updated: {result.get('updated', 0)}")
            logger.info(f"   Failed: {result.get('failed', 0)}")
            return True
        else:
            logger.error(f"❌ Customer ETL failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        logger.error(f"Customer ETL process failed: {e}", exc_info=True)
        return False

def run_product_etl(source_type: str = 'csv') -> bool:
    """Run product data ETL process"""
    logger.info("=" * 60)
    logger.info("Product Data ETL Process")
    logger.info("=" * 60)
    
    integrator = ProductIntegrator()
    
    try:
        if source_type == 'csv':
            csv_path = Config.SOURCE_DIR / "products.csv"
            
            if not csv_path.exists():
                logger.warning(f"Product CSV not found at {csv_path}")
                logger.info("Generating sample product data...")
                generate_sample_data(type='products')
            
            result = integrator.integrate_from_csv(csv_path)
        elif source_type == 'api':
            result = integrator.integrate_from_api()
        else:
            logger.error(f"Unknown source type: {source_type}")
            return False
        
        if result['status'] == 'success':
            logger.info(f"✅ Product ETL completed successfully!")
            logger.info(f"   Processed: {result.get('processed', 0)}")
            logger.info(f"   Inserted: {result.get('inserted', 0)}")
            logger.info(f"   Updated: {result.get('updated', 0)}")
            logger.info(f"   Failed: {result.get('failed', 0)}")
            return True
        else:
            logger.error(f"❌ Product ETL failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        logger.error(f"Product ETL process failed: {e}", exc_info=True)
        return False

def run_order_generation():
    """Generate sample order data"""
    logger.info("=" * 60)
    logger.info("Order Data Generation")
    logger.info("=" * 60)
    
    try:
        from src.scripts.data_generator import generate_sample_orders
        result = generate_sample_orders()
        
        if result['status'] == 'success':
            logger.info(f"✅ Order generation completed!")
            logger.info(f"   Orders created: {result.get('orders_created', 0)}")
            logger.info(f"   Order items: {result.get('items_created', 0)}")
            return True
        else:
            logger.error(f"❌ Order generation failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        logger.error(f"Order generation failed: {e}", exc_info=True)
        return False

def run_data_quality_check():
    """Run data quality checks"""
    logger.info("=" * 60)
    logger.info("Data Quality Check")
    logger.info("=" * 60)
    
    try:
        from src.utils.database import DatabaseManager
        
        with DatabaseManager.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.callproc('sp_refresh_data_quality_metrics')
                conn.commit()
        
        # Display metrics
        query = """
        SELECT 
            table_name,
            metric_date,
            total_records,
            valid_records,
            completeness_score,
            data_freshness_hours
        FROM data_quality_metrics 
        WHERE metric_date = CURDATE()
        ORDER BY table_name
        """
        
        metrics = DatabaseManager.execute_query(query)
        
        logger.info("Data Quality Metrics:")
        logger.info("-" * 80)
        for metric in metrics:
            logger.info(f"  {metric['table_name']:15} | "
                       f"Records: {metric['total_records']:6} | "
                       f"Valid: {metric['valid_records']:6} | "
                       f"Score: {metric['completeness_score']:6.1f}%")
        logger.info("-" * 80)
        
        return True
        
    except Exception as e:
        logger.error(f"Data quality check failed: {e}")
        return False

def main():
    """Main ETL runner"""
    parser = argparse.ArgumentParser(description="Run ETL processes for Centralized-Database")
    parser.add_argument('--full-sync', action='store_true', help='Run complete ETL sync')
    parser.add_argument('--customers', action='store_true', help='Sync customer data only')
    parser.add_argument('--products', action='store_true', help='Sync product data only')
    parser.add_argument('--orders', action='store_true', help='Generate sample orders')
    parser.add_argument('--quality', action='store_true', help='Run data quality check')
    parser.add_argument('--source', choices=['csv', 'api'], default='csv', help='Data source type')
    
    args = parser.parse_args()
    
    # If no specific option, run full sync
    if not any([args.full_sync, args.customers, args.products, args.orders, args.quality]):
        args.full_sync = True
    
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info("Centralized-Database ETL Runner")
    logger.info(f"Start Time: {start_time}")
    logger.info("=" * 60)
    
    success = True
    
    try:
        # Validate configuration
        Config.validate_config()
        logger.info("✓ Configuration validated")
        
        # Run selected processes
        if args.full_sync or args.customers:
            if not run_customer_etl(args.source):
                success = False
        
        if args.full_sync or args.products:
            if not run_product_etl(args.source):
                success = False
        
        if args.full_sync or args.orders:
            if not run_order_generation():
                success = False
        
        if args.full_sync or args.quality:
            if not run_data_quality_check():
                success = False
        
        # Calculate execution time
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        logger.info("=" * 60)
        logger.info("ETL Process Summary")
        logger.info(f"Status: {'✅ SUCCESS' if success else '❌ FAILED'}")
        logger.info(f"Duration: {duration:.2f} seconds")
        logger.info(f"End Time: {end_time}")
        logger.info("=" * 60)
        
        return success
        
    except Exception as e:
        logger.error(f"ETL runner failed: {e}", exc_info=True)
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)