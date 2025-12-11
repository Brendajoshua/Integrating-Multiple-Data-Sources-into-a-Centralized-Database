# Technical Documentation

## System Architecture
1. **Data Layer**: CSV files as data sources
2. **Processing Layer**: Pandas DataFrames for in-memory processing
3. **ETL Pipeline**: Extract → Transform → Load pattern
4. **Query Layer**: Business logic queries on integrated data
5. **Reporting Layer**: Multi-format report generation

## Data Flow
Customer CSV → Extract → Clean → Transform → Integrate → Query → Report
Product CSV → Extract → Clean → Transform → Integrate → Query → Report

## Key Modules
- `etl.py`: Complete ETL pipeline with data cleaning
- `queries.py`: All required business queries
- `reports.py`: Report generation in multiple formats
- `validator.py`: Data quality and integrity validation