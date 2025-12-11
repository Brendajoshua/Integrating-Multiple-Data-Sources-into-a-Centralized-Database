USE centralized_db;

-- get column existence into @c, then build @sql and execute it
SELECT COUNT(*) INTO @c
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = 'centralized_db'
   AND TABLE_NAME = 'etl_logs'
   AND COLUMN_NAME = 'process_name';

SET @sql = IF(@c = 0,
  'ALTER TABLE etl_logs ADD COLUMN process_name VARCHAR(100) AFTER run_time;',
  'SELECT 0;');

PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
