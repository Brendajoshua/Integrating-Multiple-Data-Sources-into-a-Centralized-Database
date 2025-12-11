-- Centralized Database Schema
DROP DATABASE IF EXISTS centralized_db;
CREATE DATABASE centralized_db;
USE centralized_db;

-- Customers table (from source system)
CREATE TABLE customers (
    customer_id INT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    address VARCHAR(255),
    city VARCHAR(50),
    state VARCHAR(50),
    country VARCHAR(50) DEFAULT 'USA',
    postal_code VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    INDEX idx_email (email),
    INDEX idx_city_state (city, state),
    INDEX idx_country (country),
    INDEX idx_created_at (created_at)
);

-- Products table (from external source)
CREATE TABLE products (
    product_id VARCHAR(50) PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    subcategory VARCHAR(50),
    brand VARCHAR(50),
    price DECIMAL(10,2) NOT NULL CHECK (price >= 0),
    cost_price DECIMAL(10,2),
    stock_quantity INT DEFAULT 0 CHECK (stock_quantity >= 0),
    min_stock_level INT DEFAULT 10,
    max_stock_level INT DEFAULT 1000,
    supplier_id VARCHAR(50),
    supplier_name VARCHAR(100),
    weight_kg DECIMAL(8,3),
    dimensions VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    source_system VARCHAR(20) DEFAULT 'external',
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_category (category),
    INDEX idx_brand (brand),
    INDEX idx_price (price),
    INDEX idx_supplier (supplier_id),
    INDEX idx_stock (stock_quantity),
    FULLTEXT idx_product_search (product_name, description, category)
);

-- Orders table (centralized data)
CREATE TABLE orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    order_datetime DATETIME NOT NULL,
    status ENUM('pending', 'processing', 'shipped', 'delivered', 'cancelled', 'returned') DEFAULT 'pending',
    total_amount DECIMAL(12,2) NOT NULL CHECK (total_amount >= 0),
    tax_amount DECIMAL(10,2) DEFAULT 0,
    shipping_amount DECIMAL(10,2) DEFAULT 0,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    payment_method VARCHAR(50),
    shipping_address VARCHAR(255),
    shipping_city VARCHAR(50),
    shipping_country VARCHAR(50),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE RESTRICT,
    INDEX idx_customer_date (customer_id, order_date),
    INDEX idx_status_date (status, order_date),
    INDEX idx_order_date (order_date),
    INDEX idx_total_amount (total_amount)
);

-- Order items table
CREATE TABLE order_items (
    order_item_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    product_id VARCHAR(50) NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
    discount_percent DECIMAL(5,2) DEFAULT 0,
    line_total DECIMAL(12,2) GENERATED ALWAYS AS (quantity * unit_price * (1 - discount_percent/100)) STORED,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE RESTRICT,
    INDEX idx_order_product (order_id, product_id),
    INDEX idx_product (product_id)
);

-- Staging tables for ETL
CREATE TABLE staging_customers (
    staging_id INT PRIMARY KEY AUTO_INCREMENT,
    source_customer_id INT,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    email VARCHAR(100),
    phone VARCHAR(20),
    address VARCHAR(255),
    city VARCHAR(50),
    state VARCHAR(50),
    country VARCHAR(50),
    postal_code VARCHAR(20),
    source_system VARCHAR(50),
    batch_id VARCHAR(50),
    is_valid BOOLEAN DEFAULT TRUE,
    validation_errors TEXT,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_source_customer (source_customer_id),
    INDEX idx_batch (batch_id),
    INDEX idx_is_valid (is_valid)
);

CREATE TABLE staging_products (
    staging_id INT PRIMARY KEY AUTO_INCREMENT,
    source_product_id VARCHAR(50),
    product_name VARCHAR(200),
    description TEXT,
    category VARCHAR(50),
    price DECIMAL(10,2),
    stock_quantity INT,
    brand VARCHAR(50),
    supplier_name VARCHAR(100),
    source_system VARCHAR(50),
    batch_id VARCHAR(50),
    is_valid BOOLEAN DEFAULT TRUE,
    validation_errors TEXT,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_source_product (source_product_id),
    INDEX idx_batch (batch_id),
    INDEX idx_is_valid (is_valid)
);

