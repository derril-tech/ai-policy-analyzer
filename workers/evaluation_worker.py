#!/usr/bin/env python3
"""
Evaluation Worker
Evaluates retrieval performance using recall@k and precision metrics
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
import statistics

import asyncpg
import nats
import logging
from dataclasses import dataclass, asdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class EvaluationResult:
    query: str
    retrieved_clauses: List[str]
    relevant_clauses: List[str]
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1_score: float
    mean_reciprocal_rank: float
    timestamp: str

@dataclass
class RetrievalMetrics:
    query_count: int
    avg_precision: float
    avg_recall: float
    avg_f1: float
    avg_mrr: float
    precision_at_k: Dict[int, float]
    recall_at_k: Dict[int, float]
    timestamp: str

class EvaluationWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.ground_truth = self._load_ground_truth()
        self.test_queries = self._load_test_queries()

    def _load_ground_truth(self) -> Dict[str, List[str]]:
        """Load ground truth relevance judgments"""
        # This would typically be loaded from a file or database
        # For now, we'll use a sample ground truth
        return {
            "data protection requirements": ["clause_001", "clause_002", "clause_003"],
            "transparency obligations": ["clause_004", "clause_005"],
            "risk assessment framework": ["clause_006", "clause_007", "clause_008"],
            "accountability measures": ["clause_009", "clause_010"],
            "fairness considerations": ["clause_011", "clause_012"],
        }

    def _load_test_queries(self) -> List[str]:
        """Load test queries for evaluation"""
        return [
            "data protection requirements",
            "transparency obligations",
            "risk assessment framework",
            "accountability measures",
            "fairness considerations",
            "international cooperation",
            "certification processes",
            "oversight mechanisms",
            "enforcement actions",
            "compliance monitoring",
        ]

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

    async def retrieve_clauses(self, query: str, workspace_id: str, top_k: int = 20) -> List[str]:
        """Retrieve clauses for a query (similar to RAG worker)"""
        async with self.db_pool.acquire() as conn:
            # Get sample embedding for query
            sample_embedding = await conn.fetchval("""
                SELECT embedding FROM clauses
                WHERE embedding IS NOT NULL
                LIMIT 1
            """)

            if not sample_embedding:
                return []

            # Generate query embedding (simplified - would use OpenAI in real implementation)
            # For evaluation, we'll use a mock embedding
            query_embedding = [0.1] * 1536  # Mock 1536-dimensional embedding

            # Perform hybrid search
            results = await conn.fetch("""
                SELECT c.id
                FROM clauses c
                JOIN regulations r ON c.regulation_id = r.id
                WHERE r.workspace_id = $1
                ORDER BY random()  -- Random ordering for evaluation simulation
                LIMIT $2
            """, workspace_id, top_k)

            return [row['id'] for row in results]

    def calculate_metrics(self, retrieved: List[str], relevant: List[str], k: int = None) -> Dict[str, Any]:
        """Calculate precision, recall, and other metrics"""
        if k:
            retrieved = retrieved[:k]

        retrieved_set = set(retrieved)
        relevant_set = set(relevant)

        true_positives = len(retrieved_set & relevant_set)
        false_positives = len(retrieved_set - relevant_set)
        false_negatives = len(relevant_set - retrieved_set)

        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

        # Calculate Mean Reciprocal Rank (MRR)
        mrr = 0
        for i, clause_id in enumerate(retrieved):
            if clause_id in relevant_set:
                mrr = 1 / (i + 1)
                break

        return {
            "true_positives": true_positives,
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "precision": precision,
            "recall": recall,
            "f1_score": f1_score,
            "mean_reciprocal_rank": mrr,
        }

    async def evaluate_query(self, query: str, workspace_id: str) -> EvaluationResult:
        """Evaluate a single query"""
        logger.info(f"Evaluating query: {query}")

        # Get relevant clauses from ground truth
        relevant_clauses = self.ground_truth.get(query, [])

        # Retrieve clauses using our system
        retrieved_clauses = await self.retrieve_clauses(query, workspace_id, top_k=20)

        # Calculate metrics
        metrics = self.calculate_metrics(retrieved_clauses, relevant_clauses)

        result = EvaluationResult(
            query=query,
            retrieved_clauses=retrieved_clauses,
            relevant_clauses=relevant_clauses,
            true_positives=metrics["true_positives"],
            false_positives=metrics["false_positives"],
            false_negatives=metrics["false_negatives"],
            precision=metrics["precision"],
            recall=metrics["recall"],
            f1_score=metrics["f1_score"],
            mean_reciprocal_rank=metrics["mean_reciprocal_rank"],
            timestamp=datetime.utcnow().isoformat()
        )

        return result

    async def evaluate_at_k(self, query: str, workspace_id: str, k_values: List[int]) -> Dict[int, Dict[str, Any]]:
        """Evaluate query at different k values"""
        relevant_clauses = self.ground_truth.get(query, [])
        retrieved_clauses = await self.retrieve_clauses(query, workspace_id, top_k=max(k_values))

        results = {}
        for k in k_values:
            metrics = self.calculate_metrics(retrieved_clauses, relevant_clauses, k=k)
            results[k] = metrics

        return results

    async def run_evaluation(self, workspace_id: str) -> RetrievalMetrics:
        """Run full evaluation suite"""
        logger.info("Starting retrieval evaluation...")

        all_results = []
        k_values = [1, 3, 5, 10, 20]

        # Evaluate each query
        for query in self.test_queries:
            if query in self.ground_truth:
                result = await self.evaluate_query(query, workspace_id)
                all_results.append(result)

        if not all_results:
            logger.warning("No queries could be evaluated")
            return RetrievalMetrics(
                query_count=0,
                avg_precision=0,
                avg_recall=0,
                avg_f1=0,
                avg_mrr=0,
                precision_at_k={},
                recall_at_k={},
                timestamp=datetime.utcnow().isoformat()
            )

        # Calculate aggregate metrics
        avg_precision = statistics.mean(r.precision for r in all_results)
        avg_recall = statistics.mean(r.recall for r in all_results)
        avg_f1 = statistics.mean(r.f1_score for r in all_results)
        avg_mrr = statistics.mean(r.mean_reciprocal_rank for r in all_results)

        # Calculate precision/recall at k
        precision_at_k = {}
        recall_at_k = {}

        for k in k_values:
            k_results = []
            for query in self.test_queries:
                if query in self.ground_truth:
                    k_metrics = await self.evaluate_at_k(query, workspace_id, [k])
                    k_results.append(k_metrics[k])

            if k_results:
                precision_at_k[k] = statistics.mean(r['precision'] for r in k_results)
                recall_at_k[k] = statistics.mean(r['recall'] for r in k_results)

        metrics = RetrievalMetrics(
            query_count=len(all_results),
            avg_precision=avg_precision,
            avg_recall=avg_recall,
            avg_f1=avg_f1,
            avg_mrr=avg_mrr,
            precision_at_k=precision_at_k,
            recall_at_k=recall_at_k,
            timestamp=datetime.utcnow().isoformat()
        )

        # Store results
        await self.store_evaluation_results(all_results, metrics)

        logger.info(f"Evaluation completed: {len(all_results)} queries evaluated")
        return metrics

    async def store_evaluation_results(self, results: List[EvaluationResult], metrics: RetrievalMetrics):
        """Store evaluation results in database"""
        async with self.db_pool.acquire() as conn:
            # Store aggregate metrics
            await conn.execute("""
                INSERT INTO evaluation_metrics (
                    query_count, avg_precision, avg_recall, avg_f1, avg_mrr,
                    precision_at_k, recall_at_k, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            """,
                metrics.query_count,
                metrics.avg_precision,
                metrics.avg_recall,
                metrics.avg_f1,
                metrics.avg_mrr,
                json.dumps(metrics.precision_at_k),
                json.dumps(metrics.recall_at_k),
                datetime.utcnow()
            )

            # Store individual query results
            for result in results:
                await conn.execute("""
                    INSERT INTO evaluation_results (
                        query, retrieved_clauses, relevant_clauses,
                        true_positives, false_positives, false_negatives,
                        precision, recall, f1_score, mean_reciprocal_rank, created_at
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """,
                    result.query,
                    result.retrieved_clauses,
                    result.relevant_clauses,
                    result.true_positives,
                    result.false_positives,
                    result.false_negatives,
                    result.precision,
                    result.recall,
                    result.f1_score,
                    result.mean_reciprocal_rank,
                    datetime.utcnow()
                )

    async def handle_message(self, msg):
        """Handle incoming NATS messages"""
        try:
            data = json.loads(msg.data.decode())
            workspace_id = data.get('workspace_id')

            if workspace_id:
                metrics = await self.run_evaluation(workspace_id)

                # Publish results
                if self.nats_client:
                    await self.nats_client.publish(
                        "evaluation.complete",
                        json.dumps({
                            "workspace_id": workspace_id,
                            "metrics": asdict(metrics),
                        }).encode()
                    )

        except Exception as e:
            logger.error(f"Error handling evaluation message: {e}")

    async def run_scheduled_evaluation(self):
        """Run scheduled evaluation"""
        workspace_id = os.getenv("WORKSPACE_ID", "00000000-0000-0000-0000-000000000000")

        while True:
            logger.info("Running scheduled evaluation...")
            try:
                await self.run_evaluation(workspace_id)
            except Exception as e:
                logger.error(f"Scheduled evaluation failed: {e}")

            # Run daily
            await asyncio.sleep(86400)

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()

        logger.info("Evaluation Worker started")

        # Subscribe to evaluation requests
        await self.nats_client.subscribe("evaluation.run", cb=self.handle_message)

        # Start scheduled evaluations
        asyncio.create_task(self.run_scheduled_evaluation())

        # Keep the worker running
        while True:
            await asyncio.sleep(1)

    async def shutdown(self):
        """Clean shutdown"""
        if self.db_pool:
            await self.db_pool.close()
        if self.nats_client:
            await self.nats_client.close()

if __name__ == "__main__":
    worker = EvaluationWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
