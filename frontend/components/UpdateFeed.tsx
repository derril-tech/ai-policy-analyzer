import React, { useState, useMemo } from 'react';
import { UpdateData, UpdateType } from '@/lib/types';
import {
  ClockIcon,
  DocumentTextIcon,
  ArrowPathIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
  XCircleIcon,
  MagnifyingGlassIcon,
  AdjustmentsHorizontalIcon
} from '@heroicons/react/24/outline';

interface UpdateFeedProps {
  updates: UpdateData[];
  onUpdateClick?: (update: UpdateData) => void;
  className?: string;
}

type FilterType = 'all' | UpdateType;
type SortOrder = 'newest' | 'oldest' | 'source' | 'type';

export default function UpdateFeed({
  updates,
  onUpdateClick,
  className = ''
}: UpdateFeedProps) {
  const [filter, setFilter] = useState<FilterType>('all');
  const [sortOrder, setSortOrder] = useState<SortOrder>('newest');
  const [searchTerm, setSearchTerm] = useState('');

  const getUpdateIcon = (type: UpdateType) => {
    switch (type) {
      case 'amendment':
        return <DocumentTextIcon className="w-5 h-5 text-blue-500" />;
      case 'clarification':
        return <ExclamationTriangleIcon className="w-5 h-5 text-yellow-500" />;
      case 'new_regulation':
        return <CheckCircleIcon className="w-5 h-5 text-green-500" />;
      case 'repeal':
        return <XCircleIcon className="w-5 h-5 text-red-500" />;
      case 'update':
        return <ArrowPathIcon className="w-5 h-5 text-purple-500" />;
      default:
        return <ClockIcon className="w-5 h-5 text-gray-500" />;
    }
  };

  const getUpdateTypeColor = (type: UpdateType) => {
    switch (type) {
      case 'amendment':
        return 'bg-blue-100 text-blue-800';
      case 'clarification':
        return 'bg-yellow-100 text-yellow-800';
      case 'new_regulation':
        return 'bg-green-100 text-green-800';
      case 'repeal':
        return 'bg-red-100 text-red-800';
      case 'update':
        return 'bg-purple-100 text-purple-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getUrgencyColor = (urgency: string) => {
    switch (urgency) {
      case 'high':
        return 'border-l-red-500';
      case 'medium':
        return 'border-l-yellow-500';
      case 'low':
        return 'border-l-green-500';
      default:
        return 'border-l-gray-500';
    }
  };

  const filteredAndSortedUpdates = useMemo(() => {
    let filtered = updates;

    // Apply filter
    if (filter !== 'all') {
      filtered = filtered.filter(update => update.update_type === filter);
    }

    // Apply search
    if (searchTerm) {
      filtered = filtered.filter(update =>
        update.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
        update.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
        update.source_name.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply sorting
    filtered.sort((a, b) => {
      switch (sortOrder) {
        case 'newest':
          return new Date(b.detected_at).getTime() - new Date(a.detected_at).getTime();
        case 'oldest':
          return new Date(a.detected_at).getTime() - new Date(b.detected_at).getTime();
        case 'source':
          return a.source_name.localeCompare(b.source_name);
        case 'type':
          return a.update_type.localeCompare(b.update_type);
        default:
          return 0;
      }
    });

    return filtered;
  }, [updates, filter, sortOrder, searchTerm]);

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffInHours = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60));

    if (diffInHours < 24) {
      return diffInHours === 0 ? 'Just now' : `${diffInHours}h ago`;
    } else if (diffInHours < 24 * 7) {
      const days = Math.floor(diffInHours / 24);
      return `${days}d ago`;
    } else {
      return date.toLocaleDateString();
    }
  };

  return (
    <div className={`bg-white rounded-lg shadow ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold text-gray-900 flex items-center">
            <ClockIcon className="w-6 h-6 mr-2" />
            Regulation Updates
          </h2>
          <div className="text-sm text-gray-600">
            {filteredAndSortedUpdates.length} updates
          </div>
        </div>
      </div>

      {/* Filters and Search */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex flex-col sm:flex-row gap-4">
          {/* Search */}
          <div className="flex-1 relative">
            <MagnifyingGlassIcon className="w-5 h-5 absolute left-3 top-3 text-gray-400" />
            <input
              type="text"
              placeholder="Search updates..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Filter */}
          <div className="flex gap-2">
            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value as FilterType)}
              className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="all">All Types</option>
              <option value="amendment">Amendments</option>
              <option value="clarification">Clarifications</option>
              <option value="new_regulation">New Regulations</option>
              <option value="repeal">Repeals</option>
              <option value="update">Updates</option>
            </select>

            <select
              value={sortOrder}
              onChange={(e) => setSortOrder(e.target.value as SortOrder)}
              className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="newest">Newest First</option>
              <option value="oldest">Oldest First</option>
              <option value="source">By Source</option>
              <option value="type">By Type</option>
            </select>
          </div>
        </div>
      </div>

      {/* Updates List */}
      <div className="max-h-96 overflow-y-auto">
        {filteredAndSortedUpdates.length === 0 ? (
          <div className="px-6 py-12 text-center">
            <ClockIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Updates Found</h3>
            <p className="text-gray-600">
              {searchTerm || filter !== 'all'
                ? 'Try adjusting your search or filter criteria.'
                : 'No regulation updates have been detected yet.'}
            </p>
          </div>
        ) : (
          <div className="divide-y divide-gray-200">
            {filteredAndSortedUpdates.map((update, index) => (
              <div
                key={update.id}
                className={`px-6 py-4 hover:bg-gray-50 cursor-pointer transition-colors ${
                  update.urgency === 'high' ? getUrgencyColor(update.urgency) + ' border-l-4' : ''
                }`}
                onClick={() => onUpdateClick?.(update)}
              >
                <div className="flex items-start space-x-3">
                  {/* Icon */}
                  <div className="flex-shrink-0 mt-1">
                    {getUpdateIcon(update.update_type)}
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <h3 className="text-sm font-medium text-gray-900 truncate">
                        {update.title}
                      </h3>
                      <div className="flex items-center space-x-2 ml-2">
                        <span className={`px-2 py-1 text-xs font-medium rounded-full ${getUpdateTypeColor(update.update_type)}`}>
                          {update.update_type.replace('_', ' ')}
                        </span>
                        {update.urgency === 'high' && (
                          <ExclamationTriangleIcon className="w-4 h-4 text-red-500" />
                        )}
                      </div>
                    </div>

                    <p className="mt-1 text-sm text-gray-600 line-clamp-2">
                      {update.description}
                    </p>

                    <div className="mt-2 flex items-center justify-between">
                      <div className="flex items-center space-x-4 text-xs text-gray-500">
                        <span>{update.source_name}</span>
                        <span>{update.jurisdiction}</span>
                        <span>{formatDate(update.detected_at)}</span>
                      </div>

                      {update.diff_info && (
                        <div className="text-xs text-gray-500">
                          {update.diff_info.has_significant_changes ? 'Significant changes' : 'Minor updates'}
                        </div>
                      )}
                    </div>

                    {/* Impact Indicators */}
                    {update.impact_assessment && (
                      <div className="mt-2 flex items-center space-x-4 text-xs">
                        {update.impact_assessment.affected_stakeholders > 0 && (
                          <span className="text-orange-600">
                            {update.impact_assessment.affected_stakeholders} stakeholders affected
                          </span>
                        )}
                        {update.impact_assessment.compliance_deadline && (
                          <span className="text-red-600">
                            Deadline: {new Date(update.impact_assessment.compliance_deadline).toLocaleDateString()}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="px-6 py-4 border-t border-gray-200 bg-gray-50">
        <div className="flex items-center justify-between">
          <div className="text-sm text-gray-600">
            Showing {filteredAndSortedUpdates.length} of {updates.length} updates
          </div>
          <button className="text-sm text-blue-600 hover:text-blue-800 font-medium">
            View All Updates
          </button>
        </div>
      </div>
    </div>
  );
}
