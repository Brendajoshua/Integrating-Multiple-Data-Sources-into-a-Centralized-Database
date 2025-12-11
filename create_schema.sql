CREATE DATABASE IF NOT EXISTS centralized_db;
USE centralized_db;

CREATE TABLE IF NOT EXISTS etl_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  run_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  process VARCHAR(100),
  status VARCHAR(20),
  details TEXT
);

DROP PROCEDURE IF EXISTS sp_refresh_data_quality_metrics;
DELIMITER $$
CREATE PROCEDURE sp_refresh_data_quality_metrics()
BEGIN
  -- placeholder: refresh metrics logic should be implemented here
  SELECT 'ok' AS status;
END$$
DELIMITER ;
