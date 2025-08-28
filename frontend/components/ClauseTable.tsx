'use client';

import React, { useState, useMemo } from 'react';
import { Clause } from '@/lib/types';
import {
  ChevronUpIcon,
  ChevronDownIcon,
  MagnifyingGlassIcon,
  AdjustmentsHorizontalIcon,
  EyeIcon
} from '@heroicons/react/24/outline';

interface ClauseTableProps {
  clauses: Clause[];
  onClauseClick?: (clause: Clause) => void;
  selectedClauseId?: string;
  showRegulationColumn?: boolean;
  className?: string;
}

type SortField = 'section_number' | 'title' | 'created_at' | 'content_length';
type SortDirection = 'asc' | 'desc';

export default function ClauseTable({
  clauses,
  onClauseClick,
  selectedClauseId,
  showRegulationColumn = false,
  className = ''
}: ClauseTableProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTopics, setSelectedTopics] = useState<string[]>([]);
  const [selectedOntologyTags, setSelectedOntologyTags] = useState<string[]>([]);
  const [sortField, setSortField] = useState<SortField>('section_number');
  const [sortDirection, setSortDirection] = useState<SortDirection>('asc');
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const [showFilters, setShowFilters] = useState(false);

  // Get unique topics and ontology tags
  const { allTopics, allOntologyTags } = useMemo(() => {
    const topics = new Set<string>();
    const ontologyTags = new Set<string>();

    clauses.forEach(clause => {
      clause.topics?.forEach(topic => topics.add(topic));
      clause.ontology_tags?.forEach(tag => ontologyTags.add(tag));
    });

    return {
      allTopics: Array.from(topics).sort(),
      allOntologyTags: Array.from(ontologyTags).sort()
    };
  }, [clauses]);

  // Filter and sort clauses
  const processedClauses = useMemo(() => {
    let filtered = clauses;

    // Text search
    if (searchTerm) {
      const searchLower = searchTerm.toLowerCase();
      filtered = filtered.filter(clause =>
        clause.content.toLowerCase().includes(searchLower) ||
        clause.title?.toLowerCase().includes(searchLower) ||
        clause.section_number?.toLowerCase().includes(searchLower)
      );
    }

    // Topic filter
    if (selectedTopics.length > 0) {
      filtered = filtered.filter(clause =>
        clause.topics?.some(topic => selectedTopics.includes(topic))
      );
    }

    // Ontology tag filter
    if (selectedOntologyTags.length > 0) {
      filtered = filtered.filter(clause =>
        clause.ontology_tags?.some(tag => selectedOntologyTags.includes(tag))
      );
    }

    // Sort
    filtered.sort((a, b) => {
      let aValue: any, bValue: any;

      switch (sortField) {
        case 'section_number':
          aValue = a.section_number || '';
          bValue = b.section_number || '';
          break;
        case 'title':
          aValue = a.title || '';
          bValue = b.title || '';
          break;
        case 'created_at':
          aValue = new Date(a.created_at);
          bValue = new Date(b.created_at);
          break;
        case 'content_length':
          aValue = a.content.length;
          bValue = b.content.length;
          break;
        default:
          return 0;
      }

      if (aValue < bValue) return sortDirection === 'asc' ? -1 : 1;
      if (aValue > bValue) return sortDirection === 'asc' ? 1 : -1;
      return 0;
    });

    return filtered;
  }, [clauses, searchTerm, selectedTopics, selectedOntologyTags, sortField, sortDirection]);

  // Pagination
  const totalPages = Math.ceil(processedClauses.length / pageSize);
  const paginatedClauses = processedClauses.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  const clearFilters = () => {
    setSearchTerm('');
    setSelectedTopics([]);
    setSelectedOntologyTags([]);
    setCurrentPage(1);
  };

  const SortButton = ({ field, children }: { field: SortField; children: React.ReactNode }) => (
    <button
      onClick={() => handleSort(field)}
      className="flex items-center space-x-1 hover:text-blue-600"
    >
      <span>{children}</span>
      {sortField === field && (
        sortDirection === 'asc' ?
          <ChevronUpIcon className="w-4 h-4" /> :
          <ChevronDownIcon className="w-4 h-4" />
      )}
    </button>
  );

  return (
    <div className={`bg-white rounded-lg shadow ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold text-gray-900">Clauses</h2>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200"
          >
            <AdjustmentsHorizontalIcon className="w-4 h-4 mr-2" />
            Filters
          </button>
        </div>
      </div>

      {/* Filters */}
      {showFilters && (
        <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Search */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Search
              </label>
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

            {/* Topics */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Topics ({selectedTopics.length} selected)
              </label>
              <select
                multiple
                value={selectedTopics}
                onChange={(e) => {
                  const values = Array.from(e.target.selectedOptions, option => option.value);
                  setSelectedTopics(values);
                }}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                size={3}
              >
                {allTopics.map(topic => (
                  <option key={topic} value={topic}>{topic}</option>
                ))}
              </select>
            </div>

            {/* Ontology Tags */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Ontology Tags ({selectedOntologyTags.length} selected)
              </label>
              <select
                multiple
                value={selectedOntologyTags}
                onChange={(e) => {
                  const values = Array.from(e.target.selectedOptions, option => option.value);
                  setSelectedOntologyTags(values);
                }}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                size={3}
              >
                {allOntologyTags.map(tag => (
                  <option key={tag} value={tag}>{tag}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Filter Actions */}
          <div className="mt-4 flex items-center justify-between">
            <div className="text-sm text-gray-600">
              Showing {paginatedClauses.length} of {processedClauses.length} clauses
            </div>
            <button
              onClick={clearFilters}
              className="px-3 py-1 text-sm text-blue-600 hover:text-blue-800"
            >
              Clear all filters
            </button>
          </div>
        </div>
      )}

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                <SortButton field="section_number">Section</SortButton>
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                <SortButton field="title">Title</SortButton>
              </th>
              {showRegulationColumn && (
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Regulation
                </th>
              )}
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Content Preview
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Topics
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                <SortButton field="created_at">Created</SortButton>
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {paginatedClauses.map((clause) => (
              <tr
                key={clause.id}
                className={`hover:bg-gray-50 cursor-pointer ${
                  selectedClauseId === clause.id ? 'bg-blue-50' : ''
                }`}
                onClick={() => onClauseClick?.(clause)}
              >
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                  {clause.section_number || '—'}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {clause.title || '—'}
                </td>
                {showRegulationColumn && (
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                    {clause.regulation_id}
                  </td>
                )}
                <td className="px-6 py-4 text-sm text-gray-900 max-w-xs">
                  <div className="truncate">
                    {clause.content.length > 100
                      ? `${clause.content.substring(0, 100)}...`
                      : clause.content
                    }
                  </div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <div className="flex flex-wrap gap-1">
                    {clause.topics?.slice(0, 2).map(topic => (
                      <span
                        key={topic}
                        className="px-2 py-0.5 bg-blue-100 text-blue-800 text-xs rounded-full"
                      >
                        {topic}
                      </span>
                    ))}
                    {clause.topics && clause.topics.length > 2 && (
                      <span className="px-2 py-0.5 bg-gray-100 text-gray-800 text-xs rounded-full">
                        +{clause.topics.length - 2}
                      </span>
                    )}
                  </div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  {new Date(clause.created_at).toLocaleDateString()}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onClauseClick?.(clause);
                    }}
                    className="flex items-center text-blue-600 hover:text-blue-800"
                  >
                    <EyeIcon className="w-4 h-4 mr-1" />
                    View
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="px-6 py-4 border-t border-gray-200 flex items-center justify-between">
          <div className="text-sm text-gray-700">
            Page {currentPage} of {totalPages}
          </div>
          <div className="flex space-x-2">
            <button
              onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
              disabled={currentPage === 1}
              className="px-3 py-1 text-sm border border-gray-300 rounded-md disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
            >
              Previous
            </button>
            <button
              onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
              disabled={currentPage === totalPages}
              className="px-3 py-1 text-sm border border-gray-300 rounded-md disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {processedClauses.length === 0 && (
        <div className="px-6 py-12 text-center">
          <p className="text-gray-500">No clauses found matching your criteria.</p>
          <button
            onClick={clearFilters}
            className="mt-2 text-blue-600 hover:text-blue-800 text-sm"
          >
            Clear filters
          </button>
        </div>
      )}
    </div>
  );
}
