#!/usr/bin/env python3
"""
Evaluation Script
Standalone script to run retrieval evaluation and generate reports
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
import argparse

# Add the workers directory to the path so we can import the evaluation worker
sys.path.append(str(Path(__file__).parent))

from evaluation_worker import EvaluationWorker, RetrievalMetrics

class EvaluationScript:
    def __init__(self):
        self.worker = EvaluationWorker()

    async def run_evaluation(self, workspace_id: str, output_file: str = None) -> RetrievalMetrics:
        """Run evaluation and optionally save results"""
        await self.worker.init_db()

        print(f"Running evaluation for workspace: {workspace_id}")
        metrics = await self.worker.run_evaluation(workspace_id)

        # Print results
        print("\n" + "="*50)
        print("EVALUATION RESULTS")
        print("="*50)
        print(f"Queries evaluated: {metrics.query_count}")
        print(".3f")
        print(".3f")
        print(".3f")
        print(".3f")

        print("\nPrecision@K:")
        for k, precision in metrics.precision_at_k.items():
            print(f"  P@{k}: {precision:.3f}")

        print("\nRecall@K:")
        for k, recall in metrics.recall_at_k.items():
            print(f"  R@{k}: {recall:.3f}")

        # Save results if output file specified
        if output_file:
            result_data = {
                "timestamp": metrics.timestamp,
                "metrics": {
                    "query_count": metrics.query_count,
                    "avg_precision": metrics.avg_precision,
                    "avg_recall": metrics.avg_recall,
                    "avg_f1": metrics.avg_f1,
                    "avg_mrr": metrics.avg_mrr,
                    "precision_at_k": metrics.precision_at_k,
                    "recall_at_k": metrics.recall_at_k,
                }
            }

            with open(output_file, 'w') as f:
                json.dump(result_data, f, indent=2)

            print(f"\nResults saved to: {output_file}")

        return metrics

    async def generate_report(self, workspace_id: str, report_file: str):
        """Generate a detailed evaluation report"""
        await self.worker.init_db()

        # Get recent evaluation metrics from database
        async with self.worker.db_pool.acquire() as conn:
            # Get latest metrics
            metrics_row = await conn.fetchrow("""
                SELECT * FROM evaluation_metrics
                ORDER BY created_at DESC
                LIMIT 1
            """)

            # Get recent evaluation results
            results = await conn.fetch("""
                SELECT * FROM evaluation_results
                ORDER BY created_at DESC
                LIMIT 20
            """)

        if not metrics_row:
            print("No evaluation metrics found. Run evaluation first.")
            return

        # Generate report
        report = {
            "title": "AI Policy Analyzer - Retrieval Evaluation Report",
            "generated_at": datetime.utcnow().isoformat(),
            "workspace_id": workspace_id,
            "summary": {
                "query_count": metrics_row['query_count'],
                "avg_precision": float(metrics_row['avg_precision']),
                "avg_recall": float(metrics_row['avg_recall']),
                "avg_f1": float(metrics_row['avg_f1']),
                "avg_mrr": float(metrics_row['avg_mrr']),
            },
            "precision_at_k": metrics_row['precision_at_k'],
            "recall_at_k": metrics_row['recall_at_k'],
            "query_results": [
                {
                    "query": row['query'],
                    "precision": float(row['precision']),
                    "recall": float(row['recall']),
                    "f1_score": float(row['f1_score']),
                    "mrr": float(row['mean_reciprocal_rank']),
                }
                for row in results
            ],
            "recommendations": self._generate_recommendations(metrics_row)
        }

        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"Report generated: {report_file}")

    def _generate_recommendations(self, metrics_row) -> List[str]:
        """Generate recommendations based on evaluation results"""
        recommendations = []

        avg_precision = float(metrics_row['avg_precision'])
        avg_recall = float(metrics_row['avg_recall'])
        avg_f1 = float(metrics_row['avg_f1'])

        if avg_precision < 0.7:
            recommendations.append("Consider improving precision by refining the retrieval algorithm or adjusting similarity thresholds")

        if avg_recall < 0.7:
            recommendations.append("Consider improving recall by expanding the search scope or using additional retrieval methods")

        if avg_f1 < 0.7:
            recommendations.append("Overall retrieval performance could be improved. Consider hybrid approaches combining multiple retrieval strategies")

        precision_at_5 = metrics_row['precision_at_k'].get('5', 0)
        if precision_at_5 < 0.8:
            recommendations.append("Top-5 precision is below optimal. Consider reranking strategies to improve result quality")

        if not recommendations:
            recommendations.append("Retrieval performance is good. Continue monitoring and consider fine-tuning for specific use cases")

        return recommendations

    async def cleanup(self):
        """Clean up resources"""
        if self.worker.db_pool:
            await self.worker.db_pool.close()

def main():
    parser = argparse.ArgumentParser(description="AI Policy Analyzer - Retrieval Evaluation")
    parser.add_argument("--workspace-id", required=True, help="Workspace ID to evaluate")
    parser.add_argument("--output", help="Output file for evaluation results")
    parser.add_argument("--report", help="Generate detailed report")
    parser.add_argument("--run", action="store_true", help="Run evaluation")

    args = parser.parse_args()

    script = EvaluationScript()

    async def run():
        try:
            if args.run:
                await script.run_evaluation(args.workspace_id, args.output)

            if args.report:
                await script.generate_report(args.workspace_id, args.report)

            if not args.run and not args.report:
                parser.print_help()

        finally:
            await script.cleanup()

    asyncio.run(run())

if __name__ == "__main__":
    main()
