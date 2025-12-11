"""
Sample data generator for testing.
Generates sample customer, product, and order data.
"""

import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List
import logging

from src.utils.config import Config
from src.utils.database import DatabaseManager

logger = logging.getLogger(__name__)

def generate_sample_customers(count: int = 100) -> List[Dict]:
    """Generate sample customer data"""
    first_names = ['John', 'Jane', 'Robert', 'Emily', 'Michael', 'Sarah', 
                   'David', 'Lisa', 'James', 'Maria', 'William', 'Linda']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 
                  'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']
    cities = ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix',
              'Philadelphia', 'San Antonio', 'San Diego', 'Dallas', 'San Jose']
    
    customers = []
    for i in range(1, count + 1):
        first = random.choice(first_names)
        last = random.choice(last_names)
        email = f"{first.lower()}.{last.lower()}{i}@example.com"
        
        customer = {
            'customer_id': i,
            'first_name': first,
            'last_name': last,
            'email': email,
            'phone': f"+1-{random.randint(200, 999)}-{random.randint(200, 999)}-{random.randint(1000, 9999)}",
            'address': f"{random.randint(100, 9999)} {random.choice(['Main', 'Oak', 'Pine', 'Maple', 'Cedar'])} St",
            'city': random.choice(cities),
            'state': random.choice(['NY', 'CA', 'IL', 'TX', 'AZ', 'PA']),
            'country': 'USA',
            'postal_code': f"{random.randint(10000, 99999)}"
        }
        customers.append(customer)
    
    return customers

