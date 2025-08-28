-- Evaluation tables for retrieval performance metrics

-- Evaluation results table
CREATE TABLE evaluation_results (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  query TEXT NOT NULL,
  retrieved_clauses TEXT[],
  relevant_clauses TEXT[],
  true_positives INTEGER NOT NULL,
  false_positives INTEGER NOT NULL,
  false_negatives INTEGER NOT NULL,
  precision DECIMAL(3,2) NOT NULL,
  recall DECIMAL(3,2) NOT NULL,
  f1_score DECIMAL(3,2) NOT NULL,
  mean_reciprocal_rank DECIMAL(3,2) NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Evaluation metrics table (aggregate)
CREATE TABLE evaluation_metrics (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  query_count INTEGER NOT NULL,
  avg_precision DECIMAL(3,2) NOT NULL,
  avg_recall DECIMAL(3,2) NOT NULL,
  avg_f1 DECIMAL(3,2) NOT NULL,
  avg_mrr DECIMAL(3,2) NOT NULL,
  precision_at_k JSONB,
  recall_at_k JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for evaluation tables
CREATE INDEX idx_evaluation_results_created_at ON evaluation_results(created_at);
CREATE INDEX idx_evaluation_metrics_created_at ON evaluation_metrics(created_at);

-- Ground truth table for expert relevance judgments
CREATE TABLE evaluation_ground_truth (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  query TEXT NOT NULL,
  clause_id UUID REFERENCES clauses(id) ON DELETE CASCADE,
  relevance_score INTEGER NOT NULL CHECK (relevance_score BETWEEN 0 AND 3),
  expert_id VARCHAR(100),
  notes TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  UNIQUE(query, clause_id)
);

-- Indexes for ground truth
CREATE INDEX idx_evaluation_ground_truth_query ON evaluation_ground_truth(query);
CREATE INDEX idx_evaluation_ground_truth_clause_id ON evaluation_ground_truth(clause_id);

-- Function to calculate evaluation statistics
CREATE OR REPLACE FUNCTION get_evaluation_stats(days_back int DEFAULT 30)
RETURNS TABLE(
    total_evaluations bigint,
    avg_precision decimal,
    avg_recall decimal,
    avg_f1 decimal,
    avg_mrr decimal,
    improvement_trend text
)
LANGUAGE sql
STABLE
AS $$
    WITH recent_metrics AS (
        SELECT
            avg_precision,
            avg_recall,
            avg_f1,
            avg_mrr,
            created_at
        FROM evaluation_metrics
        WHERE created_at >= NOW() - INTERVAL '1 day' * days_back
        ORDER BY created_at DESC
        LIMIT 10
    ),
    trend_calc AS (
        SELECT
            COUNT(*) as total_evaluations,
            AVG(avg_precision) as avg_precision,
            AVG(avg_recall) as avg_recall,
            AVG(avg_f1) as avg_f1,
            AVG(avg_mrr) as avg_mrr,
            CASE
                WHEN COUNT(*) >= 2 THEN
                    CASE WHEN AVG(avg_precision) > LAG(AVG(avg_precision)) OVER (ORDER BY MIN(created_at)) THEN 'improving'
                         WHEN AVG(avg_precision) < LAG(AVG(avg_precision)) OVER (ORDER BY MIN(created_at)) THEN 'declining'
                         ELSE 'stable' END
                ELSE 'insufficient_data'
            END as improvement_trend
        FROM recent_metrics
        GROUP BY DATE(created_at)
    )
    SELECT
        total_evaluations,
        avg_precision,
        avg_recall,
        avg_f1,
        avg_mrr,
        improvement_trend
    FROM trend_calc
    LIMIT 1;
$$;
