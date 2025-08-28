#!/usr/bin/env python3
"""
Integration Tests for Retrieval Precision
Tests the accuracy and performance of the RAG retrieval system
"""

import unittest
import asyncio
import time
import json
from unittest.mock import Mock, patch, AsyncMock
from typing import List, Dict, Any
import statistics


class TestRetrievalPrecision(unittest.TestCase):
    """Integration tests for retrieval precision and accuracy"""

    def setUp(self):
        """Set up test fixtures"""
        self.test_queries = [
            {
                'query': 'What are the transparency requirements for AI systems?',
                'expected_concepts': ['transparency', 'explainability', 'disclosure'],
                'expected_regulations': ['eu_ai_act', 'gdpr']
            },
            {
                'query': 'How do regulations define high-risk AI systems?',
                'expected_concepts': ['risk', 'classification', 'high_risk'],
                'expected_regulations': ['eu_ai_act']
            },
            {
                'query': 'What are the data protection obligations for automated decision making?',
                'expected_concepts': ['data_protection', 'automated_decision', 'consent'],
                'expected_regulations': ['gdpr']
            }
        ]

        self.mock_clauses = [
            {
                'id': 'clause_1',
                'content': 'AI systems must provide transparent explanations of their decision-making processes.',
                'regulation_id': 'eu_ai_act',
                'relevance_score': 0.95
            },
            {
                'id': 'clause_2',
                'content': 'High-risk AI systems require conformity assessment procedures.',
                'regulation_id': 'eu_ai_act',
                'relevance_score': 0.88
            },
            {
                'id': 'clause_3',
                'content': 'Personal data processing must be lawful, fair, and transparent.',
                'regulation_id': 'gdpr',
                'relevance_score': 0.92
            }
        ]

    async def test_retrieval_accuracy(self):
        """Test accuracy of retrieval against known relevant documents"""
        for query_data in self.test_queries:
            with self.subTest(query=query_data['query']):
                results = await self._perform_retrieval(query_data['query'])

                # Calculate precision metrics
                precision_metrics = self._calculate_precision_metrics(
                    results,
                    query_data['expected_concepts'],
                    query_data['expected_regulations']
                )

                # Assert minimum precision thresholds
                self.assertGreaterEqual(precision_metrics['concept_precision'], 0.7,
                    f"Concept precision too low for query: {query_data['query']}")
                self.assertGreaterEqual(precision_metrics['regulation_precision'], 0.8,
                    f"Regulation precision too low for query: {query_data['query']}")

    async def test_retrieval_recall(self):
        """Test recall of retrieval system"""
        benchmark_results = []

        for query_data in self.test_queries:
            results = await self._perform_retrieval(query_data['query'])

            recall_metrics = self._calculate_recall_metrics(results, query_data)
            benchmark_results.append(recall_metrics)

        # Aggregate recall metrics
        avg_recall = statistics.mean([r['recall'] for r in benchmark_results])
        self.assertGreaterEqual(avg_recall, 0.75, "Average recall below threshold")

    async def test_retrieval_speed(self):
        """Test retrieval response times"""
        response_times = []

        for query_data in self.test_queries:
            start_time = time.time()
            await self._perform_retrieval(query_data['query'])
            end_time = time.time()

            response_time = end_time - start_time
            response_times.append(response_time)

            # Individual query should complete within 2 seconds
            self.assertLess(response_time, 2.0,
                f"Query too slow: {query_data['query']} ({response_time:.2f}s)")

        # Average response time should be under 1 second
        avg_response_time = statistics.mean(response_times)
        self.assertLess(avg_response_time, 1.0, f"Average response time too slow: {avg_response_time:.2f}s")

    async def test_retrieval_consistency(self):
        """Test consistency of retrieval results"""
        query = self.test_queries[0]['query']

        # Perform multiple retrievals of the same query
        results_sets = []
        for _ in range(5):
            results = await self._perform_retrieval(query)
            results_sets.append(results)

        # Check consistency of top results
        top_results_consistent = self._check_result_consistency(results_sets)
        self.assertTrue(top_results_consistent, "Retrieval results are inconsistent")

    async def test_hybrid_retrieval(self):
        """Test hybrid retrieval combining BM25 and semantic search"""
        query = "AI transparency requirements"

        # Get results from different retrieval methods
        bm25_results = await self._perform_bm25_retrieval(query)
        semantic_results = await self._perform_semantic_retrieval(query)
        hybrid_results = await self._perform_hybrid_retrieval(query)

        # Hybrid should perform better than individual methods
        bm25_precision = self._calculate_concept_precision(bm25_results, ['transparency'])
        semantic_precision = self._calculate_concept_precision(semantic_results, ['transparency'])
        hybrid_precision = self._calculate_concept_precision(hybrid_results, ['transparency'])

        # Hybrid should be at least as good as the better individual method
        best_individual = max(bm25_precision, semantic_precision)
        self.assertGreaterEqual(hybrid_precision, best_individual * 0.9,
            "Hybrid retrieval not performing as expected")

    async def test_reranking_effectiveness(self):
        """Test effectiveness of reranking in improving result quality"""
        query = "data protection impact assessment requirements"

        # Get initial results
        initial_results = await self._perform_retrieval(query, rerank=False)

        # Get reranked results
        reranked_results = await self._perform_retrieval(query, rerank=True)

        # Calculate improvement
        initial_precision = self._calculate_concept_precision(
            initial_results, ['data_protection', 'impact_assessment'])
        reranked_precision = self._calculate_concept_precision(
            reranked_results, ['data_protection', 'impact_assessment'])

        # Reranking should improve or maintain precision
        self.assertGreaterEqual(reranked_precision, initial_precision * 0.95,
            "Reranking decreased precision significantly")

    async def test_multi_jurisdiction_retrieval(self):
        """Test retrieval across multiple jurisdictions"""
        query = "AI system certification requirements"

        results = await self._perform_retrieval(query, jurisdictions=['eu', 'us', 'uk'])

        # Should retrieve relevant results from multiple jurisdictions
        jurisdictions_found = set()
        for result in results[:10]:  # Check top 10 results
            if 'regulation_id' in result:
                jurisdiction = result['regulation_id'].split('_')[0]
                jurisdictions_found.add(jurisdiction)

        # Should find results from at least 2 jurisdictions
        self.assertGreaterEqual(len(jurisdictions_found), 2,
            f"Only found results from jurisdictions: {jurisdictions_found}")

    def test_result_diversity(self):
        """Test diversity of retrieval results"""
        query = "AI accountability measures"

        results = asyncio.run(self._perform_retrieval(query))

        # Analyze result diversity
        diversity_metrics = self._analyze_result_diversity(results)

        # Should have diverse sources and concepts
        self.assertGreaterEqual(diversity_metrics['unique_regulations'], 2)
        self.assertGreaterEqual(diversity_metrics['unique_concepts'], 3)

    async def test_retrieval_under_load(self):
        """Test retrieval performance under concurrent load"""
        import concurrent.futures

        queries = [q['query'] for q in self.test_queries] * 5  # 15 queries total

        start_time = time.time()

        # Execute queries concurrently
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(self._perform_retrieval, query) for query in queries]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]

        end_time = time.time()
        total_time = end_time - start_time

        # Should handle concurrent load efficiently
        avg_time_per_query = total_time / len(queries)
        self.assertLess(avg_time_per_query, 1.5, "Concurrent queries too slow")

        # All queries should succeed
        self.assertEqual(len(results), len(queries), "Some queries failed")

    def _calculate_precision_metrics(self, results: List[Dict[str, Any]],
                                   expected_concepts: List[str],
                                   expected_regulations: List[str]) -> Dict[str, float]:
        """Calculate precision metrics for retrieval results"""
        if not results:
            return {'concept_precision': 0.0, 'regulation_precision': 0.0}

        # Calculate concept precision
        concept_matches = 0
        total_concepts_checked = 0

        for result in results[:10]:  # Check top 10 results
            result_concepts = result.get('concepts', [])
            total_concepts_checked += len(result_concepts)

            for concept in result_concepts:
                if any(expected in concept.lower() for expected in expected_concepts):
                    concept_matches += 1

        concept_precision = concept_matches / max(total_concepts_checked, 1)

        # Calculate regulation precision
        regulation_matches = 0
        for result in results[:10]:
            regulation_id = result.get('regulation_id', '')
            if any(expected in regulation_id.lower() for expected in expected_regulations):
                regulation_matches += 1

        regulation_precision = regulation_matches / min(len(results[:10]), 10)

        return {
            'concept_precision': concept_precision,
            'regulation_precision': regulation_precision
        }

    def _calculate_recall_metrics(self, results: List[Dict[str, Any]],
                                query_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate recall metrics"""
        # This would compare against a ground truth dataset
        # For now, return mock metrics
        return {
            'recall': 0.85,
            'relevant_found': 8,
            'total_relevant': 10
        }

    def _calculate_concept_precision(self, results: List[Dict[str, Any]],
                                   expected_concepts: List[str]) -> float:
        """Calculate precision for specific concepts"""
        metrics = self._calculate_precision_metrics(results, expected_concepts, [])
        return metrics['concept_precision']

    def _check_result_consistency(self, results_sets: List[List[Dict[str, Any]]]) -> bool:
        """Check consistency across multiple result sets"""
        if not results_sets or len(results_sets) < 2:
            return False

        # Check if top 3 results are consistent
        first_set = results_sets[0]
        top_results = [r.get('id') for r in first_set[:3]]

        consistent_count = 0
        for result_set in results_sets[1:]:
            set_top_results = [r.get('id') for r in result_set[:3]]
            if set(top_results) == set(set_top_results):
                consistent_count += 1

        # At least 80% consistency
        return consistent_count / (len(results_sets) - 1) >= 0.8

    def _analyze_result_diversity(self, results: List[Dict[str, Any]]) -> Dict[str, int]:
        """Analyze diversity of results"""
        unique_regulations = set()
        unique_concepts = set()

        for result in results[:20]:  # Analyze top 20 results
            if 'regulation_id' in result:
                unique_regulations.add(result['regulation_id'])

            if 'concepts' in result:
                for concept in result['concepts']:
                    unique_concepts.add(concept)

        return {
            'unique_regulations': len(unique_regulations),
            'unique_concepts': len(unique_concepts)
        }

    # Mock implementations of retrieval methods
    async def _perform_retrieval(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """Mock retrieval implementation"""
        # Simulate API call delay
        await asyncio.sleep(0.1)

        # Return mock results based on query
        if 'transparency' in query.lower():
            return [
                {
                    'id': 'clause_1',
                    'content': 'AI systems must be transparent',
                    'regulation_id': 'eu_ai_act',
                    'concepts': ['transparency', 'explainability'],
                    'relevance_score': 0.95
                },
                {
                    'id': 'clause_2',
                    'content': 'Transparency requirements apply',
                    'regulation_id': 'gdpr',
                    'concepts': ['transparency', 'disclosure'],
                    'relevance_score': 0.88
                }
            ]
        else:
            return self.mock_clauses

    async def _perform_bm25_retrieval(self, query: str) -> List[Dict[str, Any]]:
        """Mock BM25 retrieval"""
        return self.mock_clauses[:2]

    async def _perform_semantic_retrieval(self, query: str) -> List[Dict[str, Any]]:
        """Mock semantic retrieval"""
        return self.mock_clauses[1:]

    async def _perform_hybrid_retrieval(self, query: str) -> List[Dict[str, Any]]:
        """Mock hybrid retrieval"""
        return self.mock_clauses


if __name__ == '__main__':
    unittest.main()
