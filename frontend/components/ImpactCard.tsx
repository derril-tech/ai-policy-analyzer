import React, { useState } from 'react';
import { ImpactData, StakeholderType } from '@/lib/types';
import {
  UserGroupIcon,
  BuildingOfficeIcon,
  UserIcon,
  ComputerDesktopIcon,
  AcademicCapIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
  ClockIcon,
  ChartBarIcon
} from '@heroicons/react/24/outline';

interface ImpactCardProps {
  impact: ImpactData;
  onViewDetails?: (impact: ImpactData) => void;
  className?: string;
}

export default function ImpactCard({
  impact,
  onViewDetails,
  className = ''
}: ImpactCardProps) {
  const [expanded, setExpanded] = useState(false);

  const getStakeholderIcon = (type: StakeholderType) => {
    switch (type) {
      case 'business':
        return <BuildingOfficeIcon className="w-5 h-5" />;
      case 'government':
        return <UserGroupIcon className="w-5 h-5" />;
      case 'consumer':
        return <UserIcon className="w-5 h-5" />;
      case 'developer':
        return <ComputerDesktopIcon className="w-5 h-5" />;
      case 'researcher':
        return <AcademicCapIcon className="w-5 h-5" />;
      default:
        return <UserIcon className="w-5 h-5" />;
    }
  };

  const getImpactColor = (level: string) => {
    switch (level) {
      case 'high':
        return 'bg-red-50 border-red-200 text-red-800';
      case 'medium':
        return 'bg-yellow-50 border-yellow-200 text-yellow-800';
      case 'low':
        return 'bg-green-50 border-green-200 text-green-800';
      default:
        return 'bg-gray-50 border-gray-200 text-gray-800';
    }
  };

  const getRiskIcon = (level: string) => {
    switch (level) {
      case 'high':
        return <ExclamationTriangleIcon className="w-4 h-4" />;
      case 'medium':
        return <ClockIcon className="w-4 h-4" />;
      case 'low':
        return <CheckCircleIcon className="w-4 h-4" />;
      default:
        return <ChartBarIcon className="w-4 h-4" />;
    }
  };

  return (
    <div className={`bg-white rounded-lg shadow border ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="flex items-center justify-center w-10 h-10 bg-blue-100 rounded-lg">
              {getStakeholderIcon(impact.stakeholder.type)}
            </div>
            <div>
              <h3 className="text-lg font-medium text-gray-900 capitalize">
                {impact.stakeholder.type} Impact
              </h3>
              <p className="text-sm text-gray-600">
                {impact.stakeholder.mentions} mentions in regulation
              </p>
            </div>
          </div>

          <div className={`px-3 py-1 rounded-full text-sm font-medium border ${getImpactColor(impact.stakeholder.impact_level)}`}>
            <div className="flex items-center space-x-1">
              {getRiskIcon(impact.stakeholder.impact_level)}
              <span className="capitalize">{impact.stakeholder.impact_level} Impact</span>
            </div>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="px-6 py-4">
        {/* Impact Metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">
              {impact.impact_metrics.relevant_clauses}
            </div>
            <div className="text-xs text-gray-600">Relevant Clauses</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-orange-600">
              {impact.impact_metrics.obligation_count}
            </div>
            <div className="text-xs text-gray-600">Obligations</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-red-600">
              {impact.impact_metrics.requirement_count}
            </div>
            <div className="text-xs text-gray-600">Requirements</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-purple-600">
              {impact.impact_metrics.penalty_count}
            </div>
            <div className="text-xs text-gray-600">Penalties</div>
          </div>
        </div>

        {/* Summary */}
        <div className="bg-gray-50 rounded-lg p-4 mb-4">
          <h4 className="text-sm font-medium text-gray-900 mb-2">Impact Summary</h4>
          <p className="text-sm text-gray-700">{impact.summary}</p>
        </div>

        {/* Recommendations */}
        {impact.recommendations && impact.recommendations.length > 0 && (
          <div className="mb-4">
            <h4 className="text-sm font-medium text-gray-900 mb-2">Recommendations</h4>
            <ul className="space-y-1">
              {impact.recommendations.map((rec, index) => (
                <li key={index} className="text-sm text-gray-700 flex items-start">
                  <span className="text-blue-500 mr-2">•</span>
                  {rec}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex justify-between items-center">
          <button
            onClick={() => setExpanded(!expanded)}
            className="text-sm text-blue-600 hover:text-blue-800 font-medium"
          >
            {expanded ? 'Show Less' : 'Show Details'}
          </button>

          {onViewDetails && (
            <button
              onClick={() => onViewDetails(impact)}
              className="px-4 py-2 bg-blue-600 text-white text-sm rounded-md hover:bg-blue-700 transition-colors"
            >
              View Full Analysis
            </button>
          )}
        </div>

        {/* Expanded Details */}
        {expanded && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <h4 className="text-sm font-medium text-gray-900 mb-3">Detailed Analysis</h4>

            {/* Relevant Clauses Preview */}
            {impact.relevant_clauses && impact.relevant_clauses.length > 0 && (
              <div className="mb-4">
                <h5 className="text-xs font-medium text-gray-700 mb-2">Key Relevant Clauses</h5>
                <div className="space-y-2 max-h-40 overflow-y-auto">
                  {impact.relevant_clauses.slice(0, 5).map((clause, index) => (
                    <div key={index} className="text-xs text-gray-600 bg-gray-50 p-2 rounded">
                      <div className="font-medium mb-1">Clause {clause.clause_number}</div>
                      <div className="line-clamp-2">{clause.content}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Impact Timeline */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <h5 className="text-xs font-medium text-gray-700 mb-2">Short-term Impact</h5>
                <div className="text-xs text-gray-600">
                  Immediate compliance requirements and initial assessments
                </div>
              </div>
              <div>
                <h5 className="text-xs font-medium text-gray-700 mb-2">Long-term Impact</h5>
                <div className="text-xs text-gray-600">
                  Ongoing monitoring and continuous compliance efforts
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
