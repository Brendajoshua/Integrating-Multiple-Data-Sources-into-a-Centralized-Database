USE centralized_db;

-- Add process_name (keep existing `process` for compatibility)
ALTER TABLE etl_logs
  ADD COLUMN IF NOT EXISTS process_name VARCHAR(100) AFTER run_time;

-- Optionally keep a legacy 'process' column too (we created earlier as `process`),
-- if you want both populated you can later update one from the other.
