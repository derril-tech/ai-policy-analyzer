#!/usr/bin/env python3
"""
Compare Worker
Handles cross-regulation clause alignment and similarity computation
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Set
from collections import defaultdict
import difflib

import asyncpg
import nats
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CompareWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.similarity_threshold = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))
        self.batch_size = int(os.getenv("COMPARISON_BATCH_SIZE", "100"))

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

    def calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using multiple methods"""
        if not text1 or not text2:
            return 0.0

        # Method 1: Sequence matcher (good for legal text)
        seq_similarity = difflib.SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

        # Method 2: Token-based similarity
        tokens1 = set(text1.lower().split())
        tokens2 = set(text2.lower().split())

        if not tokens1 or not tokens2:
            return seq_similarity

        token_similarity = len(tokens1 & tokens2) / len(tokens1 | tokens2)

        # Method 3: Length ratio (penalize very different lengths)
        len_ratio = min(len(text1), len(text2)) / max(len(text1), len(text2))

        # Weighted combination
        combined_similarity = (
            0.4 * seq_similarity +
            0.4 * token_similarity +
            0.2 * len_ratio
        )

        return combined_similarity

    def calculate_embedding_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between embeddings"""
        if not embedding1 or not embedding2:
            return 0.0

        # Convert to numpy arrays
        vec1 = np.array(embedding1).reshape(1, -1)
        vec2 = np.array(embedding2).reshape(1, -1)

        # Calculate cosine similarity
        similarity = cosine_similarity(vec1, vec2)[0][0]

        # Ensure result is between 0 and 1
        return max(0.0, min(1.0, similarity))

    def find_text_differences(self, text1: str, text2: str) -> Dict[str, Any]:
        """Find differences between two texts using diff"""
        diff = difflib.unified_diff(
            text1.splitlines(keepends=True),
            text2.splitlines(keepends=True),
            fromfile='regulation1',
            tofile='regulation2',
            lineterm=''
        )

        diff_lines = list(diff)

        # Categorize differences
        additions = [line for line in diff_lines if line.startswith('+') and not line.startswith('+++')]
        deletions = [line for line in diff_lines if line.startswith('-') and not line.startswith('---')]

        return {
            "additions": len(additions),
            "deletions": len(deletions),
            "diff_lines": diff_lines,
            "has_differences": len(additions) > 0 or len(deletions) > 0
        }

    def categorize_similarity(self, similarity_score: float) -> str:
        """Categorize similarity score"""
        if similarity_score >= 0.9:
            return "identical"
        elif similarity_score >= 0.8:
            return "very_similar"
        elif similarity_score >= 0.7:
            return "similar"
        elif similarity_score >= 0.5:
            return "somewhat_similar"
        else:
            return "different"

    async def get_clauses_for_comparison(self, workspace_id: str, jurisdiction_filter: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get clauses for comparison"""
        async with self.db_pool.acquire() as conn:
            query = """
                SELECT
                    c.id, c.content, c.topics, c.ontology_tags, c.embedding,
                    r.id as regulation_id, r.title, r.jurisdiction
                FROM clauses c
                JOIN regulations r ON c.regulation_id = r.id
                WHERE r.workspace_id = $1
                AND c.embedding IS NOT NULL
            """

            params = [workspace_id]

            if jurisdiction_filter:
                query += " AND r.jurisdiction = $2"
                params.append(jurisdiction_filter)

            query += " ORDER BY r.jurisdiction, r.title"

            rows = await conn.fetch(query, *params)
            return [dict(row) for row in rows]

    async def compare_clause_pair(self, clause1: Dict[str, Any], clause2: Dict[str, Any]) -> Dict[str, Any]:
        """Compare two clauses and compute similarities"""
        # Text similarity
        text_similarity = self.calculate_text_similarity(clause1['content'], clause2['content'])

        # Embedding similarity (if both have embeddings)
        embedding_similarity = 0.0
        if clause1.get('embedding') and clause2.get('embedding'):
            embedding_similarity = self.calculate_embedding_similarity(
                clause1['embedding'], clause2['embedding']
            )

        # Combined similarity score
        if embedding_similarity > 0:
            combined_similarity = 0.6 * text_similarity + 0.4 * embedding_similarity
        else:
            combined_similarity = text_similarity

        # Find differences
        differences = self.find_text_differences(clause1['content'], clause2['content'])

        # Topic overlap
        topics1 = set(clause1.get('topics', []))
        topics2 = set(clause2.get('topics', []))
        topic_overlap = len(topics1 & topics2)
        topic_similarity = topic_overlap / len(topics1 | topics2) if (topics1 | topics2) else 0

        # Ontology overlap
        ontology1 = set(clause1.get('ontology_tags', []))
        ontology2 = set(clause2.get('ontology_tags', []))
        ontology_overlap = len(ontology1 & ontology2)
        ontology_similarity = ontology_overlap / len(ontology1 | ontology2) if (ontology1 | ontology2) else 0

        return {
            "clause1_id": clause1['id'],
            "clause2_id": clause2['id'],
            "text_similarity": text_similarity,
            "embedding_similarity": embedding_similarity,
            "combined_similarity": combined_similarity,
            "similarity_category": self.categorize_similarity(combined_similarity),
            "topic_overlap": topic_overlap,
            "topic_similarity": topic_similarity,
            "ontology_overlap": ontology_overlap,
            "ontology_similarity": ontology_similarity,
            "differences": differences,
            "comparison_metadata": {
                "regulation1": {
                    "id": clause1['regulation_id'],
                    "title": clause1['title'],
                    "jurisdiction": clause1['jurisdiction']
                },
                "regulation2": {
                    "id": clause2['regulation_id'],
                    "title": clause2['title'],
                    "jurisdiction": clause2['jurisdiction']
                }
            }
        }

    async def store_comparison(self, workspace_id: str, comparison: Dict[str, Any]):
        """Store comparison result in database"""
        async with self.db_pool.acquire() as conn:
            # Check if comparison already exists
            existing = await conn.fetchrow("""
                SELECT id FROM comparisons
                WHERE workspace_id = $1
                AND source_clause_id = $2
                AND target_clause_id = $3
            """, workspace_id, comparison['clause1_id'], comparison['clause2_id'])

            if existing:
                # Update existing comparison
                await conn.execute("""
                    UPDATE comparisons
                    SET similarity_score = $1,
                        differences = $2,
                        alignment_notes = $3,
                        updated_at = NOW()
                    WHERE id = $4
                """,
                    comparison['combined_similarity'],
                    json.dumps(comparison['differences']),
                    json.dumps({
                        "similarity_category": comparison['similarity_category'],
                        "topic_similarity": comparison['topic_similarity'],
                        "ontology_similarity": comparison['ontology_similarity']
                    }),
                    existing['id']
                )
            else:
                # Insert new comparison
                await conn.execute("""
                    INSERT INTO comparisons (
                        workspace_id, source_clause_id, target_clause_id,
                        similarity_score, differences, alignment_notes
                    ) VALUES ($1, $2, $3, $4, $5, $6)
                """,
                    workspace_id,
                    comparison['clause1_id'],
                    comparison['clause2_id'],
                    comparison['combined_similarity'],
                    json.dumps(comparison['differences']),
                    json.dumps({
                        "similarity_category": comparison['similarity_category'],
                        "topic_similarity": comparison['topic_similarity'],
                        "ontology_similarity": comparison['ontology_similarity']
                    })
                )

    async def compare_regulations(self, workspace_id: str, regulation_ids: Optional[List[str]] = None):
        """Compare clauses across regulations"""
        logger.info(f"Starting regulation comparison for workspace {workspace_id}")

        # Get clauses for comparison
        clauses = await self.get_clauses_for_comparison(workspace_id)

        if len(clauses) < 2:
            logger.warning(f"Not enough clauses to compare: {len(clauses)}")
            return

        logger.info(f"Comparing {len(clauses)} clauses")

        # Group clauses by regulation
        clauses_by_regulation = defaultdict(list)
        for clause in clauses:
            clauses_by_regulation[clause['regulation_id']].append(clause)

        # Compare clauses across different regulations
        comparisons_made = 0

        for reg1_id, reg1_clauses in clauses_by_regulation.items():
            for reg2_id, reg2_clauses in clauses_by_regulation.items():
                if reg1_id >= reg2_id:  # Avoid duplicate comparisons
                    continue

                if regulation_ids and (reg1_id not in regulation_ids or reg2_id not in regulation_ids):
                    continue

                logger.info(f"Comparing regulation {reg1_id} with {reg2_id}")

                # Compare clauses between these two regulations
                for clause1 in reg1_clauses:
                    for clause2 in reg2_clauses:
                        # Quick similarity check to filter obvious non-matches
                        quick_similarity = self.calculate_text_similarity(
                            clause1['content'], clause2['content']
                        )

                        if quick_similarity >= self.similarity_threshold:
                            comparison = await self.compare_clause_pair(clause1, clause2)
                            await self.store_comparison(workspace_id, comparison)
                            comparisons_made += 1

                            # Batch processing to avoid overwhelming the database
                            if comparisons_made % self.batch_size == 0:
                                logger.info(f"Processed {comparisons_made} comparisons")
                                await asyncio.sleep(0.1)

        logger.info(f"Completed {comparisons_made} comparisons")

        # Publish completion event
        if self.nats_client:
            await self.nats_client.publish(
                "comparison.complete",
                json.dumps({
                    "workspace_id": workspace_id,
                    "comparisons_made": comparisons_made,
                    "regulations_compared": len(clauses_by_regulation),
                }).encode()
            )

    async def get_comparison_statistics(self, workspace_id: str) -> Dict[str, Any]:
        """Get statistics about comparisons"""
        async with self.db_pool.acquire() as conn:
            stats = await conn.fetchrow("""
                SELECT
                    COUNT(*) as total_comparisons,
                    AVG(similarity_score) as avg_similarity,
                    COUNT(CASE WHEN similarity_score >= 0.9 THEN 1 END) as identical_count,
                    COUNT(CASE WHEN similarity_score >= 0.8 AND similarity_score < 0.9 THEN 1 END) as very_similar_count,
                    COUNT(CASE WHEN similarity_score >= 0.7 AND similarity_score < 0.8 THEN 1 END) as similar_count
                FROM comparisons
                WHERE workspace_id = $1
            """, workspace_id)

            return dict(stats) if stats else {}

    async def handle_message(self, msg):
        """Handle incoming NATS messages"""
        try:
            data = json.loads(msg.data.decode())
            workspace_id = data.get('workspace_id')
            regulation_ids = data.get('regulation_ids')

            if workspace_id:
                await self.compare_regulations(workspace_id, regulation_ids)
            else:
                logger.error("Invalid message data: missing workspace_id")

        except Exception as e:
            logger.error(f"Error handling comparison message: {e}")

    async def run_maintenance_cycle(self):
        """Run maintenance cycle to update comparisons"""
        workspace_id = os.getenv("WORKSPACE_ID", "00000000-0000-0000-0000-000000000000")

        while True:
            logger.info("Running comparison maintenance cycle")

            try:
                stats = await self.get_comparison_statistics(workspace_id)
                logger.info(f"Current comparison stats: {stats}")

                # Only run full comparison if we have few comparisons
                if stats.get('total_comparisons', 0) < 100:
                    await self.compare_regulations(workspace_id)

            except Exception as e:
                logger.error(f"Maintenance cycle failed: {e}")

            # Run every 6 hours
            await asyncio.sleep(21600)

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()

        logger.info("Compare Worker started")

        # Subscribe to comparison requests
        await self.nats_client.subscribe("comparison.run", cb=self.handle_message)

        # Start maintenance cycle
        asyncio.create_task(self.run_maintenance_cycle())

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
    worker = CompareWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
