'use client';

import React, { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import RegulationViewer from '@/components/RegulationViewer';
import ClauseTable from '@/components/ClauseTable';
import { Regulation, Clause } from '@/lib/types';
import { regulationsApi, clausesApi } from '@/lib/api';

export default function RegulationDetailPage() {
  const params = useParams();
  const regulationId = params.id as string;

  const [regulation, setRegulation] = useState<Regulation | null>(null);
  const [clauses, setClauses] = useState<Clause[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedClauseId, setSelectedClauseId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'viewer' | 'table'>('viewer');

  useEffect(() => {
    const loadData = async () => {
      try {
        setLoading(true);
        const [regulationData, clausesData] = await Promise.all([
          regulationsApi.getRegulation(regulationId),
          clausesApi.getClausesByRegulation(regulationId)
        ]);

        setRegulation(regulationData);
        setClauses(clausesData);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load regulation');
      } finally {
        setLoading(false);
      }
    };

    if (regulationId) {
      loadData();
    }
  }, [regulationId]);

  const handleClauseClick = (clause: Clause) => {
    setSelectedClauseId(clause.id);
    // Scroll to the selected clause in viewer mode
    if (viewMode === 'viewer') {
      const element = document.getElementById(`clause-${clause.id}`);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-center h-64">
          <div className="text-gray-500">Loading regulation...</div>
        </div>
      </div>
    );
  }

  if (error || !regulation) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="bg-red-50 border border-red-200 rounded-md p-4">
          <div className="text-red-800">
            {error || 'Regulation not found'}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">{regulation.title}</h1>
            <p className="mt-2 text-gray-600">
              {regulation.jurisdiction} • Version {regulation.version} • {regulation.status}
            </p>
            {regulation.effective_date && (
              <p className="text-sm text-gray-500">
                Effective: {new Date(regulation.effective_date).toLocaleDateString()}
              </p>
            )}
            {regulation.source_url && (
              <p className="text-sm text-gray-500">
                Source: <a href={regulation.source_url} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:text-blue-800">
                  {regulation.source_url}
                </a>
              </p>
            )}
          </div>

          <div className="flex space-x-2">
            <button
              onClick={() => setViewMode('viewer')}
              className={`px-4 py-2 rounded-md text-sm font-medium ${
                viewMode === 'viewer'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Document View
            </button>
            <button
              onClick={() => setViewMode('table')}
              className={`px-4 py-2 rounded-md text-sm font-medium ${
                viewMode === 'table'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Table View
            </button>
          </div>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-2xl font-bold text-gray-900">{clauses.length}</div>
          <div className="text-sm text-gray-600">Total Clauses</div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-2xl font-bold text-gray-900">
            {new Set(clauses.flatMap(c => c.topics || [])).size}
          </div>
          <div className="text-sm text-gray-600">Topics Covered</div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-2xl font-bold text-gray-900">
            {new Set(clauses.flatMap(c => c.ontology_tags || [])).size}
          </div>
          <div className="text-sm text-gray-600">Ontology Tags</div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="text-2xl font-bold text-gray-900">
            {Math.round(clauses.reduce((sum, c) => sum + c.content.length, 0) / clauses.length) || 0}
          </div>
          <div className="text-sm text-gray-600">Avg Clause Length</div>
        </div>
      </div>

      {/* Content */}
      {viewMode === 'viewer' ? (
        <RegulationViewer
          regulation={regulation}
          clauses={clauses}
          onClauseClick={handleClauseClick}
          highlightedClauseId={selectedClauseId || undefined}
        />
      ) : (
        <ClauseTable
          clauses={clauses}
          onClauseClick={handleClauseClick}
          selectedClauseId={selectedClauseId || undefined}
        />
      )}

      {/* Clause Details Sidebar */}
      {selectedClauseId && (
        <div className="mt-8 bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Selected Clause Details</h3>
          {(() => {
            const selectedClause = clauses.find(c => c.id === selectedClauseId);
            if (!selectedClause) return null;

            return (
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700">Section</label>
                  <p className="mt-1 text-sm text-gray-900">{selectedClause.section_number || 'N/A'}</p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Title</label>
                  <p className="mt-1 text-sm text-gray-900">{selectedClause.title || 'N/A'}</p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Content</label>
                  <p className="mt-1 text-sm text-gray-900 whitespace-pre-wrap">{selectedClause.content}</p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Topics</label>
                  <div className="mt-1 flex flex-wrap gap-2">
                    {selectedClause.topics?.map(topic => (
                      <span key={topic} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs rounded-full">
                        {topic}
                      </span>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Ontology Tags</label>
                  <div className="mt-1 flex flex-wrap gap-2">
                    {selectedClause.ontology_tags?.map(tag => (
                      <span key={tag} className="px-2 py-1 bg-green-100 text-green-800 text-xs rounded-full">
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>

                {selectedClause.metadata && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Metadata</label>
                    <pre className="mt-1 text-xs text-gray-600 bg-gray-50 p-2 rounded overflow-x-auto">
                      {JSON.stringify(selectedClause.metadata, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            );
          })()}
        </div>
      )}
    </div>
  );
}
