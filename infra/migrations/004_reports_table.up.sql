-- Reports table for tracking generated reports and exports

-- Reports table
CREATE TABLE reports (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  workspace_id UUID NOT NULL,
  type VARCHAR(50) NOT NULL, -- compliance, comparison, bundle, custom
  format VARCHAR(10) NOT NULL, -- pdf, docx, csv, json
  filename VARCHAR(255) NOT NULL,
  download_url TEXT,
  size_bytes INTEGER,
  status VARCHAR(20) DEFAULT 'completed', -- completed, failed, processing
  metadata JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  expires_at TIMESTAMP WITH TIME ZONE
);

-- Indexes for reports
CREATE INDEX idx_reports_workspace_id ON reports(workspace_id);
CREATE INDEX idx_reports_type ON reports(type);
CREATE INDEX idx_reports_status ON reports(status);
CREATE INDEX idx_reports_created_at ON reports(created_at);

-- Add foreign key constraint (would need users/workspaces tables)
-- ALTER TABLE reports ADD CONSTRAINT fk_reports_workspace
-- FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE CASCADE;

-- Function to clean up expired reports
CREATE OR REPLACE FUNCTION cleanup_expired_reports()
RETURNS INTEGER
LANGUAGE sql
AS $$
  WITH deleted AS (
    DELETE FROM reports
    WHERE expires_at IS NOT NULL AND expires_at < NOW()
    RETURNING id
  )
  SELECT COUNT(*) FROM deleted;
$$;

-- Function to get report statistics
CREATE OR REPLACE FUNCTION get_report_stats(workspace_id UUID DEFAULT NULL)
RETURNS TABLE(
    total_reports bigint,
    reports_by_type jsonb,
    reports_by_format jsonb,
    avg_size_bytes float,
    recent_reports bigint
)
LANGUAGE sql
STABLE
AS $$
  SELECT
    COUNT(*) as total_reports,
    jsonb_object_agg(type, type_count) as reports_by_type,
    jsonb_object_agg(format, format_count) as reports_by_format,
    AVG(size_bytes) as avg_size_bytes,
    COUNT(CASE WHEN created_at >= NOW() - INTERVAL '7 days' THEN 1 END) as recent_reports
  FROM (
    SELECT
      type,
      format,
      size_bytes,
      created_at,
      COUNT(*) as type_count,
      COUNT(*) FILTER (WHERE format = format) as format_count
    FROM reports
    WHERE ($1 IS NULL OR workspace_id = $1)
    GROUP BY type, format, size_bytes, created_at
  ) sub;
$$;
