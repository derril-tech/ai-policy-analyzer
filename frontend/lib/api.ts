import axios from 'axios';
import {
  Regulation,
  Clause,
  Comparison,
  ComparisonViewData,
  QaSession,
  QaAnswer
} from './types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || '';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// Regulations API
export const regulationsApi = {
  async getRegulations(params?: {
    workspace_id?: string;
    jurisdiction?: string;
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<Regulation[]> {
    const response = await api.get('/v1/regulations', { params });
    return response.data;
  },

  async getRegulation(id: string): Promise<Regulation> {
    const response = await api.get(`/v1/regulations/${id}`);
    return response.data;
  },

  async getRegulationWithClauses(id: string): Promise<Regulation & { clauses: Clause[] }> {
    const response = await api.get(`/v1/regulations/${id}/with-clauses`);
    return response.data;
  },

  async ingestRegulation(data: {
    workspace_id: string;
    title: string;
    jurisdiction: string;
    body?: string;
    status?: string;
    source_url?: string;
    metadata?: Record<string, any>;
  }): Promise<Regulation> {
    const response = await api.post('/v1/regulations/ingest', data);
    return response.data;
  },
};

// Clauses API
export const clausesApi = {
  async getClausesByRegulation(regulationId: string): Promise<Clause[]> {
    const response = await api.get(`/v1/regulations/${regulationId}/clauses`);
    return response.data;
  },

  async searchClauses(params?: {
    regulation_id?: string;
    topics?: string[];
    ontology_tags?: string[];
    limit?: number;
    offset?: number;
  }): Promise<Clause[]> {
    const response = await api.get('/v1/regulations/clauses/search', { params });
    return response.data;
  },
};

// Comparisons API
export const comparisonsApi = {
  async getComparisons(workspaceId: string): Promise<Comparison[]> {
    // This would need to be implemented in the backend
    // For now, we'll return a placeholder
    return [];
  },

  async getComparisonView(comparisonId: string): Promise<ComparisonViewData> {
    // This would need to be implemented in the backend
    // For now, we'll return a placeholder
    throw new Error('Not implemented yet');
  },

  async triggerComparison(workspaceId: string, regulationIds?: string[]): Promise<void> {
    await api.post('/v1/comparisons/run', {
      workspace_id: workspaceId,
      regulation_ids: regulationIds,
    });
  },
};

// QA API
export const qaApi = {
  async askQuestion(data: {
    question: string;
    workspace_id: string;
    user_id?: string;
    context?: Record<string, any>;
  }): Promise<{ session_id: string; status: string }> {
    const response = await api.post('/v1/qa', data);
    return response.data;
  },

  async getAnswer(sessionId: string): Promise<QaAnswer> {
    const response = await api.get(`/v1/qa/answers/${sessionId}`);
    return response.data;
  },

  async getQaSession(sessionId: string): Promise<QaSession> {
    const response = await api.get(`/v1/qa/sessions/${sessionId}`);
    return response.data;
  },

  async getQaSessions(params?: {
    workspace_id?: string;
    user_id?: string;
    limit?: number;
    offset?: number;
  }): Promise<QaSession[]> {
    const response = await api.get('/v1/qa/sessions', { params });
    return response.data;
  },

  // Streaming answer (would need to be implemented with Server-Sent Events)
  async streamAnswer(sessionId: string): Promise<EventSource> {
    const eventSource = new EventSource(`${API_BASE_URL}/v1/qa/stream/${sessionId}`);
    return eventSource;
  },
};

export default api;
