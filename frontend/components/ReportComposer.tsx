'use client';

import React, { useState, useEffect } from 'react';
import { ExportType, ExportFormat } from '@/lib/types';
import { regulationsApi, comparisonsApi } from '@/lib/api';
import { Regulation, Comparison } from '@/lib/types';
import DisclaimerBanner from './DisclaimerBanner';
import {
  DocumentTextIcon,
  ChartBarIcon,
  CloudArrowDownIcon,
  Cog6ToothIcon,
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon
} from '@heroicons/react/24/outline';

interface ReportComposerProps {
  workspaceId: string;
  onReportGenerated?: (reportData: any) => void;
  className?: string;
}

interface ReportConfig {
  type: ExportType;
  format: ExportFormat;
  regulationIds: string[];
  comparisonIds: string[];
  options: {
    includeMetadata: boolean;
    includeCitations: boolean;
    customTitle?: string;
    dateRange?: {
      start: string;
      end: string;
    };
  };
}

interface ExportStatus {
  id: string;
  status: 'processing' | 'completed' | 'failed';
  downloadUrl?: string;
  filename?: string;
  error?: string;
}

export default function ReportComposer({
  workspaceId,
  onReportGenerated,
  className = ''
}: ReportComposerProps) {
  const [config, setConfig] = useState<ReportConfig>({
    type: ExportType.COMPLIANCE,
    format: ExportFormat.PDF,
    regulationIds: [],
    comparisonIds: [],
    options: {
      includeMetadata: true,
      includeCitations: true,
    }
  });

  const [availableRegulations, setAvailableRegulations] = useState<Regulation[]>([]);
  const [availableComparisons, setAvailableComparisons] = useState<Comparison[]>([]);
  const [loading, setLoading] = useState(false);
  const [exportStatus, setExportStatus] = useState<ExportStatus | null>(null);
  const [activeTab, setActiveTab] = useState<'config' | 'preview' | 'history'>('config');

  useEffect(() => {
    loadAvailableData();
  }, [workspaceId]);

  const loadAvailableData = async () => {
    try {
      setLoading(true);
      const [regulationsData, comparisonsData] = await Promise.all([
        regulationsApi.getRegulations({ workspace_id: workspaceId }),
        comparisonsApi.getComparisons(workspaceId)
      ]);

      setAvailableRegulations(regulationsData);
      setAvailableComparisons(comparisonsData);
    } catch (error) {
      console.error('Failed to load available data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleConfigChange = (field: keyof ReportConfig, value: any) => {
    setConfig(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleOptionChange = (option: keyof ReportConfig['options'], value: any) => {
    setConfig(prev => ({
      ...prev,
      options: {
        ...prev.options,
        [option]: value
      }
    }));
  };

  const handleRegulationToggle = (regulationId: string) => {
    setConfig(prev => ({
      ...prev,
      regulationIds: prev.regulationIds.includes(regulationId)
        ? prev.regulationIds.filter(id => id !== regulationId)
        : [...prev.regulationIds, regulationId]
    }));
  };

  const handleComparisonToggle = (comparisonId: string) => {
    setConfig(prev => ({
      ...prev,
      comparisonIds: prev.comparisonIds.includes(comparisonId)
        ? prev.comparisonIds.filter(id => id !== comparisonId)
        : [...prev.comparisonIds, comparisonId]
    }));
  };

  const generateReport = async () => {
    try {
      setLoading(true);
      setExportStatus({ id: 'temp', status: 'processing' });

      // Call the export API
      const response = await fetch('/api/v1/exports/report', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          workspace_id: workspaceId,
          type: config.type,
          format: config.format,
          regulation_ids: config.regulationIds,
          comparison_ids: config.comparisonIds,
          options: config.options
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to generate report');
      }

      const result = await response.json();

      setExportStatus({
        id: result.request_id,
        status: 'processing',
      });

      // Start polling for status
      pollExportStatus(result.request_id);

      onReportGenerated?.(result);
    } catch (error) {
      console.error('Failed to generate report:', error);
      setExportStatus({
        id: 'error',
        status: 'failed',
        error: error instanceof Error ? error.message : 'Unknown error'
      });
    } finally {
      setLoading(false);
    }
  };

  const pollExportStatus = async (requestId: string) => {
    const pollInterval = setInterval(async () => {
      try {
        const response = await fetch(`/api/v1/exports/status/${requestId}`);
        if (response.ok) {
          const status = await response.json();
          setExportStatus(status);

          if (status.status === 'completed' || status.status === 'failed') {
            clearInterval(pollInterval);
          }
        }
      } catch (error) {
        console.error('Failed to poll export status:', error);
        clearInterval(pollInterval);
      }
    }, 2000); // Poll every 2 seconds

    // Stop polling after 5 minutes
    setTimeout(() => {
      clearInterval(pollInterval);
      if (exportStatus?.status === 'processing') {
        setExportStatus(prev => prev ? { ...prev, status: 'failed', error: 'Export timed out' } : null);
      }
    }, 300000);
  };

  const getReportTypeIcon = (type: ExportType) => {
    switch (type) {
      case ExportType.COMPLIANCE:
        return <DocumentTextIcon className="w-5 h-5" />;
      case ExportType.COMPARISON:
        return <ChartBarIcon className="w-5 h-5" />;
      case ExportType.BUNDLE:
        return <CloudArrowDownIcon className="w-5 h-5" />;
      default:
        return <DocumentTextIcon className="w-5 h-5" />;
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircleIcon className="w-5 h-5 text-green-500" />;
      case 'failed':
        return <XCircleIcon className="w-5 h-5 text-red-500" />;
      case 'processing':
        return <ClockIcon className="w-5 h-5 text-blue-500 animate-spin" />;
      default:
        return <ClockIcon className="w-5 h-5 text-gray-400" />;
    }
  };

  const renderConfigTab = () => (
    <div className="space-y-6">
      {/* Report Type */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-3">
          Report Type
        </label>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {Object.values(ExportType).map((type) => (
            <button
              key={type}
              onClick={() => handleConfigChange('type', type)}
              className={`p-4 border rounded-lg text-left hover:bg-gray-50 transition-colors ${
                config.type === type ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
              }`}
            >
              <div className="flex items-center mb-2">
                {getReportTypeIcon(type)}
                <span className="ml-2 font-medium capitalize">{type}</span>
              </div>
              <p className="text-sm text-gray-600">
                {type === ExportType.COMPLIANCE && 'Compliance requirements and obligations'}
                {type === ExportType.COMPARISON && 'Compare clauses across jurisdictions'}
                {type === ExportType.BUNDLE && 'Complete regulation data bundle'}
              </p>
            </button>
          ))}
        </div>
      </div>

      {/* Export Format */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-3">
          Export Format
        </label>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {Object.values(ExportFormat).map((format) => (
            <button
              key={format}
              onClick={() => handleConfigChange('format', format)}
              className={`p-3 border rounded-lg text-center hover:bg-gray-50 transition-colors ${
                config.format === format ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
              }`}
            >
              <span className="font-medium uppercase">{format}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Data Selection */}
      {(config.type === ExportType.COMPLIANCE || config.type === ExportType.BUNDLE) && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Select Regulations ({config.regulationIds.length} selected)
          </label>
          <div className="max-h-60 overflow-y-auto border border-gray-200 rounded-lg">
            {availableRegulations.map((regulation) => (
              <label key={regulation.id} className="flex items-center p-3 hover:bg-gray-50">
                <input
                  type="checkbox"
                  checked={config.regulationIds.includes(regulation.id)}
                  onChange={() => handleRegulationToggle(regulation.id)}
                  className="mr-3"
                />
                <div className="flex-1">
                  <div className="font-medium">{regulation.title}</div>
                  <div className="text-sm text-gray-600">
                    {regulation.jurisdiction} • {regulation.status}
                  </div>
                </div>
              </label>
            ))}
          </div>
          <div className="mt-2 flex gap-2">
            <button
              onClick={() => setConfig(prev => ({ ...prev, regulationIds: availableRegulations.map(r => r.id) }))}
              className="text-sm text-blue-600 hover:text-blue-800"
            >
              Select All
            </button>
            <button
              onClick={() => setConfig(prev => ({ ...prev, regulationIds: [] }))}
              className="text-sm text-gray-600 hover:text-gray-800"
            >
              Clear All
            </button>
          </div>
        </div>
      )}

      {config.type === ExportType.COMPARISON && (
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Select Comparisons ({config.comparisonIds.length} selected)
          </label>
          <div className="max-h-60 overflow-y-auto border border-gray-200 rounded-lg">
            {availableComparisons.map((comparison) => (
              <label key={comparison.id} className="flex items-center p-3 hover:bg-gray-50">
                <input
                  type="checkbox"
                  checked={config.comparisonIds.includes(comparison.id)}
                  onChange={() => handleComparisonToggle(comparison.id)}
                  className="mr-3"
                />
                <span className="text-sm">
                  Comparison {comparison.id.slice(-8)} • {(comparison.similarity_score * 100).toFixed(1)}% similar
                </span>
              </label>
            ))}
          </div>
        </div>
      )}

      {/* Options */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-3">
          Options
        </label>
        <div className="space-y-3">
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={config.options.includeMetadata}
              onChange={(e) => handleOptionChange('includeMetadata', e.target.checked)}
              className="mr-3"
            />
            <span className="text-sm">Include metadata</span>
          </label>
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={config.options.includeCitations}
              onChange={(e) => handleOptionChange('includeCitations', e.target.checked)}
              className="mr-3"
            />
            <span className="text-sm">Include citations</span>
          </label>
          <div>
            <label className="block text-sm text-gray-600 mb-1">Custom Title (optional)</label>
            <input
              type="text"
              value={config.options.customTitle || ''}
              onChange={(e) => handleOptionChange('customTitle', e.target.value)}
              placeholder="Enter custom report title"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>
        </div>
      </div>
    </div>
  );

  const renderPreviewTab = () => (
    <div className="space-y-6">
      <div className="bg-gray-50 p-6 rounded-lg">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Report Preview</h3>

        <div className="space-y-3">
          <div className="flex justify-between">
            <span className="text-gray-600">Type:</span>
            <span className="font-medium capitalize">{config.type}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">Format:</span>
            <span className="font-medium uppercase">{config.format}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">Items Selected:</span>
            <span className="font-medium">
              {config.regulationIds.length + config.comparisonIds.length}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-600">Estimated Size:</span>
            <span className="font-medium">
              ~{(config.regulationIds.length + config.comparisonIds.length) * 50}KB
            </span>
          </div>
        </div>
      </div>

      {/* Generate Button */}
      <div className="flex justify-center">
        <button
          onClick={generateReport}
          disabled={loading || (config.regulationIds.length === 0 && config.comparisonIds.length === 0)}
          className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center"
        >
          {loading ? (
            <>
              <ClockIcon className="w-5 h-5 mr-2 animate-spin" />
              Generating...
            </>
          ) : (
            <>
              <CloudArrowDownIcon className="w-5 h-5 mr-2" />
              Generate Report
            </>
          )}
        </button>
      </div>

      {/* Export Status */}
      {exportStatus && (
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center">
              {getStatusIcon(exportStatus.status)}
              <span className="ml-2 font-medium">
                {exportStatus.status === 'processing' && 'Generating report...'}
                {exportStatus.status === 'completed' && 'Report ready!'}
                {exportStatus.status === 'failed' && 'Report generation failed'}
              </span>
            </div>

            {exportStatus.status === 'completed' && exportStatus.downloadUrl && (
              <a
                href={exportStatus.downloadUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700"
              >
                Download
              </a>
            )}
          </div>

          {exportStatus.error && (
            <p className="mt-2 text-sm text-red-600">{exportStatus.error}</p>
          )}

          {exportStatus.filename && (
            <p className="mt-1 text-sm text-gray-600">File: {exportStatus.filename}</p>
          )}
        </div>
      )}
    </div>
  );

  return (
    <div className={`bg-white rounded-lg shadow ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold text-gray-900 flex items-center">
            <Cog6ToothIcon className="w-6 h-6 mr-2" />
            Report Composer
          </h2>
        </div>
        <p className="mt-1 text-sm text-gray-600">
          Configure and generate custom reports from your regulation data
        </p>

        {/* Disclaimer for exports */}
        <div className="mt-3">
          <DisclaimerBanner variant="inline" className="text-xs" />
        </div>
      </div>

      {/* Tabs */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex space-x-4">
          {[
            { id: 'config', label: 'Configuration' },
            { id: 'preview', label: 'Preview & Generate' },
            { id: 'history', label: 'Export History' }
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-4 py-2 text-sm font-medium rounded-md ${
                activeTab === tab.id
                  ? 'bg-blue-100 text-blue-700'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="p-6">
        {activeTab === 'config' && renderConfigTab()}
        {activeTab === 'preview' && renderPreviewTab()}
        {activeTab === 'history' && (
          <div className="text-center py-12">
            <DocumentTextIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">Export History</h3>
            <p className="text-gray-600">Export history will be displayed here</p>
          </div>
        )}
      </div>
    </div>
  );
}
