-- Rollback initial schema migration

-- Drop Row Level Security
ALTER TABLE audit_log DISABLE ROW LEVEL SECURITY;
ALTER TABLE citations DISABLE ROW LEVEL SECURITY;
ALTER TABLE answers DISABLE ROW LEVEL SECURITY;
ALTER TABLE qa_sessions DISABLE ROW LEVEL SECURITY;
ALTER TABLE updates DISABLE ROW LEVEL SECURITY;
ALTER TABLE impacts DISABLE ROW LEVEL SECURITY;
ALTER TABLE comparisons DISABLE ROW LEVEL SECURITY;
ALTER TABLE clauses DISABLE ROW LEVEL SECURITY;
ALTER TABLE regulations DISABLE ROW LEVEL SECURITY;
ALTER TABLE workspace_memberships DISABLE ROW LEVEL SECURITY;
ALTER TABLE workspaces DISABLE ROW LEVEL SECURITY;
ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE organizations DISABLE ROW LEVEL SECURITY;

-- Drop indexes
DROP INDEX IF EXISTS idx_audit_log_created_at;
DROP INDEX IF EXISTS idx_audit_log_workspace_id;
DROP INDEX IF EXISTS idx_qa_sessions_workspace_id;
DROP INDEX IF EXISTS idx_updates_regulation_id;
DROP INDEX IF EXISTS idx_impacts_clause_id;
DROP INDEX IF EXISTS idx_comparisons_workspace_id;
DROP INDEX IF EXISTS idx_regulations_status;
DROP INDEX IF EXISTS idx_regulations_jurisdiction;
DROP INDEX IF EXISTS idx_regulations_workspace_id;
DROP INDEX IF EXISTS idx_clauses_embedding;
DROP INDEX IF EXISTS idx_clauses_ontology_tags;
DROP INDEX IF EXISTS idx_clauses_topics;
DROP INDEX IF EXISTS idx_clauses_regulation_id;

-- Drop tables
DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS citations;
DROP TABLE IF EXISTS answers;
DROP TABLE IF EXISTS qa_sessions;
DROP TABLE IF EXISTS updates;
DROP TABLE IF EXISTS impacts;
DROP TABLE IF EXISTS comparisons;
DROP TABLE IF EXISTS clauses;
DROP TABLE IF EXISTS regulations;
DROP TABLE IF EXISTS workspace_memberships;
DROP TABLE IF EXISTS workspaces;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS organizations;

-- Drop custom types
DROP TYPE IF EXISTS clause_topic;
DROP TYPE IF EXISTS regulation_status;

-- Drop extensions (optional - these might be used by other databases)
-- DROP EXTENSION IF EXISTS "vector";
-- DROP EXTENSION IF EXISTS "pg_trgm";
-- DROP EXTENSION IF EXISTS "uuid-ossp";
