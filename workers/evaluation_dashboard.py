#!/usr/bin/env python3
"""
Evaluation Dashboard
Generates HTML dashboards for viewing evaluation results
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import statistics

class EvaluationDashboard:
    def __init__(self):
        self.results_dir = Path(__file__).parent / "evaluation_results"
        self.dashboard_dir = Path(__file__).parent / "dashboard"
        self.dashboard_dir.mkdir(exist_ok=True)

    def load_latest_results(self) -> Dict[str, Any]:
        """Load the most recent evaluation results"""
        results = {}

        if not self.results_dir.exists():
            return results

        # Find latest files for each benchmark type
        benchmark_types = ['comparison_precision', 'qa_citation_precision']

        for benchmark_type in benchmark_types:
            files = list(self.results_dir.glob(f"{benchmark_type}_*.json"))
            if files:
                latest_file = max(files, key=lambda f: f.stat().st_mtime)
                with open(latest_file, 'r') as f:
                    results[benchmark_type] = json.load(f)

        return results

    def generate_html_dashboard(self, results: Dict[str, Any]) -> str:
        """Generate HTML dashboard from results"""
        html_parts = []

        # HTML header
        html_parts.append("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Policy Analyzer - Evaluation Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body class="bg-gray-50">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div class="mb-8">
            <h1 class="text-3xl font-bold text-gray-900">AI Policy Analyzer - Evaluation Dashboard</h1>
            <p class="mt-2 text-gray-600">
                Performance metrics and benchmarks for AI regulation analysis system
            </p>
            <p class="text-sm text-gray-500 mt-1">
                Generated: """ + datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC") + """
            </p>
        </div>
""")

        # Overall summary
        html_parts.append(self._generate_summary_section(results))

        # Individual benchmark sections
        for benchmark_name, metrics in results.items():
            html_parts.append(self._generate_benchmark_section(benchmark_name, metrics))

        # Footer
        html_parts.append("""
    </div>
</body>
</html>
""")

        return "\n".join(html_parts)

    def _generate_summary_section(self, results: Dict[str, Any]) -> str:
        """Generate overall summary section"""
        total_samples = sum(metrics.get('total_samples', 0) for metrics in results.values())
        avg_precision = statistics.mean([
            metrics.get('mean_precision', 0) for metrics in results.values()
        ]) if results else 0
        avg_recall = statistics.mean([
            metrics.get('mean_recall', 0) for metrics in results.values()
        ]) if results else 0
        avg_f1 = statistics.mean([
            metrics.get('mean_f1', 0) for metrics in results.values()
        ]) if results else 0

        return f"""
        <div class="bg-white rounded-lg shadow mb-8">
            <div class="px-6 py-4 border-b border-gray-200">
                <h2 class="text-xl font-semibold text-gray-900">Overall Performance Summary</h2>
            </div>
            <div class="p-6">
                <div class="grid grid-cols-1 md:grid-cols-4 gap-6">
                    <div class="text-center">
                        <div class="text-3xl font-bold text-blue-600">{total_samples}</div>
                        <div class="text-sm text-gray-600">Total Samples</div>
                    </div>
                    <div class="text-center">
                        <div class="text-3xl font-bold text-green-600">{avg_precision:.3f}</div>
                        <div class="text-sm text-gray-600">Avg Precision</div>
                    </div>
                    <div class="text-center">
                        <div class="text-3xl font-bold text-purple-600">{avg_recall:.3f}</div>
                        <div class="text-sm text-gray-600">Avg Recall</div>
                    </div>
                    <div class="text-center">
                        <div class="text-3xl font-bold text-orange-600">{avg_f1:.3f}</div>
                        <div class="text-sm text-gray-600">Avg F1-Score</div>
                    </div>
                </div>
            </div>
        </div>
