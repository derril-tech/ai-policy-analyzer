'use client';

import React, { useState } from 'react';
import ReportComposer from '@/components/ReportComposer';

export default function ReportsPage() {
  const [workspaceId] = useState('ws-demo'); // Demo workspace ID

  const handleReportGenerated = (reportData: any) => {
    console.log('Report generated:', reportData);
    // Could show a notification or update the UI
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Reports & Exports</h1>
        <p className="mt-2 text-gray-600">
          Generate custom reports and export your regulation data in various formats
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
        {/* Main Report Composer */}
        <div className="lg:col-span-3">
          <ReportComposer
            workspaceId={workspaceId}
            onReportGenerated={handleReportGenerated}
          />
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Quick Actions */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Actions</h3>

            <div className="space-y-3">
              <button className="w-full px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 text-left">
                Generate Compliance Report
              </button>

              <button className="w-full px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 text-left">
                Export All Regulations (JSON)
              </button>

              <button className="w-full px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 text-left">
                Create Comparison Report
              </button>
            </div>
          </div>

          {/* Report Types */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Report Types</h3>

            <div className="space-y-4">
              <div className="p-4 border border-gray-200 rounded-lg">
                <h4 className="font-medium text-gray-900">Compliance Report</h4>
                <p className="text-sm text-gray-600 mt-1">
                  Generate reports on compliance requirements and obligations across selected regulations.
                </p>
              </div>

              <div className="p-4 border border-gray-200 rounded-lg">
                <h4 className="font-medium text-gray-900">Comparison Report</h4>
                <p className="text-sm text-gray-600 mt-1">
                  Compare clauses and requirements between different jurisdictions or regulations.
                </p>
              </div>

              <div className="p-4 border border-gray-200 rounded-lg">
                <h4 className="font-medium text-gray-900">Data Bundle</h4>
                <p className="text-sm text-gray-600 mt-1">
                  Export complete regulation data including clauses, metadata, and comparisons.
                </p>
              </div>
            </div>
          </div>

          {/* Export Formats */}
          <div className="bg-white rounded-lg shadow p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Export Formats</h3>

            <div className="space-y-3">
              <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
                <div>
                  <div className="font-medium text-gray-900">PDF</div>
                  <div className="text-sm text-gray-600">Formatted reports</div>
                </div>
                <span className="text-green-600 text-sm">✓ Recommended</span>
              </div>

              <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
                <div>
                  <div className="font-medium text-gray-900">DOCX</div>
                  <div className="text-sm text-gray-600">Editable documents</div>
                </div>
                <span className="text-green-600 text-sm">✓ Recommended</span>
              </div>

              <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
                <div>
                  <div className="font-medium text-gray-900">CSV</div>
                  <div className="text-sm text-gray-600">Spreadsheet data</div>
                </div>
                <span className="text-blue-600 text-sm">Good for data</span>
              </div>

              <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
                <div>
                  <div className="font-medium text-gray-900">JSON</div>
                  <div className="text-sm text-gray-600">Complete data export</div>
                </div>
                <span className="text-purple-600 text-sm">Full fidelity</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
