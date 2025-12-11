"""
Data validation module.
Validates customer and product data before integration.
"""

import pandas as pd
import numpy as np
import re
from typing import Dict, Tuple, List
import logging
from email_validator import validate_email, EmailNotValidError

logger = logging.getLogger(__name__)

class DataValidator:
    """Base class for data validation"""
    
    def __init__(self):
        self.validation_errors = []
    
    def validate_email(self, email: str) -> Tuple[bool, str]:
        """Validate email address"""
        if pd.isna(email) or not isinstance(email, str):
            return False, "Invalid email type"
        
        email = email.strip().lower()
        if not email:
            return False, "Email is empty"
        
        try:
            validate_email(email, check_deliverability=False)
            return True, ""
        except EmailNotValidError as e:
            return False, str(e)
    
    def validate_phone(self, phone: str) -> Tuple[bool, str]:
        """Validate phone number"""
        if pd.isna(phone) or not isinstance(phone, str):
            return False, "Invalid phone type"
        
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        if len(digits) < 10:
            return False, f"Phone too short: {len(digits)} digits"
        
        return True, ""
    
    def validate_numeric(self, value, min_val=None, max_val=None) -> Tuple[bool, str]:
        """Validate numeric value"""
        if pd.isna(value):
            return False, "Value is NaN"
        
        try:
            num = float(value)
            if min_val is not None and num < min_val:
                return False, f"Value below minimum {min_val}"
            if max_val is not None and num > max_val:
                return False, f"Value above maximum {max_val}"
            return True, ""
        except (ValueError, TypeError):
            return False, "Not a valid number"
    
    def validate_string(self, value: str, min_len=1, max_len=255) -> Tuple[bool, str]:
        """Validate string value"""
        if pd.isna(value) or not isinstance(value, str):
            return False, "Invalid string type"
        
        value = value.strip()
        if len(value) < min_len:
            return False, f"String too short (min {min_len})"
        if len(value) > max_len:
            return False, f"String too long (max {max_len})"
        
        return True, ""

class CustomerValidator(DataValidator):
    """Validate customer data"""
    
    REQUIRED_FIELDS = ['customer_id', 'first_name', 'last_name', 'email']
    
    def validate(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate customer DataFrame"""
        logger.info(f"Validating {len(df)} customer records")
        
        validation_report = {
            'total_records': len(df),
            'valid_records': 0,
            'invalid_records': 0,
            'missing_required': 0,
            'validation_errors': []
        }
        
        # Check required fields
        missing_fields = [field for field in self.REQUIRED_FIELDS if field not in df.columns]
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")
        
        # Create validation columns
        df_clean = df.copy()
        df_clean['is_valid'] = True
        df_clean['validation_errors'] = ''
        
        # Validate each record
        for idx, row in df_clean.iterrows():
            errors = []
            
            # Validate customer_id
            is_valid, msg = self.validate_numeric(row.get('customer_id'), min_val=1)
            if not is_valid:
                errors.append(f"customer_id: {msg}")
            
            # Validate names
            for field in ['first_name', 'last_name']:
                if field in row:
                    is_valid, msg = self.validate_string(row[field], min_len=1, max_len=50)
                    if not is_valid:
                        errors.append(f"{field}: {msg}")
            
            # Validate email
            if 'email' in row:
                is_valid, msg = self.validate_email(row['email'])
                if not is_valid:
                    errors.append(f"email: {msg}")
            
            # Validate phone (optional)
            if 'phone' in row and pd.notna(row['phone']):
                is_valid, msg = self.validate_phone(str(row['phone']))
                if not is_valid:
                    errors.append(f"phone: {msg}")
            
            # Update validation status
            if errors:
                df_clean.at[idx, 'is_valid'] = False
                df_clean.at[idx, 'validation_errors'] = '; '.join(errors)
                validation_report['validation_errors'].extend(errors)
        
        # Filter valid records
        valid_df = df_clean[df_clean['is_valid'] == True].copy()
        invalid_df = df_clean[df_clean['is_valid'] == False].copy()
        
        validation_report['valid_records'] = len(valid_df)
        validation_report['invalid_records'] = len(invalid_df)
        
        logger.info(f"Validation complete: {len(valid_df)} valid, {len(invalid_df)} invalid")
        
        return valid_df, validation_report

class ProductValidator(DataValidator):
    """Validate product data"""
    
    REQUIRED_FIELDS = ['product_id', 'product_name', 'price']
    
    def validate(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Validate product DataFrame"""
        logger.info(f"Validating {len(df)} product records")
        
        validation_report = {
            'total_records': len(df),
            'valid_records': 0,
            'invalid_records': 0,
            'validation_errors': []
        }
        
        # Check required fields
        missing_fields = [field for field in self.REQUIRED_FIELDS if field not in df.columns]
        if missing_fields:
            # Try alternative field names
            field_mapping = {
                'product_name': ['name', 'title'],
                'price': ['unit_price', 'cost']
            }
            
            for missing in missing_fields:
                if missing in field_mapping:
                    for alt in field_mapping[missing]:
                        if alt in df.columns:
                            df = df.rename(columns={alt: missing})
                            logger.info(f"Renamed column '{alt}' to '{missing}'")
                            missing_fields.remove(missing)
                            break
        
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")
        
        # Create validation columns
        df_clean = df.copy()
        df_clean['is_valid'] = True
        df_clean['validation_errors'] = ''
        
        # Validate each record
        for idx, row in df_clean.iterrows():
            errors = []
            
            # Validate product_id
            product_id = row.get('product_id')
            if pd.isna(product_id):
                errors.append("product_id: Missing")
            else:
                is_valid, msg = self.validate_string(str(product_id), min_len=1, max_len=50)
                if not is_valid:
                    errors.append(f"product_id: {msg}")
            
            # Validate product_name
            product_name = row.get('product_name')
            if pd.isna(product_name):
                errors.append("product_name: Missing")
            else:
                is_valid, msg = self.validate_string(str(product_name), min_len=1, max_len=200)
                if not is_valid:
                    errors.append(f"product_name: {msg}")
            
            # Validate price
            price = row.get('price')
            if pd.isna(price):
                errors.append("price: Missing")
            else:
                is_valid, msg = self.validate_numeric(price, min_val=0)
                if not is_valid:
                    errors.append(f"price: {msg}")
            
            # Validate stock (optional)
            stock_fields = ['stock_quantity', 'stock', 'quantity']
            stock_value = None
            for field in stock_fields:
                if field in row and pd.notna(row[field]):
                    stock_value = row[field]
                    break
            
            if stock_value is not None:
                is_valid, msg = self.validate_numeric(stock_value, min_val=0)
                if not is_valid:
                    errors.append(f"stock: {msg}")
            
            # Update validation status
            if errors:
                df_clean.at[idx, 'is_valid'] = False
                df_clean.at[idx, 'validation_errors'] = '; '.join(errors)
                validation_report['validation_errors'].extend(errors)
        
        # Filter valid records
        valid_df = df_clean[df_clean['is_valid'] == True].copy()
        invalid_df = df_clean[df_clean['is_valid'] == False].copy()
        
        validation_report['valid_records'] = len(valid_df)
        validation_report['invalid_records'] = len(invalid_df)
        
        logger.info(f"Validation complete: {len(valid_df)} valid, {len(invalid_df)} invalid")
        
        return valid_df, validation_report