-- Audit and logging tables
CREATE TABLE etl_logs (
    log_id INT PRIMARY KEY AUTO_INCREMENT,
    process_name VARCHAR(100) NOT NULL,
    source_system VARCHAR(50),
    records_processed INT DEFAULT 0,
    records_inserted INT DEFAULT 0,
    records_updated INT DEFAULT 0,
    records_failed INT DEFAULT 0,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP NULL,
    duration_seconds DECIMAL(10,2) GENERATED ALWAYS AS (
        TIMESTAMPDIFF(SECOND, start_time, COALESCE(end_time, CURRENT_TIMESTAMP))
    ) STORED,
    status ENUM('started', 'completed', 'failed') DEFAULT 'started',
    error_message TEXT,
    INDEX idx_process (process_name),
    INDEX idx_status (status),
    INDEX idx_start_time (start_time)
);

CREATE TABLE data_quality_metrics (
    metric_id INT PRIMARY KEY AUTO_INCREMENT,
    table_name VARCHAR(50) NOT NULL,
    metric_date DATE NOT NULL,
    total_records INT DEFAULT 0,
    valid_records INT DEFAULT 0,
    null_values INT DEFAULT 0,
    duplicate_records INT DEFAULT 0,
    data_freshness_hours DECIMAL(10,2),
    completeness_score DECIMAL(5,2) GENERATED ALWAYS AS (
        CASE 
            WHEN total_records = 0 THEN 0
            ELSE ROUND((valid_records * 100.0 / total_records), 2)
        END
    ) STORED,
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_table_date (table_name, metric_date),
    INDEX idx_calculated_at (calculated_at)
);

-- Views for reporting
CREATE VIEW customer_orders_summary AS
SELECT 
    c.customer_id,
    CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
    c.email,
    c.city,
    c.country,
    COUNT(o.order_id) AS total_orders,
    SUM(o.total_amount) AS total_spent,
    MAX(o.order_date) AS last_order_date,
    MIN(o.order_date) AS first_order_date,
    AVG(o.total_amount) AS avg_order_value,
    DATEDIFF(CURDATE(), MAX(o.order_date)) AS days_since_last_order
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id
WHERE c.is_active = TRUE
GROUP BY c.customer_id, c.first_name, c.last_name, c.email, c.city, c.country;

CREATE VIEW product_sales_summary AS
SELECT 
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.price,
    p.stock_quantity,
    COUNT(DISTINCT oi.order_id) AS times_ordered,
    SUM(oi.quantity) AS total_quantity_sold,
    SUM(oi.line_total) AS total_revenue,
    COUNT(DISTINCT o.customer_id) AS unique_customers,
    AVG(oi.quantity) AS avg_order_quantity
FROM products p
LEFT JOIN order_items oi ON p.product_id = oi.product_id
LEFT JOIN orders o ON oi.order_id = o.order_id
WHERE p.is_active = TRUE
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.price, p.stock_quantity;

-- Stored procedures
DELIMITER $$

CREATE PROCEDURE sp_refresh_data_quality_metrics()
BEGIN
    DECLARE metric_date_val DATE DEFAULT CURDATE();
    
    -- Customers metrics
    INSERT INTO data_quality_metrics (table_name, metric_date, total_records, valid_records, null_values, duplicate_records)
    SELECT 
        'customers',
        metric_date_val,
        COUNT(*) AS total_records,
        SUM(CASE WHEN email IS NOT NULL AND email != '' THEN 1 ELSE 0 END) AS valid_records,
        SUM(CASE WHEN email IS NULL OR email = '' THEN 1 ELSE 0 END) AS null_values,
        0 AS duplicate_records
    FROM customers;
    
    -- Products metrics
    INSERT INTO data_quality_metrics (table_name, metric_date, total_records, valid_records, null_values, duplicate_records)
    SELECT 
        'products',
        metric_date_val,
        COUNT(*) AS total_records,
        SUM(CASE WHEN product_name IS NOT NULL AND price > 0 THEN 1 ELSE 0 END) AS valid_records,
        SUM(CASE WHEN product_name IS NULL OR price IS NULL THEN 1 ELSE 0 END) AS null_values,
        0 AS duplicate_records
    FROM products;
    
    -- Orders metrics
    INSERT INTO data_quality_metrics (table_name, metric_date, total_records, valid_records, null_values, duplicate_records)
    SELECT 
        'orders',
        metric_date_val,
        COUNT(*) AS total_records,
        SUM(CASE WHEN customer_id IS NOT NULL AND total_amount >= 0 THEN 1 ELSE 0 END) AS valid_records,
        SUM(CASE WHEN customer_id IS NULL OR total_amount IS NULL THEN 1 ELSE 0 END) AS null_values,
        0 AS duplicate_records
    FROM orders;
END$$

DELIMITER ;