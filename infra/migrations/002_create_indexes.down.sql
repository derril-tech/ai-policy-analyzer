-- Rollback index creation migration

-- Drop functions
DROP FUNCTION IF EXISTS vector_similarity(vector, float);
DROP FUNCTION IF EXISTS text_search(text, int);
DROP FUNCTION IF EXISTS hybrid_search(text, vector, float, float, int);
DROP FUNCTION IF EXISTS rebuild_vector_index();
DROP FUNCTION IF EXISTS update_search_stats();
DROP FUNCTION IF EXISTS refresh_search_analytics();

-- Drop materialized view
DROP MATERIALIZED VIEW IF EXISTS search_analytics;

-- Drop indexes
DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_content_fts;
DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_content_trgm;
DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_topics_gin;
DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_ontology_tags_gin;
DROP INDEX CONCURRENTLY IF EXISTS idx_regulations_jurisdiction_status;
DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_embedding_active;
DROP INDEX CONCURRENTLY IF EXISTS idx_search_analytics_jurisdiction;
