-- Create indexes for vector search and full-text search

-- Enable pg_trgm extension for text search
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Create vector similarity search function
CREATE OR REPLACE FUNCTION vector_similarity(query_embedding vector, match_threshold float DEFAULT 0.1)
RETURNS TABLE(
    id uuid,
    regulation_id uuid,
    content text,
    similarity float
)
LANGUAGE sql
STABLE
AS $$
    SELECT
        c.id,
        c.regulation_id,
        c.content,
        1 - (c.embedding <=> query_embedding) as similarity
    FROM clauses c
    WHERE 1 - (c.embedding <=> query_embedding) > match_threshold
    ORDER BY c.embedding <=> query_embedding;
$$;

-- Create BM25 full-text search function using pg_trgm
CREATE OR REPLACE FUNCTION text_search(query_text text, match_limit int DEFAULT 100)
RETURNS TABLE(
    id uuid,
    regulation_id uuid,
    content text,
    title text,
    jurisdiction text,
    similarity float
)
LANGUAGE sql
STABLE
AS $$
    SELECT
        c.id,
        c.regulation_id,
        c.content,
        r.title,
        r.jurisdiction,
        ts_rank_cd(to_tsvector('english', c.content), plainto_tsquery('english', query_text)) as similarity
    FROM clauses c
    JOIN regulations r ON c.regulation_id = r.id
    WHERE to_tsvector('english', c.content) @@ plainto_tsquery('english', query_text)
    ORDER BY ts_rank_cd(to_tsvector('english', c.content), plainto_tsquery('english', query_text)) DESC
    LIMIT match_limit;
$$;

-- Create hybrid search function (vector + keyword)
CREATE OR REPLACE FUNCTION hybrid_search(
    query_text text,
    query_embedding vector,
    vector_weight float DEFAULT 0.7,
    keyword_weight float DEFAULT 0.3,
    match_limit int DEFAULT 50
)
RETURNS TABLE(
    id uuid,
    regulation_id uuid,
    content text,
    title text,
    jurisdiction text,
    vector_similarity float,
    keyword_similarity float,
    combined_score float
)
LANGUAGE sql
STABLE
AS $$
    WITH vector_results AS (
        SELECT
            c.id,
            c.regulation_id,
            c.content,
            r.title,
            r.jurisdiction,
            1 - (c.embedding <=> query_embedding) as vector_sim
        FROM clauses c
        JOIN regulations r ON c.regulation_id = r.id
        WHERE 1 - (c.embedding <=> query_embedding) > 0.1
    ),
    keyword_results AS (
        SELECT
            c.id,
            ts_rank_cd(to_tsvector('english', c.content), plainto_tsquery('english', query_text)) as keyword_sim
        FROM clauses c
        WHERE to_tsvector('english', c.content) @@ plainto_tsquery('english', query_text)
    )
    SELECT
        v.id,
        v.regulation_id,
        v.content,
        v.title,
        v.jurisdiction,
        v.vector_sim as vector_similarity,
        COALESCE(k.keyword_sim, 0) as keyword_similarity,
        (vector_weight * v.vector_sim + keyword_weight * COALESCE(k.keyword_sim, 0)) as combined_score
    FROM vector_results v
    LEFT JOIN keyword_results k ON v.id = k.id
    WHERE v.vector_sim > 0.1 OR COALESCE(k.keyword_sim, 0) > 0.1
    ORDER BY combined_score DESC
    LIMIT match_limit;
$$;

-- Create GIN index for full-text search on clauses
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clauses_content_fts
ON clauses USING GIN (to_tsvector('english', content));

-- Create trigram indexes for similarity search
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clauses_content_trgm
ON clauses USING GIN (content gin_trgm_ops);

-- Create indexes for efficient filtering
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clauses_topics_gin
ON clauses USING GIN (topics) WHERE topics IS NOT NULL;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clauses_ontology_tags_gin
ON clauses USING GIN (ontology_tags) WHERE ontology_tags IS NOT NULL;

-- Create index for regulation filtering
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_regulations_jurisdiction_status
ON regulations (jurisdiction, status);

-- Create partial index for active embeddings only
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_clauses_embedding_active
ON clauses USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100)
WHERE embedding IS NOT NULL;

-- Create function to rebuild vector index (useful for maintenance)
CREATE OR REPLACE FUNCTION rebuild_vector_index()
RETURNS void
LANGUAGE sql
AS $$
    DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_embedding_active;
    CREATE INDEX CONCURRENTLY idx_clauses_embedding_active
    ON clauses USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100)
    WHERE embedding IS NOT NULL;
$$;

-- Create function to update search statistics
CREATE OR REPLACE FUNCTION update_search_stats()
RETURNS TABLE(
    total_clauses bigint,
    embedded_clauses bigint,
    regulations_count bigint,
    avg_clause_length float
)
LANGUAGE sql
STABLE
AS $$
    SELECT
        (SELECT COUNT(*) FROM clauses) as total_clauses,
        (SELECT COUNT(*) FROM clauses WHERE embedding IS NOT NULL) as embedded_clauses,
        (SELECT COUNT(*) FROM regulations) as regulations_count,
        (SELECT AVG(LENGTH(content)) FROM clauses) as avg_clause_length;
$$;

-- Create materialized view for search analytics
CREATE MATERIALIZED VIEW IF NOT EXISTS search_analytics AS
SELECT
    r.jurisdiction,
    COUNT(c.id) as clause_count,
    COUNT(c.embedding) as embedded_clause_count,
    AVG(LENGTH(c.content)) as avg_clause_length,
    COUNT(DISTINCT r.id) as regulation_count
FROM regulations r
LEFT JOIN clauses c ON r.id = c.regulation_id
GROUP BY r.jurisdiction;

-- Create index on the materialized view
CREATE INDEX IF NOT EXISTS idx_search_analytics_jurisdiction
ON search_analytics (jurisdiction);

-- Create function to refresh search analytics
CREATE OR REPLACE FUNCTION refresh_search_analytics()
RETURNS void
LANGUAGE sql
AS $$
    REFRESH MATERIALIZED VIEW CONCURRENTLY search_analytics;
$$;