"""

    def _generate_benchmark_section(self, benchmark_name: str, metrics: Dict[str, Any]) -> str:
        """Generate section for individual benchmark"""
        performance_color = {
            'excellent': 'text-green-600',
            'good': 'text-blue-600',
            'acceptable': 'text-yellow-600',
            'needs_improvement': 'text-orange-600',
            'poor': 'text-red-600'
        }.get(metrics.get('performance_grade', 'poor'), 'text-gray-600')

        return f"""
        <div class="bg-white rounded-lg shadow mb-8">
            <div class="px-6 py-4 border-b border-gray-200">
                <h2 class="text-xl font-semibold text-gray-900 capitalize">
                    {benchmark_name.replace('_', ' ')}
                </h2>
                <div class="mt-2 flex items-center space-x-4">
                    <span class="text-sm text-gray-600">
                        Samples: {metrics.get('total_samples', 0)}
                    </span>
                    <span class="text-sm {performance_color}">
                        Grade: {metrics.get('performance_grade', 'unknown').title()}
                    </span>
                </div>
            </div>
            <div class="p-6">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                        <h3 class="text-lg font-medium text-gray-900 mb-4">Performance Metrics</h3>
                        <div class="space-y-3">
                            <div class="flex justify-between">
                                <span class="text-gray-600">Precision:</span>
                                <span class="font-medium">{metrics.get('mean_precision', 0):.3f}</span>
                            </div>
                            <div class="flex justify-between">
                                <span class="text-gray-600">Recall:</span>
                                <span class="font-medium">{metrics.get('mean_recall', 0):.3f}</span>
                            </div>
                            <div class="flex justify-between">
                                <span class="text-gray-600">F1-Score:</span>
                                <span class="font-medium">{metrics.get('mean_f1', 0):.3f}</span>
                            </div>
                            <div class="flex justify-between">
                                <span class="text-gray-600">Accuracy:</span>
                                <span class="font-medium">{metrics.get('mean_accuracy', 0):.3f}</span>
                            </div>
                        </div>
                    </div>
                    <div>
                        <h3 class="text-lg font-medium text-gray-900 mb-4">Confidence Interval (95%)</h3>
                        <div class="text-center py-4">
                            <div class="text-2xl font-bold text-gray-900">
                                [{metrics.get('confidence_interval_95', [0, 0])[0]:.3f},
                                 {metrics.get('confidence_interval_95', [0, 0])[1]:.3f}]
                            </div>
                            <div class="text-sm text-gray-600 mt-1">Precision CI</div>
                        </div>
                    </div>
                </div>

                {self._generate_scores_chart(benchmark_name, metrics)}
            </div>
        </div>
"""

    def _generate_scores_chart(self, benchmark_name: str, metrics: Dict[str, Any]) -> str:
        """Generate chart for individual scores"""
        precision_scores = metrics.get('precision_scores', [])
        recall_scores = metrics.get('recall_scores', [])
        f1_scores = metrics.get('f1_scores', [])

        if not precision_scores:
            return ""

        return f"""
                <div class="mt-6">
                    <h3 class="text-lg font-medium text-gray-900 mb-4">Score Distribution</h3>
                    <div class="h-64">
                        <canvas id="chart-{benchmark_name}"></canvas>
                    </div>
                    <script>
                        const ctx = document.getElementById('chart-{benchmark_name}').getContext('2d');
                        new Chart(ctx, {{
                            type: 'line',
                            data: {{
                                labels: {list(range(len(precision_scores)))},
                                datasets: [
                                    {{
                                        label: 'Precision',
                                        data: {precision_scores},
                                        borderColor: 'rgb(59, 130, 246)',
                                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                                        tension: 0.4
                                    }},
                                    {{
                                        label: 'Recall',
                                        data: {recall_scores},
                                        borderColor: 'rgb(16, 185, 129)',
                                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                                        tension: 0.4
                                    }},
                                    {{
                                        label: 'F1-Score',
                                        data: {f1_scores},
                                        borderColor: 'rgb(245, 158, 11)',
                                        backgroundColor: 'rgba(245, 158, 11, 0.1)',
                                        tension: 0.4
                                    }}
                                ]
                            }},
                            options: {{
                                responsive: true,
                                maintainAspectRatio: false,
                                scales: {{
                                    y: {{
                                        beginAtZero: true,
                                        max: 1
                                    }}
                                }}
                            }}
                        }});
                    </script>
                </div>
"""

    def generate_dashboard(self):
        """Generate and save the dashboard"""
        results = self.load_latest_results()

        if not results:
            print("No evaluation results found. Run evaluations first.")
            return

        html_content = self.generate_html_dashboard(results)

        dashboard_file = self.dashboard_dir / "evaluation_dashboard.html"
        with open(dashboard_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"Dashboard generated: {dashboard_file}")
        print(f"Open in browser: file://{dashboard_file.absolute()}")

    def generate_performance_report(self) -> str:
        """Generate a text-based performance report"""
        results = self.load_latest_results()

        if not results:
            return "No evaluation results available."

        report_lines = []
        report_lines.append("AI Policy Analyzer - Performance Report")
        report_lines.append("=" * 50)
        report_lines.append(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
        report_lines.append("")

        for benchmark_name, metrics in results.items():
            report_lines.append(f"Benchmark: {benchmark_name.replace('_', ' ').title()}")
            report_lines.append("-" * 40)
            report_lines.append(f"Samples: {metrics.get('total_samples', 0)}")
            report_lines.append(f"Mean Precision: {metrics.get('mean_precision', 0):.3f}")
            report_lines.append(f"Mean Recall: {metrics.get('mean_recall', 0):.3f}")
            report_lines.append(f"Mean F1: {metrics.get('mean_f1', 0):.3f}")
            report_lines.append(f"Mean Accuracy: {metrics.get('mean_accuracy', 0):.3f}")
            report_lines.append(f"Performance Grade: {metrics.get('performance_grade', 'unknown').title()}")
            report_lines.append("")

        return "\n".join(report_lines)

if __name__ == "__main__":
    dashboard = EvaluationDashboard()
    dashboard.generate_dashboard()

    # Also print text report
    print("\n" + "="*60)
    print(dashboard.generate_performance_report())
