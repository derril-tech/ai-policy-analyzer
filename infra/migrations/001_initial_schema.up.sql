-- Initial schema migration
-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Create custom types
CREATE TYPE regulation_status AS ENUM ('draft', 'published', 'archived');
CREATE TYPE clause_topic AS ENUM (
  'data_protection',
  'transparency',
  'accountability',
  'fairness',
  'security',
  'oversight',
  'certification',
  'risk_assessment',
  'documentation',
  'compliance_monitoring',
  'international_cooperation',
  'enforcement'
);

-- Organizations table
CREATE TABLE organizations (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  name VARCHAR(255) NOT NULL,
  domain VARCHAR(255),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Users table
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  email VARCHAR(255) UNIQUE NOT NULL,
  name VARCHAR(255),
  organization_id UUID REFERENCES organizations(id),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Workspaces table
CREATE TABLE workspaces (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  name VARCHAR(255) NOT NULL,
  organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Workspace memberships
CREATE TABLE workspace_memberships (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  role VARCHAR(50) DEFAULT 'member',
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  UNIQUE(workspace_id, user_id)
);

-- Regulations table
CREATE TABLE regulations (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
  title VARCHAR(500) NOT NULL,
  jurisdiction VARCHAR(100) NOT NULL,
  body TEXT,
  status regulation_status DEFAULT 'draft',
  effective_date DATE,
  version INTEGER DEFAULT 1,
  source_url TEXT,
  s3_text_key VARCHAR(500),
  s3_pdf_key VARCHAR(500),
  metadata JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Clauses table
CREATE TABLE clauses (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  regulation_id UUID REFERENCES regulations(id) ON DELETE CASCADE,
  section_number VARCHAR(100),
  title VARCHAR(500),
  content TEXT NOT NULL,
  embedding vector(1536), -- OpenAI text-embedding-ada-002 dimensions
  topics clause_topic[],
  ontology_tags TEXT[],
  metadata JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for clauses
CREATE INDEX idx_clauses_regulation_id ON clauses(regulation_id);
CREATE INDEX idx_clauses_topics ON clauses USING GIN(topics);
CREATE INDEX idx_clauses_ontology_tags ON clauses USING GIN(ontology_tags);
CREATE INDEX idx_clauses_embedding ON clauses USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Comparisons table
CREATE TABLE comparisons (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
  source_clause_id UUID REFERENCES clauses(id) ON DELETE CASCADE,
  target_clause_id UUID REFERENCES clauses(id) ON DELETE CASCADE,
  similarity_score DECIMAL(3,2),
  differences JSONB,
  alignment_notes TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Impacts table
CREATE TABLE impacts (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  clause_id UUID REFERENCES clauses(id) ON DELETE CASCADE,
  stakeholder VARCHAR(100) NOT NULL,
  impact_type VARCHAR(50) NOT NULL,
  risk_score DECIMAL(3,2),
  summary TEXT,
  obligations TEXT[],
  requirements TEXT[],
  deadlines JSONB,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Updates table
CREATE TABLE updates (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  regulation_id UUID REFERENCES regulations(id) ON DELETE CASCADE,
  version_from INTEGER NOT NULL,
  version_to INTEGER NOT NULL,
  changes JSONB,
  diff_summary TEXT,
  detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
  applied_at TIMESTAMP WITH TIME ZONE
);

-- QA Sessions table
CREATE TABLE qa_sessions (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  question TEXT NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Answers table
CREATE TABLE answers (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  qa_session_id UUID REFERENCES qa_sessions(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  confidence_score DECIMAL(3,2),
  model_version VARCHAR(100),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Citations table
CREATE TABLE citations (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  answer_id UUID REFERENCES answers(id) ON DELETE CASCADE,
  clause_id UUID REFERENCES clauses(id) ON DELETE CASCADE,
  snippet TEXT,
  relevance_score DECIMAL(3,2),
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Audit log table
CREATE TABLE audit_log (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
  user_id UUID REFERENCES users(id) ON DELETE CASCADE,
  action VARCHAR(100) NOT NULL,
  resource_type VARCHAR(100) NOT NULL,
  resource_id UUID,
  details JSONB,
  ip_address INET,
  user_agent TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_regulations_workspace_id ON regulations(workspace_id);
CREATE INDEX idx_regulations_jurisdiction ON regulations(jurisdiction);
CREATE INDEX idx_regulations_status ON regulations(status);
CREATE INDEX idx_comparisons_workspace_id ON comparisons(workspace_id);
CREATE INDEX idx_impacts_clause_id ON impacts(clause_id);
CREATE INDEX idx_updates_regulation_id ON updates(regulation_id);
CREATE INDEX idx_qa_sessions_workspace_id ON qa_sessions(workspace_id);
CREATE INDEX idx_audit_log_workspace_id ON audit_log(workspace_id);
CREATE INDEX idx_audit_log_created_at ON audit_log(created_at);

-- Row Level Security setup (will be configured per workspace)
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE regulations ENABLE ROW LEVEL SECURITY;
ALTER TABLE clauses ENABLE ROW LEVEL SECURITY;
ALTER TABLE comparisons ENABLE ROW LEVEL SECURITY;
ALTER TABLE impacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE updates ENABLE ROW LEVEL SECURITY;
ALTER TABLE qa_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE citations ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
