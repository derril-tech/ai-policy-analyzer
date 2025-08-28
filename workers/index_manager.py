#!/usr/bin/env python3
"""
Index Manager
Manages pgvector indexes and provides utilities for index maintenance
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import time

import asyncpg
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IndexManager:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=5)

    async def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about current indexes"""
        async with self.db_pool.acquire() as conn:
            # Get vector index stats
            vector_stats = await conn.fetchrow("""
                SELECT
                    schemaname,
                    tablename,
                    indexname,
                    idx_scan,
                    idx_tup_read,
                    idx_tup_fetch
                FROM pg_stat_user_indexes
                WHERE indexname LIKE '%embedding%'
                ORDER BY idx_scan DESC;
            """)

            # Get clause statistics
            clause_stats = await conn.fetchrow("""
                SELECT
                    COUNT(*) as total_clauses,
                    COUNT(embedding) as embedded_clauses,
                    AVG(vector_dims(embedding)) as avg_dimensions,
                    SUM(CASE WHEN embedding IS NULL THEN 1 ELSE 0 END) as missing_embeddings
                FROM clauses;
            """)

            # Get search analytics
            try:
                search_analytics = await conn.fetch("""
                    SELECT * FROM search_analytics ORDER BY jurisdiction;
                """)
            except asyncpg.exceptions.UndefinedTableError:
                search_analytics = []

            return {
                "vector_index_stats": dict(vector_stats) if vector_stats else None,
                "clause_stats": dict(clause_stats) if clause_stats else {},
                "search_analytics": [dict(row) for row in search_analytics],
                "timestamp": datetime.utcnow().isoformat()
            }

    async def rebuild_vector_index(self):
        """Rebuild the vector index for better performance"""
        logger.info("Starting vector index rebuild...")

        async with self.db_pool.acquire() as conn:
            start_time = time.time()

            # Drop existing index
            await conn.execute("DROP INDEX CONCURRENTLY IF EXISTS idx_clauses_embedding_active;")

            # Create new index
            await conn.execute("""
                CREATE INDEX CONCURRENTLY idx_clauses_embedding_active
                ON clauses USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
                WHERE embedding IS NOT NULL;
            """)

            end_time = time.time()
            duration = end_time - start_time

            logger.info(f"Vector index rebuilt in {duration:.2f} seconds")

            return {"success": True, "duration": duration}

    async def optimize_vector_index(self, lists: int = 100):
        """Optimize vector index parameters"""
        logger.info(f"Optimizing vector index with {lists} lists...")

        async with self.db_pool.acquire() as conn:
            # Get current index info
            current_index = await conn.fetchrow("""
                SELECT indexname
                FROM pg_indexes
                WHERE tablename = 'clauses' AND indexname LIKE '%embedding%';
            """)

            if current_index:
                # Rebuild with new parameters
                await conn.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {current_index['indexname']};")

            await conn.execute(f"""
                CREATE INDEX CONCURRENTLY idx_clauses_embedding_active
                ON clauses USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = {lists})
                WHERE embedding IS NOT NULL;
            """)

            logger.info("Vector index optimized")

    async def vacuum_analyze(self):
        """Run VACUUM ANALYZE on key tables"""
        logger.info("Running VACUUM ANALYZE...")

        async with self.db_pool.acquire() as conn:
            start_time = time.time()

            # VACUUM ANALYZE key tables
            await conn.execute("VACUUM ANALYZE clauses;")
            await conn.execute("VACUUM ANALYZE regulations;")
            await conn.execute("VACUUM ANALYZE comparisons;")

            end_time = time.time()
            duration = end_time - start_time

            logger.info(f"VACUUM ANALYZE completed in {duration:.2f} seconds")

            return {"success": True, "duration": duration}

    async def refresh_analytics(self):
        """Refresh search analytics materialized view"""
        logger.info("Refreshing search analytics...")

        async with self.db_pool.acquire() as conn:
            try:
                await conn.execute("REFRESH MATERIALIZED VIEW CONCURRENTLY search_analytics;")
                logger.info("Search analytics refreshed")
                return {"success": True}
            except asyncpg.exceptions.UndefinedTableError:
                logger.warning("Search analytics view not found")
                return {"success": False, "error": "View not found"}

    async def test_search_performance(self, test_queries: List[str] = None):
        """Test search performance with sample queries"""
        if not test_queries:
            test_queries = [
                "data protection",
                "artificial intelligence",
                "transparency requirements",
                "accountability framework",
                "risk assessment"
            ]

        results = []

        async with self.db_pool.acquire() as conn:
            for query in test_queries:
                logger.info(f"Testing query: {query}")

                # Test vector search
                start_time = time.time()
                vector_results = await conn.fetch("""
                    SELECT COUNT(*) as count
                    FROM vector_similarity(
                        (SELECT embedding FROM clauses WHERE embedding IS NOT NULL LIMIT 1),
                        0.1
                    );
                """)
                vector_time = time.time() - start_time

                # Test text search
                start_time = time.time()
                text_results = await conn.fetch("""
                    SELECT COUNT(*) as count
                    FROM text_search($1, 100);
                """, query)
                text_time = time.time() - start_time

                # Test hybrid search
                start_time = time.time()
                hybrid_results = await conn.fetch("""
                    SELECT COUNT(*) as count
                    FROM hybrid_search(
                        $1,
                        (SELECT embedding FROM clauses WHERE embedding IS NOT NULL LIMIT 1),
                        0.7, 0.3, 50
                    );
                """, query)
                hybrid_time = time.time() - start_time

                results.append({
                    "query": query,
                    "vector_search": {
                        "time": vector_time,
                        "count": vector_results[0]['count'] if vector_results else 0
                    },
                    "text_search": {
                        "time": text_time,
                        "count": text_results[0]['count'] if text_results else 0
                    },
                    "hybrid_search": {
                        "time": hybrid_time,
                        "count": hybrid_results[0]['count'] if hybrid_results else 0
                    }
                })

        return results

    async def create_search_demo(self):
        """Create a demonstration of search capabilities"""
        logger.info("Creating search demonstration...")

        demo_queries = [
            {
                "query": "data protection requirements",
                "description": "Search for data protection clauses"
            },
            {
                "query": "transparency",
                "description": "Find transparency-related provisions"
            },
            {
                "query": "risk assessment",
                "description": "Locate risk assessment obligations"
            }
        ]

        async with self.db_pool.acquire() as conn:
            demo_results = []

            for demo in demo_queries:
                # Get hybrid search results
                results = await conn.fetch("""
                    SELECT
                        c.id,
                        r.title,
                        r.jurisdiction,
                        LEFT(c.content, 200) as preview,
                        h.combined_score
                    FROM hybrid_search(
                        $1,
                        (SELECT embedding FROM clauses WHERE embedding IS NOT NULL LIMIT 1),
                        0.7, 0.3, 5
                    ) h
                    JOIN clauses c ON h.id = c.id
                    JOIN regulations r ON c.regulation_id = r.id
                    ORDER BY h.combined_score DESC
                    LIMIT 5;
                """, demo["query"])

                demo_results.append({
                    "query": demo["query"],
                    "description": demo["description"],
                    "results": [dict(row) for row in results]
                })

            return demo_results

    async def run_maintenance(self):
        """Run full maintenance cycle"""
        logger.info("Starting index maintenance cycle...")

        try:
            # Get current stats
            stats_before = await self.get_index_stats()

            # Refresh analytics
            await self.refresh_analytics()

            # Vacuum analyze
            vacuum_result = await self.vacuum_analyze()

            # Test performance
            performance_results = await self.test_search_performance()

            # Get stats after
            stats_after = await self.get_index_stats()

            maintenance_report = {
                "timestamp": datetime.utcnow().isoformat(),
                "stats_before": stats_before,
                "stats_after": stats_after,
                "vacuum_result": vacuum_result,
                "performance_tests": performance_results,
                "success": True
            }

            logger.info("Maintenance cycle completed")
            return maintenance_report

        except Exception as e:
            logger.error(f"Maintenance cycle failed: {e}")
            return {
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e),
                "success": False
            }

    async def run(self, command: str, **kwargs):
        """Run a specific command"""
        if command == "stats":
            return await self.get_index_stats()
        elif command == "rebuild":
            return await self.rebuild_vector_index()
        elif command == "optimize":
            lists = kwargs.get('lists', 100)
            return await self.optimize_vector_index(lists)
        elif command == "vacuum":
            return await self.vacuum_analyze()
        elif command == "refresh":
            return await self.refresh_analytics()
        elif command == "test":
            queries = kwargs.get('queries')
            return await self.test_search_performance(queries)
        elif command == "demo":
            return await self.create_search_demo()
        elif command == "maintenance":
            return await self.run_maintenance()
        else:
            raise ValueError(f"Unknown command: {command}")

    async def shutdown(self):
        """Clean shutdown"""
        if self.db_pool:
            await self.db_pool.close()

async def main():
    if len(sys.argv) < 2:
        print("Usage: python index_manager.py <command> [options]")
        print("Commands: stats, rebuild, optimize, vacuum, refresh, test, demo, maintenance")
        return

    command = sys.argv[1]
    kwargs = {}

    # Parse additional arguments
    if command == "optimize" and len(sys.argv) > 2:
        kwargs['lists'] = int(sys.argv[2])
    elif command == "test" and len(sys.argv) > 2:
        kwargs['queries'] = sys.argv[2:]

    manager = IndexManager()
    await manager.init_db()

    try:
        result = await manager.run(command, **kwargs)
        print(json.dumps(result, indent=2, default=str))
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    finally:
        await manager.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
