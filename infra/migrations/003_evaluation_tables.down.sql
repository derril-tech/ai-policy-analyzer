-- Rollback evaluation tables migration

-- Drop function
DROP FUNCTION IF EXISTS get_evaluation_stats(int);

-- Drop tables
DROP TABLE IF EXISTS evaluation_ground_truth;
DROP TABLE IF EXISTS evaluation_metrics;
DROP TABLE IF EXISTS evaluation_results;
