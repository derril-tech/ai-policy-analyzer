#!/usr/bin/env python3
"""
Comparison Evaluator
Evaluates comparison precision and QA citation accuracy against benchmarks
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
import statistics
import csv

import asyncpg
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ComparisonBenchmark:
    query_id: str
    source_clause_id: str
    target_clause_id: str
    expected_similarity: float
    expected_category: str
    expert_judgment: str
    difficulty_level: str

@dataclass
class QaBenchmark:
    question_id: str
    question: str
    expected_answer_type: str
    required_citations: List[str]
    acceptable_citations: List[str]
    evaluation_criteria: Dict[str, Any]

@dataclass
class EvaluationMetrics:
    timestamp: str
    benchmark_name: str
    total_samples: int
    precision_scores: List[float]
    recall_scores: List[float]
    f1_scores: List[float]
    accuracy_scores: List[float]
    mean_precision: float
    mean_recall: float
    mean_f1: float
    mean_accuracy: float
    confidence_interval_95: Tuple[float, float]
    performance_grade: str

class ComparisonEvaluator:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.benchmarks_file = Path(__file__).parent / "benchmarks" / "comparison_benchmarks.json"
        self.qa_benchmarks_file = Path(__file__).parent / "benchmarks" / "qa_benchmarks.json"
        self.results_dir = Path(__file__).parent / "evaluation_results"

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    def load_comparison_benchmarks(self) -> List[ComparisonBenchmark]:
        """Load comparison benchmarks from file"""
        if not self.benchmarks_file.exists():
            return self._create_default_comparison_benchmarks()

        with open(self.benchmarks_file, 'r') as f:
            data = json.load(f)

        return [
            ComparisonBenchmark(
                query_id=item['query_id'],
                source_clause_id=item['source_clause_id'],
                target_clause_id=item['target_clause_id'],
                expected_similarity=item['expected_similarity'],
                expected_category=item['expected_category'],
                expert_judgment=item['expert_judgment'],
                difficulty_level=item['difficulty_level']
            )
            for item in data
        ]

    def load_qa_benchmarks(self) -> List[QaBenchmark]:
        """Load QA benchmarks from file"""
        if not self.qa_benchmarks_file.exists():
            return self._create_default_qa_benchmarks()

        with open(self.qa_benchmarks_file, 'r') as f:
            data = json.load(f)

        return [
            QaBenchmark(
                question_id=item['question_id'],
                question=item['question'],
                expected_answer_type=item['expected_answer_type'],
                required_citations=item['required_citations'],
                acceptable_citations=item['acceptable_citations'],
                evaluation_criteria=item['evaluation_criteria']
            )
            for item in data
        ]

    def _create_default_comparison_benchmarks(self) -> List[ComparisonBenchmark]:
        """Create default comparison benchmarks for testing"""
        return [
            ComparisonBenchmark(
                query_id="comp_001",
                source_clause_id="clause_eu_transparency",
                target_clause_id="clause_us_transparency",
                expected_similarity=0.75,
                expected_category="similar",
                expert_judgment="Both require transparency but with different scopes",
                difficulty_level="medium"
            ),
            ComparisonBenchmark(
                query_id="comp_002",
                source_clause_id="clause_eu_data_protection",
                target_clause_id="clause_gdpr_data_protection",
                expected_similarity=0.95,
                expected_category="very_similar",
                expert_judgment="Nearly identical data protection requirements",
                difficulty_level="easy"
            ),
            ComparisonBenchmark(
                query_id="comp_003",
                source_clause_id="clause_eu_certification",
                target_clause_id="clause_us_certification",
                expected_similarity=0.45,
                expected_category="somewhat_similar",
                expert_judgment="Different certification approaches",
                difficulty_level="hard"
            )
        ]

    def _create_default_qa_benchmarks(self) -> List[QaBenchmark]:
        """Create default QA benchmarks for testing"""
        return [
            QaBenchmark(
                question_id="qa_001",
                question="What are the transparency requirements for AI systems?",
                expected_answer_type="explanatory",
                required_citations=["transparency_clause_1", "explainability_clause_1"],
                acceptable_citations=["transparency_clause_2", "documentation_clause_1"],
                evaluation_criteria={
                    "requires_citations": True,
                    "min_citations": 2,
                    "should_cover_multiple_jurisdictions": True,
                    "should_be_comprehensive": True
                }
            ),
            QaBenchmark(
                question_id="qa_002",
                question="How do EU and US regulations differ on data protection?",
                expected_answer_type="comparative",
                required_citations=["eu_data_clause", "us_data_clause"],
                acceptable_citations=["gdpr_data_clause"],
                evaluation_criteria={
                    "requires_citations": True,
                    "must_compare_jurisdictions": True,
                    "should_highlight_differences": True,
                    "min_citations": 2
                }
            )
        ]

    async def evaluate_comparison_precision(self, workspace_id: str) -> EvaluationMetrics:
        """Evaluate comparison precision against benchmarks"""
        logger.info("Evaluating comparison precision...")

        benchmarks = self.load_comparison_benchmarks()
        precision_scores = []
        recall_scores = []
        f1_scores = []
        accuracy_scores = []

        async with self.db_pool.acquire() as conn:
            for benchmark in benchmarks:
                # Get actual comparison from database
                comparison = await conn.fetchrow("""
                    SELECT similarity_score, alignment_notes
                    FROM comparisons
                    WHERE workspace_id = $1
                    AND source_clause_id = $2
                    AND target_clause_id = $3
                """, workspace_id, benchmark.source_clause_id, benchmark.target_clause_id)

                if not comparison:
                    logger.warning(f"No comparison found for benchmark {benchmark.query_id}")
                    continue

                actual_similarity = float(comparison['similarity_score'])
                expected_similarity = benchmark.expected_similarity

                # Calculate precision-like metrics
                similarity_diff = abs(actual_similarity - expected_similarity)
                precision_score = max(0, 1 - similarity_diff)  # Perfect if diff is 0

                # Category accuracy
                actual_category = comparison['alignment_notes']['similarity_category']
                expected_category = benchmark.expected_category
                category_accuracy = 1.0 if actual_category == expected_category else 0.0

                precision_scores.append(precision_score)
                accuracy_scores.append(category_accuracy)

                # For recall and F1, we'll use simplified metrics
                recall_scores.append(precision_score)  # Simplified
                f1_scores.append(precision_score)  # Simplified

        if not precision_scores:
            return EvaluationMetrics(
                timestamp=datetime.utcnow().isoformat(),
                benchmark_name="comparison_precision",
                total_samples=0,
                precision_scores=[],
                recall_scores=[],
                f1_scores=[],
                accuracy_scores=[],
                mean_precision=0.0,
                mean_recall=0.0,
                mean_f1=0.0,
                mean_accuracy=0.0,
                confidence_interval_95=(0.0, 0.0),
                performance_grade="insufficient_data"
            )

        mean_precision = statistics.mean(precision_scores)
        mean_accuracy = statistics.mean(accuracy_scores)

        # Calculate confidence interval (simplified)
        if len(precision_scores) > 1:
            stdev = statistics.stdev(precision_scores)
            ci_margin = 1.96 * stdev / (len(precision_scores) ** 0.5)
            confidence_interval = (mean_precision - ci_margin, mean_precision + ci_margin)
        else:
            confidence_interval = (mean_precision, mean_precision)

        # Determine performance grade
        if mean_precision >= 0.9:
            grade = "excellent"
        elif mean_precision >= 0.8:
            grade = "good"
        elif mean_precision >= 0.7:
            grade = "acceptable"
        elif mean_precision >= 0.6:
            grade = "needs_improvement"
        else:
            grade = "poor"

        return EvaluationMetrics(
            timestamp=datetime.utcnow().isoformat(),
            benchmark_name="comparison_precision",
            total_samples=len(precision_scores),
            precision_scores=precision_scores,
            recall_scores=recall_scores,
            f1_scores=f1_scores,
            accuracy_scores=accuracy_scores,
            mean_precision=mean_precision,
            mean_recall=mean_precision,  # Simplified
            mean_f1=mean_precision,  # Simplified
            mean_accuracy=mean_accuracy,
            confidence_interval_95=confidence_interval,
            performance_grade=grade
        )

    async def evaluate_qa_citation_precision(self, workspace_id: str) -> EvaluationMetrics:
        """Evaluate QA citation precision against benchmarks"""
        logger.info("Evaluating QA citation precision...")

        benchmarks = self.load_qa_benchmarks()
        precision_scores = []
        recall_scores = []
        f1_scores = []
        accuracy_scores = []

        async with self.db_pool.acquire() as conn:
            for benchmark in benchmarks:
                # Get QA session for this question
                qa_session = await conn.fetchrow("""
                    SELECT id FROM qa_sessions
                    WHERE workspace_id = $1 AND question = $2
                    ORDER BY created_at DESC
                    LIMIT 1
                """, workspace_id, benchmark.question)

                if not qa_session:
                    logger.warning(f"No QA session found for benchmark {benchmark.question_id}")
                    continue

                # Get citations for this session
                citations = await conn.fetch("""
                    SELECT clause_id FROM citations
                    WHERE answer_id IN (
                        SELECT id FROM answers WHERE qa_session_id = $1
                    )
                """, qa_session['id'])

                actual_citations = [row['clause_id'] for row in citations]

                # Calculate citation precision and recall
                required_found = len(set(actual_citations) & set(benchmark.required_citations))
                acceptable_found = len(set(actual_citations) & set(benchmark.acceptable_citations))

                # Precision: fraction of returned citations that are relevant
                total_returned = len(actual_citations)
                if total_returned > 0:
                    precision = (required_found + acceptable_found) / total_returned
                else:
                    precision = 0.0

                # Recall: fraction of relevant citations that were returned
                total_relevant = len(benchmark.required_citations) + len(benchmark.acceptable_citations)
                if total_relevant > 0:
                    recall = (required_found + acceptable_found) / total_relevant
                else:
                    recall = 0.0

                # F1 score
                if precision + recall > 0:
                    f1 = 2 * (precision * recall) / (precision + recall)
                else:
                    f1 = 0.0

                # Accuracy: whether all required citations were found
                accuracy = 1.0 if required_found == len(benchmark.required_citations) else 0.0

                precision_scores.append(precision)
                recall_scores.append(recall)
                f1_scores.append(f1)
                accuracy_scores.append(accuracy)

        if not precision_scores:
            return EvaluationMetrics(
                timestamp=datetime.utcnow().isoformat(),
                benchmark_name="qa_citation_precision",
                total_samples=0,
                precision_scores=[],
                recall_scores=[],
                f1_scores=[],
                accuracy_scores=[],
                mean_precision=0.0,
                mean_recall=0.0,
                mean_f1=0.0,
                mean_accuracy=0.0,
                confidence_interval_95=(0.0, 0.0),
                performance_grade="insufficient_data"
            )

        mean_precision = statistics.mean(precision_scores)
        mean_recall = statistics.mean(recall_scores)
        mean_f1 = statistics.mean(f1_scores)
        mean_accuracy = statistics.mean(accuracy_scores)

        # Calculate confidence interval
        if len(precision_scores) > 1:
            stdev = statistics.stdev(precision_scores)
            ci_margin = 1.96 * stdev / (len(precision_scores) ** 0.5)
            confidence_interval = (mean_precision - ci_margin, mean_precision + ci_margin)
        else:
            confidence_interval = (mean_precision, mean_precision)

        # Determine performance grade
        avg_score = (mean_precision + mean_recall + mean_f1) / 3
        if avg_score >= 0.9:
            grade = "excellent"
        elif avg_score >= 0.8:
            grade = "good"
        elif avg_score >= 0.7:
            grade = "acceptable"
        elif avg_score >= 0.6:
            grade = "needs_improvement"
        else:
            grade = "poor"

        return EvaluationMetrics(
            timestamp=datetime.utcnow().isoformat(),
            benchmark_name="qa_citation_precision",
            total_samples=len(precision_scores),
            precision_scores=precision_scores,
            recall_scores=recall_scores,
            f1_scores=f1_scores,
            accuracy_scores=accuracy_scores,
            mean_precision=mean_precision,
            mean_recall=mean_recall,
            mean_f1=mean_f1,
            mean_accuracy=mean_accuracy,
            confidence_interval_95=confidence_interval,
            performance_grade=grade
        )

    async def run_full_evaluation(self, workspace_id: str) -> Dict[str, EvaluationMetrics]:
        """Run full evaluation suite"""
        logger.info("Running full evaluation suite...")

        results = {}

        # Evaluate comparison precision
        try:
            comparison_metrics = await self.evaluate_comparison_precision(workspace_id)
            results['comparison_precision'] = comparison_metrics
        except Exception as e:
            logger.error(f"Failed to evaluate comparison precision: {e}")

        # Evaluate QA citation precision
        try:
            qa_metrics = await self.evaluate_qa_citation_precision(workspace_id)
            results['qa_citation_precision'] = qa_metrics
        except Exception as e:
            logger.error(f"Failed to evaluate QA citation precision: {e}")

        # Save results
        await self.save_evaluation_results(results)

        return results

    async def save_evaluation_results(self, results: Dict[str, EvaluationMetrics]):
        """Save evaluation results to files"""
        self.results_dir.mkdir(exist_ok=True)

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        for benchmark_name, metrics in results.items():
            filename = f"{benchmark_name}_{timestamp}.json"
            filepath = self.results_dir / filename

            with open(filepath, 'w') as f:
                json.dump(asdict(metrics), f, indent=2, default=str)

            logger.info(f"Saved {benchmark_name} results to {filepath}")

    async def generate_evaluation_report(self, results: Dict[str, EvaluationMetrics]) -> str:
        """Generate a human-readable evaluation report"""
        report_lines = []
        report_lines.append("# AI Policy Analyzer - Evaluation Report")
        report_lines.append(f"Generated: {datetime.utcnow().isoformat()}")
        report_lines.append("")

        for benchmark_name, metrics in results.items():
            report_lines.append(f"## {benchmark_name.replace('_', ' ').title()}")
            report_lines.append("")
            report_lines.append(f"- **Samples:** {metrics.total_samples}")
            report_lines.append(f"- **Mean Precision:** {metrics.mean_precision:.3f}")
            report_lines.append(f"- **Mean Recall:** {metrics.mean_recall:.3f}")
            report_lines.append(f"- **Mean F1:** {metrics.mean_f1:.3f}")
            report_lines.append(f"- **Mean Accuracy:** {metrics.mean_accuracy:.3f}")
            report_lines.append(f"- **Performance Grade:** {metrics.performance_grade.title()}")
            report_lines.append(f"- **95% CI:** [{metrics.confidence_interval_95[0]:.3f}, {metrics.confidence_interval_95[1]:.3f}]")
            report_lines.append("")

        return "\n".join(report_lines)

    async def run(self):
        """Main evaluation runner"""
        await self.init_db()

        workspace_id = os.getenv("WORKSPACE_ID", "00000000-0000-0000-0000-000000000000")

        # Run evaluations
        results = await self.run_full_evaluation(workspace_id)

        # Generate and print report
        report = await self.generate_evaluation_report(results)
        print(report)

        # Save report
        self.results_dir.mkdir(exist_ok=True)
        report_file = self.results_dir / f"evaluation_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.md"
        with open(report_file, 'w') as f:
            f.write(report)

        logger.info(f"Evaluation complete. Report saved to {report_file}")

if __name__ == "__main__":
    evaluator = ComparisonEvaluator()

    async def main():
        try:
            await evaluator.run()
        except KeyboardInterrupt:
            logger.info("Evaluation interrupted")
        finally:
            if evaluator.db_pool:
                await evaluator.db_pool.close()

    asyncio.run(main())
