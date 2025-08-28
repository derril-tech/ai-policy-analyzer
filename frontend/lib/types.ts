export interface Regulation {
  id: string;
  workspace_id: string;
  title: string;
  jurisdiction: string;
  status: 'draft' | 'published' | 'archived';
  effective_date?: string;
  version: number;
  source_url?: string;
  body?: string;
  created_at: string;
  updated_at: string;
}

export interface Clause {
  id: string;
  regulation_id: string;
  section_number?: string;
  title?: string;
  content: string;
  topics?: string[];
  ontology_tags?: string[];
  metadata?: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface Comparison {
  id: string;
  workspace_id: string;
  source_clause_id: string;
  target_clause_id: string;
  similarity_score: number;
  differences: {
    additions: number;
    deletions: number;
    diff_lines: string[];
    has_differences: boolean;
  };
  alignment_notes: {
    similarity_category: string;
    topic_similarity: number;
    ontology_similarity: number;
  };
  created_at: string;
  source_clause?: Clause;
  target_clause?: Clause;
  source_regulation?: Regulation;
  target_regulation?: Regulation;
}

export interface ComparisonViewData {
  comparison: Comparison;
  source_clause: Clause;
  target_clause: Clause;
  source_regulation: Regulation;
  target_regulation: Regulation;
}

export type SimilarityCategory = 'identical' | 'very_similar' | 'similar' | 'somewhat_similar' | 'different';

export interface QaSession {
  id: string;
  workspace_id: string;
  user_id?: string;
  question: string;
  created_at: string;
  answer?: QaAnswer;
}

export interface QaAnswer {
  session_id: string;
  question: string;
  answer: string;
  confidence: number;
  citations_count: number;
  citations: Citation[];
  status: string;
}

export interface Citation {
  clause_id: string;
  regulation_id: string;
  snippets: string[];
  relevance_score: number;
}
