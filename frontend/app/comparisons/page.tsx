'use client';

import React, { useState } from 'react';
import ComparisonView from '@/components/ComparisonView';

export default function ComparisonsPage() {
  const [currentComparison, setCurrentComparison] = useState(0);

  const handleNavigate = (direction: 'prev' | 'next') => {
    // Mock navigation logic
    if (direction === 'prev' && currentComparison > 0) {
      setCurrentComparison(currentComparison - 1);
    } else if (direction === 'next') {
      setCurrentComparison(currentComparison + 1);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Regulation Comparisons</h1>
        <p className="mt-2 text-gray-600">
          Compare AI policy clauses across different jurisdictions to identify similarities and differences.
        </p>
      </div>

      <div className="mb-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <button className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700">
              Run New Comparison
            </button>
            <button className="px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700">
              Filter Results
            </button>
          </div>

          <div className="text-sm text-gray-600">
            Showing comparison {currentComparison + 1} of 5
          </div>
        </div>
      </div>

      <ComparisonView
        onNavigate={handleNavigate}
        className="mb-8"
      />

      {/* Comparison List */}
      <div className="bg-white rounded-lg shadow">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">Recent Comparisons</h2>
        </div>

        <div className="divide-y divide-gray-200">
          {[
            {
              id: '1',
              title: 'EU AI Act vs US Executive Order',
              similarity: 0.85,
              clauses: 24,
              status: 'completed'
            },
            {
              id: '2',
              title: 'GDPR vs CCPA Privacy Requirements',
              similarity: 0.72,
              clauses: 18,
              status: 'completed'
            },
            {
              id: '3',
              title: 'UK AI Safety Act vs EU AI Act',
              similarity: 0.91,
              clauses: 32,
              status: 'processing'
            }
          ].map((comparison) => (
            <div key={comparison.id} className="px-6 py-4 hover:bg-gray-50 cursor-pointer">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-medium text-gray-900">{comparison.title}</h3>
                  <p className="text-sm text-gray-600">
                    {comparison.clauses} clauses compared • {(comparison.similarity * 100).toFixed(1)}% similarity
                  </p>
                </div>
                <div className="flex items-center space-x-2">
                  <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                    comparison.status === 'completed' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                  }`}>
                    {comparison.status}
                  </span>
                  <button className="text-blue-600 hover:text-blue-800 text-sm">
                    View Details
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
