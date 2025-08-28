'use client';

import React, { useState } from 'react';
import QaAnswerPanel from '@/components/QaAnswerPanel';
import ClauseTable from '@/components/ClauseTable';
import { Citation, Clause } from '@/lib/types';
import { clausesApi } from '@/lib/api';

export default function QaPage() {
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [citationClauses, setCitationClauses] = useState<Clause[]>([]);
  const [workspaceId] = useState('ws-demo'); // Demo workspace ID

  const handleCitationClick = async (citation: Citation) => {
    setSelectedCitation(citation);

    // Load clauses related to the citation (in a real app, this would be more sophisticated)
    try {
      // For demo purposes, we'll load a few sample clauses
      // In a real implementation, you'd load clauses that are relevant to the citation
      const clauses = await clausesApi.searchClauses({
        limit: 5
      });
      setCitationClauses(clauses);
    } catch (error) {
      console.error('Failed to load citation clauses:', error);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">AI Policy Q&A</h1>
        <p className="mt-2 text-gray-600">
          Ask questions about AI regulations and get answers with citations to specific clauses
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main QA Panel */}
        <div className="lg:col-span-2">
          <QaAnswerPanel
            workspaceId={workspaceId}
            onCitationClick={handleCitationClick}
          />
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Selected Citation Details */}
          {selectedCitation && (
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Citation Details</h3>

              <div className="space-y-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700">Clause ID</label>
                  <p className="mt-1 text-sm text-gray-900 font-mono">
                    {selectedCitation.clause_id}
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Regulation ID</label>
                  <p className="mt-1 text-sm text-gray-900 font-mono">
                    {selectedCitation.regulation_id}
                  </p>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700">Relevance Score</label>
                  <div className="mt-1">
                    <div className="flex items-center">
                      <div className="flex-1 bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-blue-600 h-2 rounded-full"
                          style={{ width: `${selectedCitation.relevance_score * 100}%` }}
                        ></div>
                      </div>
                      <span className="ml-2 text-sm text-gray-600">
                        {(selectedCitation.relevance_score * 100).toFixed(1)}%
                      </span>
                    </div>
                  </div>
                </div>

                {selectedCitation.snippets && selectedCitation.snippets.length > 0 && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Relevant Snippets</label>
                    <div className="mt-1 space-y-2">
                      {selectedCitation.snippets.map((snippet, index) => (
                        <div key={index} className="p-2 bg-yellow-50 border-l-4 border-yellow-400 text-sm text-gray-800">
                          "{snippet.length > 100 ? `${snippet.substring(0, 100)}...` : snippet}"
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Example Questions */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Example Questions</h3>

            <div className="space-y-3">
              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-700">
                  "What are the transparency requirements for AI systems?"
                </p>
              </div>

              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-700">
                  "How do different jurisdictions handle data protection in AI?"
                </p>
              </div>

              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-700">
                  "What are the certification requirements for high-risk AI systems?"
                </p>
              </div>

              <div className="p-3 bg-gray-50 rounded-lg">
                <p className="text-sm text-gray-700">
                  "Compare EU and US approaches to AI accountability"
                </p>
              </div>
            </div>
          </div>

          {/* Tips */}
          <div className="bg-blue-50 rounded-lg p-6">
            <h3 className="text-lg font-semibold text-blue-900 mb-2">Tips for Better Questions</h3>

            <ul className="text-sm text-blue-800 space-y-1">
              <li>• Be specific about jurisdictions (EU, US, etc.)</li>
              <li>• Ask about specific topics (transparency, fairness, etc.)</li>
              <li>• Request comparisons between regulations</li>
              <li>• Ask for practical implications or requirements</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Citation Clauses Table */}
      {citationClauses.length > 0 && (
        <div className="mt-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Related Clauses</h2>
          <ClauseTable
            clauses={citationClauses}
            showRegulationColumn={true}
            className="max-h-96"
          />
        </div>
      )}
    </div>
  );
}
