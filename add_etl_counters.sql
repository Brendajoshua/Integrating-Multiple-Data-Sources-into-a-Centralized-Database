USE centralized_db;

SELECT COUNT(*) INTO @c_processed
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = 'centralized_db'
   AND TABLE_NAME = 'etl_logs'
   AND COLUMN_NAME = 'records_processed';

SET @sql = IF(@c_processed = 0,
  'ALTER TABLE etl_logs ADD COLUMN records_processed INT DEFAULT 0 AFTER source_system;',
  'SELECT 0;');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SELECT COUNT(*) INTO @c_inserted
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = 'centralized_db'
   AND TABLE_NAME = 'etl_logs'
   AND COLUMN_NAME = 'records_inserted';

SET @sql = IF(@c_inserted = 0,
  'ALTER TABLE etl_logs ADD COLUMN records_inserted INT DEFAULT 0 AFTER records_processed;',
  'SELECT 0;');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SELECT COUNT(*) INTO @c_updated
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = 'centralized_db'
   AND TABLE_NAME = 'etl_logs'
   AND COLUMN_NAME = 'records_updated';

SET @sql = IF(@c_updated = 0,
  'ALTER TABLE etl_logs ADD COLUMN records_updated INT DEFAULT 0 AFTER records_inserted;',
  'SELECT 0;');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

SELECT COUNT(*) INTO @c_failed
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = 'centralized_db'
   AND TABLE_NAME = 'etl_logs'
   AND COLUMN_NAME = 'records_failed';

SET @sql = IF(@c_failed = 0,
  'ALTER TABLE etl_logs ADD COLUMN records_failed INT DEFAULT 0 AFTER records_updated;',
  'SELECT 0;');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
