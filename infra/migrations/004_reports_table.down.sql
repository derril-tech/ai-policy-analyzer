-- Rollback reports table migration

-- Drop functions
DROP FUNCTION IF EXISTS cleanup_expired_reports();
DROP FUNCTION IF EXISTS get_report_stats(uuid);

-- Drop table
DROP TABLE IF EXISTS reports;
