'use client';

import React, { useState, useEffect } from 'react';
import { ComparisonViewData, SimilarityCategory } from '@/lib/types';
import ReactDiffViewer from 'react-diff-viewer';
import { ChevronLeftIcon, ChevronRightIcon, MagnifyingGlassIcon } from '@heroicons/react/24/outline';

interface ComparisonViewProps {
  comparisonId?: string;
  comparisonData?: ComparisonViewData;
  onNavigate?: (direction: 'prev' | 'next') => void;
  className?: string;
}

export default function ComparisonView({
  comparisonId,
  comparisonData,
  onNavigate,
  className = ''
}: ComparisonViewProps) {
  const [data, setData] = useState<ComparisonViewData | null>(comparisonData || null);
  const [loading, setLoading] = useState(false);
  const [showDiff, setShowDiff] = useState(false);

  // Mock data for demonstration
  useEffect(() => {
    if (!comparisonData && !comparisonId) {
      // Generate mock data for demonstration
      const mockData: ComparisonViewData = {
        comparison: {
          id: 'comp-1',
          workspace_id: 'ws-1',
          source_clause_id: 'clause-1',
          target_clause_id: 'clause-2',
          similarity_score: 0.85,
          differences: {
            additions: 2,
            deletions: 1,
            diff_lines: [
              '--- regulation1',
              '+++ regulation2',
              '@@ -1,3 +1,3 @@',
              '- The AI system shall ensure transparency in decision-making processes.',
              '+ The AI system must ensure transparency and explainability in decision-making processes.',
              '+ Additionally, the system shall provide clear reasoning for automated decisions.'
            ],
            has_differences: true
          },
          alignment_notes: {
            similarity_category: 'very_similar',
            topic_similarity: 0.9,
            ontology_similarity: 0.8
          },
          created_at: new Date().toISOString()
        },
        source_clause: {
          id: 'clause-1',
          regulation_id: 'reg-1',
          section_number: 'Article 5',
          title: 'Transparency Requirements',
          content: 'The AI system shall ensure transparency in decision-making processes. Providers must document the decision-making process and make it available for inspection.',
          topics: ['transparency', 'accountability'],
          ontology_tags: ['transparency:explainability', 'accountability:documentation'],
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        },
        target_clause: {
          id: 'clause-2',
          regulation_id: 'reg-2',
          section_number: 'Section 4.2',
          title: 'Explainability Standards',
          content: 'The AI system must ensure transparency and explainability in decision-making processes. Additionally, the system shall provide clear reasoning for automated decisions. Providers must document the decision-making process and make it available for inspection.',
          topics: ['transparency', 'fairness'],
          ontology_tags: ['transparency:explainability', 'fairness:accountability'],
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        },
        source_regulation: {
          id: 'reg-1',
          workspace_id: 'ws-1',
          title: 'EU AI Act',
          jurisdiction: 'EU',
          status: 'published',
          version: 1,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        },
        target_regulation: {
          id: 'reg-2',
          workspace_id: 'ws-1',
          title: 'US AI Executive Order',
          jurisdiction: 'US',
          status: 'published',
          version: 1,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        }
      };
      setData(mockData);
    } else {
      setData(comparisonData || null);
    }
  }, [comparisonData, comparisonId]);

  if (!data) {
    return (
      <div className={`flex items-center justify-center h-64 ${className}`}>
        <div className="text-gray-500">Loading comparison...</div>
      </div>
    );
  }

  const getSimilarityColor = (category: string) => {
    const colors = {
      identical: 'bg-green-100 text-green-800',
      very_similar: 'bg-blue-100 text-blue-800',
      similar: 'bg-yellow-100 text-yellow-800',
      somewhat_similar: 'bg-orange-100 text-orange-800',
      different: 'bg-red-100 text-red-800'
    };
    return colors[category as keyof typeof colors] || colors.different;
  };

  const renderClause = (clause: any, isSource: boolean) => (
    <div className={`p-6 bg-white rounded-lg border ${isSource ? 'border-blue-200' : 'border-green-200'}`}>
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-gray-900">
          {clause.section_number && `${clause.section_number}: `}
          {clause.title || 'Untitled Clause'}
        </h3>
        <p className="text-sm text-gray-600">
          {isSource ? data.source_regulation.title : data.target_regulation.title} • {isSource ? data.source_regulation.jurisdiction : data.target_regulation.jurisdiction}
        </p>
      </div>

      <div className="mb-4">
        <div className="flex flex-wrap gap-2 mb-2">
          {clause.topics?.map((topic: string) => (
            <span key={topic} className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded-full">
              {topic}
            </span>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          {clause.ontology_tags?.map((tag: string) => (
            <span key={tag} className="px-2 py-1 bg-blue-100 text-blue-700 text-xs rounded-full">
              {tag}
            </span>
          ))}
        </div>
      </div>

      <div className="text-gray-800 leading-relaxed whitespace-pre-wrap">
        {clause.content}
      </div>
    </div>
  );

  return (
    <div className={`bg-white rounded-lg shadow-lg ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-semibold text-gray-900">Clause Comparison</h2>
            <p className="text-sm text-gray-600 mt-1">
              Similarity Score: {(data.comparison.similarity_score * 100).toFixed(1)}%
            </p>
          </div>

          <div className="flex items-center space-x-4">
            <span className={`similarity-badge ${getSimilarityColor(data.comparison.alignment_notes.similarity_category)}`}>
              {data.comparison.alignment_notes.similarity_category.replace('_', ' ').toUpperCase()}
            </span>

            <button
              onClick={() => setShowDiff(!showDiff)}
              className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200"
            >
              <MagnifyingGlassIcon className="w-4 h-4 mr-2" />
              {showDiff ? 'Hide' : 'Show'} Differences
            </button>

            {onNavigate && (
              <>
                <button
                  onClick={() => onNavigate('prev')}
                  className="p-2 text-gray-400 hover:text-gray-600"
                >
                  <ChevronLeftIcon className="w-5 h-5" />
                </button>
                <button
                  onClick={() => onNavigate('next')}
                  className="p-2 text-gray-400 hover:text-gray-600"
                >
                  <ChevronRightIcon className="w-5 h-5" />
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      {/* Comparison Stats */}
      <div className="px-6 py-4 bg-gray-50 border-b border-gray-200">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-gray-600">Topic Similarity:</span>
            <span className="ml-2 font-medium">{(data.comparison.alignment_notes.topic_similarity * 100).toFixed(1)}%</span>
          </div>
          <div>
            <span className="text-gray-600">Ontology Similarity:</span>
            <span className="ml-2 font-medium">{(data.comparison.alignment_notes.ontology_similarity * 100).toFixed(1)}%</span>
          </div>
          <div>
            <span className="text-gray-600">Additions:</span>
            <span className="ml-2 font-medium text-green-600">+{data.comparison.differences.additions}</span>
          </div>
          <div>
            <span className="text-gray-600">Deletions:</span>
            <span className="ml-2 font-medium text-red-600">-{data.comparison.differences.deletions}</span>
          </div>
        </div>
      </div>

      {/* Diff View */}
      {showDiff && (
        <div className="px-6 py-4 border-b border-gray-200">
          <ReactDiffViewer
            oldValue={data.source_clause.content}
            newValue={data.target_clause.content}
            splitView={true}
            hideLineNumbers={false}
            showDiffOnly={false}
            useDarkTheme={false}
            leftTitle={`${data.source_regulation.jurisdiction} - ${data.source_clause.section_number}`}
            rightTitle={`${data.target_regulation.jurisdiction} - ${data.target_clause.section_number}`}
          />
        </div>
      )}

      {/* Side-by-side Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 p-6">
        <div>
          <div className="mb-2 text-sm font-medium text-blue-700">Source</div>
          {renderClause(data.source_clause, true)}
        </div>

        <div>
          <div className="mb-2 text-sm font-medium text-green-700">Target</div>
          {renderClause(data.target_clause, false)}
        </div>
      </div>
    </div>
  );
}
