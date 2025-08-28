'use client';

import React, { useState, useEffect, useMemo } from 'react';
import { Regulation, Clause } from '@/lib/types';
import { ChevronDownIcon, ChevronRightIcon, MagnifyingGlassIcon, DocumentTextIcon } from '@heroicons/react/24/outline';

interface RegulationViewerProps {
  regulation: Regulation;
  clauses: Clause[];
  onClauseClick?: (clause: Clause) => void;
  highlightedClauseId?: string;
  className?: string;
}

export default function RegulationViewer({
  regulation,
  clauses,
  onClauseClick,
  highlightedClauseId,
  className = ''
}: RegulationViewerProps) {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set());
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTopics, setSelectedTopics] = useState<string[]>([]);

  // Group clauses by section
  const clausesBySection = useMemo(() => {
    const grouped: { [key: string]: Clause[] } = {};
    clauses.forEach(clause => {
      const section = clause.section_number || 'General';
      if (!grouped[section]) {
        grouped[section] = [];
      }
      grouped[section].push(clause);
    });
    return grouped;
  }, [clauses]);

  // Get all unique topics
  const allTopics = useMemo(() => {
    const topics = new Set<string>();
    clauses.forEach(clause => {
      clause.topics?.forEach(topic => topics.add(topic));
    });
    return Array.from(topics).sort();
  }, [clauses]);

  // Filter clauses based on search and topics
  const filteredClauses = useMemo(() => {
    let filtered = clauses;

    if (searchTerm) {
      filtered = filtered.filter(clause =>
        clause.content.toLowerCase().includes(searchTerm.toLowerCase()) ||
        clause.title?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        clause.section_number?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    if (selectedTopics.length > 0) {
      filtered = filtered.filter(clause =>
        clause.topics?.some(topic => selectedTopics.includes(topic))
      );
    }

    return filtered;
  }, [clauses, searchTerm, selectedTopics]);

  const toggleSection = (section: string) => {
    const newExpanded = new Set(expandedSections);
    if (newExpanded.has(section)) {
      newExpanded.delete(section);
    } else {
      newExpanded.add(section);
    }
    setExpandedSections(newExpanded);
  };

  const highlightText = (text: string, searchTerm: string) => {
    if (!searchTerm) return text;

    const regex = new RegExp(`(${searchTerm})`, 'gi');
    const parts = text.split(regex);

    return parts.map((part, index) =>
      regex.test(part) ? (
        <mark key={index} className="bg-yellow-200 px-0.5 rounded">
          {part}
        </mark>
      ) : part
    );
  };

  const renderClause = (clause: Clause) => {
    const isHighlighted = highlightedClauseId === clause.id;
    const isFiltered = !filteredClauses.includes(clause);

    if (isFiltered) return null;

    return (
      <div
        key={clause.id}
        className={`mb-4 p-4 rounded-lg border cursor-pointer transition-colors ${
          isHighlighted
            ? 'bg-blue-50 border-blue-300 shadow-md'
            : 'bg-gray-50 border-gray-200 hover:bg-gray-100'
        }`}
        onClick={() => onClauseClick?.(clause)}
      >
        <div className="flex items-start justify-between mb-2">
          <div className="flex-1">
            <div className="flex items-center space-x-2 mb-1">
              <span className="text-sm font-medium text-gray-900">
                {clause.section_number}
              </span>
              {clause.title && (
                <span className="text-sm text-gray-600">• {clause.title}</span>
              )}
            </div>
            <div className="flex flex-wrap gap-1 mb-2">
              {clause.topics?.map(topic => (
                <span
                  key={topic}
                  className="px-2 py-0.5 bg-blue-100 text-blue-800 text-xs rounded-full"
                >
                  {topic}
                </span>
              ))}
            </div>
          </div>
        </div>

        <div className="text-sm text-gray-800 leading-relaxed">
          {highlightText(clause.content, searchTerm)}
        </div>

        {clause.ontology_tags && clause.ontology_tags.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {clause.ontology_tags.map(tag => (
              <span
                key={tag}
                className="px-2 py-0.5 bg-green-100 text-green-800 text-xs rounded-full"
              >
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className={`bg-white rounded-lg shadow ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-semibold text-gray-900 flex items-center">
              <DocumentTextIcon className="w-6 h-6 mr-2" />
              {regulation.title}
            </h2>
            <p className="text-sm text-gray-600 mt-1">
              {regulation.jurisdiction} • Version {regulation.version} • {regulation.status}
            </p>
            {regulation.effective_date && (
              <p className="text-sm text-gray-600">
                Effective: {new Date(regulation.effective_date).toLocaleDateString()}
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Controls */}
      <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
        <div className="flex flex-col sm:flex-row gap-4">
          {/* Search */}
          <div className="flex-1">
            <div className="relative">
              <MagnifyingGlassIcon className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
              <input
                type="text"
                placeholder="Search clauses..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>

          {/* Topic Filter */}
          <div className="sm:w-64">
            <select
              multiple
              value={selectedTopics}
              onChange={(e) => {
                const values = Array.from(e.target.selectedOptions, option => option.value);
                setSelectedTopics(values);
              }}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              {allTopics.map(topic => (
                <option key={topic} value={topic}>{topic}</option>
              ))}
            </select>
            {selectedTopics.length > 0 && (
              <button
                onClick={() => setSelectedTopics([])}
                className="mt-1 text-sm text-blue-600 hover:text-blue-800"
              >
                Clear filters
              </button>
            )}
          </div>
        </div>

        {/* Stats */}
        <div className="mt-4 flex items-center justify-between text-sm text-gray-600">
          <span>
            Showing {filteredClauses.length} of {clauses.length} clauses
          </span>
          <span>
            {Object.keys(clausesBySection).length} sections
          </span>
        </div>
      </div>

      {/* Content */}
      <div className="max-h-96 overflow-y-auto">
        <div className="p-6">
          {Object.entries(clausesBySection).map(([section, sectionClauses]) => {
            const filteredSectionClauses = sectionClauses.filter(clause =>
              filteredClauses.includes(clause)
            );

            if (filteredSectionClauses.length === 0) return null;

            const isExpanded = expandedSections.has(section);

            return (
              <div key={section} className="mb-6">
                <button
                  onClick={() => toggleSection(section)}
                  className="flex items-center w-full text-left p-3 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
                >
                  {isExpanded ? (
                    <ChevronDownIcon className="w-5 h-5 mr-2" />
                  ) : (
                    <ChevronRightIcon className="w-5 h-5 mr-2" />
                  )}
                  <span className="font-medium text-gray-900">{section}</span>
                  <span className="ml-2 text-sm text-gray-600">
                    ({filteredSectionClauses.length} clauses)
                  </span>
                </button>

                {isExpanded && (
                  <div className="mt-3 ml-7">
                    {filteredSectionClauses.map(renderClause)}
                  </div>
                )}
              </div>
            );
          })}

          {filteredClauses.length === 0 && (
            <div className="text-center py-12">
              <DocumentTextIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No clauses found</h3>
              <p className="text-gray-600">
                {searchTerm || selectedTopics.length > 0
                  ? 'Try adjusting your search or filters'
                  : 'This regulation has no clauses yet'
                }
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
