# Centralized Database System - Assignment Submission

## Student Information
- **Name**: [Your Name]
- **Course**: Systems and Data Integration
- **Date**: [Submission Date]

## Project Overview
This project implements a complete centralized database system that integrates customer and product data from multiple sources, providing a unified platform for data analysis and business intelligence.

## How to Run
1. Install dependencies: `pip install -r code/requirements.txt`
2. Run the system: `python code/main.py`
3. Follow the interactive menu

## Key Features Implemented

### 1. Database Design & Schema
- Customer data structure with all required fields
- Product data structure with pricing and inventory
- Order data linking customers and products
- Staging tables for ETL processing

### 2. Data Integration
- ETL pipeline for customer data (from CSV source)
- ETL pipeline for product data (from CSV source)  
- Data validation and cleaning
- Integration into unified datasets

### 3. Required Queries (All Implemented)
1. ✅ Customer details with products ordered
2. ✅ Total value of orders per customer
3. ✅ Filter products by price range
4. ✅ Identify customers with orders exceeding threshold

### 4. Additional Features
- Data quality validation and reporting
- Multiple format report generation (CSV, Excel, JSON)
- Sample data generator for testing
- Export functionality for sharing results

## Assignment Requirements Met

| Requirement | Status | File/Module |
|------------|--------|-------------|
| Database Schema Design | ✅ Complete | `etl.py` (Data structures) |
| Customer Data Integration | ✅ Complete | `etl.py` (Customer pipeline) |
| Product Data Integration | ✅ Complete | `etl.py` (Product pipeline) |
| Query 1: Customer-Product Details | ✅ Complete | `queries.py` (query_1) |
| Query 2: Order Value per Customer | ✅ Complete | `queries.py` (query_2) |
| Query 3: Products by Price Range | ✅ Complete | `queries.py` (query_3) |
| Query 4: High-Value Customers | ✅ Complete | `queries.py` (query_4) |
| Data Validation | ✅ Complete | `validator.py` |
| Report Generation | ✅ Complete | `reports.py` |

## Sample Execution

### Step 1: Generate Data
```bash
python code/data_generator.py

Generates: 100 customers, 50 products, 200 orders