def generate_sample_products(count: int = 50) -> List[Dict]:
    """Generate sample product data"""
    categories = {
        'Electronics': ['Smartphone', 'Laptop', 'Tablet', 'Headphones', 'Smart Watch'],
        'Clothing': ['T-Shirt', 'Jeans', 'Dress', 'Jacket', 'Sneakers'],
        'Home': ['Chair', 'Table', 'Lamp', 'Rug', 'Curtains'],
        'Books': ['Novel', 'Textbook', 'Biography', 'Cookbook', 'Children\'s Book'],
        'Sports': ['Basketball', 'Soccer Ball', 'Yoga Mat', 'Dumbbells', 'Running Shoes']
    }
    
    brands = {
        'Electronics': ['Apple', 'Samsung', 'Sony', 'Bose', 'Fitbit'],
        'Clothing': ['Nike', 'Adidas', 'Levi\'s', 'H&M', 'Zara'],
        'Home': ['IKEA', 'Home Depot', 'West Elm', 'Crate & Barrel', 'Wayfair'],
        'Books': ['Penguin', 'HarperCollins', 'Simon & Schuster', 'Random House'],
        'Sports': ['Nike', 'Adidas', 'Under Armour', 'Reebok', 'Puma']
    }
    
    products = []
    product_id = 1000
    
    for category, subcategories in categories.items():
        for subcategory in subcategories:
            for _ in range(count // len(categories) // len(subcategories)):
                product_id += 1
                brand = random.choice(brands[category])
                
                product = {
                    'product_id': f'PROD{product_id}',
                    'product_name': f'{brand} {subcategory}',
                    'description': f'High-quality {subcategory.lower()} from {brand}',
                    'category': category,
                    'subcategory': subcategory,
                    'brand': brand,
                    'price': round(random.uniform(10, 1000), 2),
                    'cost_price': round(random.uniform(5, 800), 2),
                    'stock_quantity': random.randint(0, 500),
                    'supplier_name': f'{brand} Supplier',
                    'weight_kg': round(random.uniform(0.1, 10), 2),
                    'dimensions': f'{random.randint(10, 100)}x{random.randint(10, 100)}x{random.randint(10, 100)} cm'
                }
                products.append(product)
    
    return products[:count]

def save_to_csv(data: List[Dict], filename: str):
    """Save data to CSV file"""
    filepath = Config.SOURCE_DIR / filename
    filepath.parent.mkdir(exist_ok=True)
    
    if not data:
        logger.warning(f"No data to save to {filename}")
        return
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    
    logger.info(f"Saved {len(data)} records to {filepath}")

def generate_sample_orders(count: int = 200) -> Dict:
    """Generate sample order data in database"""
    try:
        # Get existing customers and products
        with DatabaseManager.get_connection() as conn:
            with conn.cursor(dictionary=True) as cursor:
                # Get customers
                cursor.execute("SELECT customer_id FROM customers LIMIT 100")
                customers = [row['customer_id'] for row in cursor.fetchall()]
                
                # Get products with prices
                cursor.execute("SELECT product_id, price FROM products WHERE stock_quantity > 0 LIMIT 100")
                products = cursor.fetchall()
        
        if not customers or not products:
            logger.warning("Need customers and products before generating orders")
            return {"status": "failed", "error": "Insufficient data"}
        
        orders_created = 0
        items_created = 0
        
        with DatabaseManager.get_connection() as conn:
            with conn.cursor() as cursor:
                order_id_start = 1000
                
                for i in range(count):
                    customer_id = random.choice(customers)
                    order_date = datetime.now() - timedelta(days=random.randint(0, 365))
                    
                    # Create order
                    order_query = """
                    INSERT INTO orders 
                    (customer_id, order_date, order_datetime, status, total_amount,
                     tax_amount, shipping_amount, payment_method)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    
                    # Calculate order values
                    num_items = random.randint(1, 5)
                    subtotal = 0
                    order_items = []
                    
                    for _ in range(num_items):
                        product = random.choice(products)
                        quantity = random.randint(1, 3)
                        unit_price = float(product['price'])
                        line_total = quantity * unit_price
                        subtotal += line_total
                        
                        order_items.append({
                            'product_id': product['product_id'],
                            'quantity': quantity,
                            'unit_price': unit_price
                        })
                    
                    tax = subtotal * 0.08  # 8% tax
                    shipping = 0 if subtotal > 100 else 9.99
                    total = subtotal + tax + shipping
                    
                    cursor.execute(order_query, (
                        customer_id,
                        order_date.date(),
                        order_date,
                        random.choice(['delivered', 'shipped', 'processing', 'pending']),
                        total,
                        tax,
                        shipping,
                        random.choice(['Credit Card', 'PayPal', 'Bank Transfer'])
                    ))
                    
                    order_id = cursor.lastrowid
                    orders_created += 1
                    
                    # Create order items
                    for item in order_items:
                        item_query = """
                        INSERT INTO order_items 
                        (order_id, product_id, quantity, unit_price)
                        VALUES (%s, %s, %s, %s)
                        """
                        cursor.execute(item_query, (
                            order_id,
                            item['product_id'],
                            item['quantity'],
                            item['unit_price']
                        ))
                        items_created += 1
                
                conn.commit()
        
        logger.info(f"Generated {orders_created} orders with {items_created} items")
        return {
            "status": "success",
            "orders_created": orders_created,
            "items_created": items_created
        }
        
    except Exception as e:
        logger.error(f"Failed to generate orders: {e}")
        return {"status": "failed", "error": str(e)}

def generate_sample_data(type: str = 'all'):
    """Generate sample data based on type"""
    logger.info(f"Generating sample data: {type}")
    
    try:
        if type in ['all', 'customers']:
            customers = generate_sample_customers(100)
            save_to_csv(customers, "customers.csv")
        
        if type in ['all', 'products']:
            products = generate_sample_products(50)
            save_to_csv(products, "products.csv")
        
        if type == 'orders':
            result = generate_sample_orders(200)
            return result
        
        logger.info("✅ Sample data generated successfully")
        return {"status": "success"}
        
    except Exception as e:
        logger.error(f"Failed to generate sample data: {e}")
        return {"status": "failed", "error": str(e)}

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        data_type = sys.argv[1]
    else:
        data_type = 'all'
    
    generate_sample_data(data_type)