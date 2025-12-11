USE centralized_db;

SELECT COUNT(*) INTO @c
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = 'centralized_db'
   AND TABLE_NAME = 'etl_logs'
   AND COLUMN_NAME = 'source_system';

SET @sql = IF(@c = 0,
  'ALTER TABLE etl_logs ADD COLUMN source_system VARCHAR(100) AFTER process_name;',
  'SELECT 0;');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
