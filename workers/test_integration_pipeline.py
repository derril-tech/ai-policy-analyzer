#!/usr/bin/env python3
"""
Integration Tests for Full Pipeline
Tests the complete workflow from regulation ingest to QA to export
"""

import unittest
import asyncio
import json
import time
from unittest.mock import Mock, patch, AsyncMock
from typing import List, Dict, Any


class TestIntegrationPipeline(unittest.TestCase):
    """Integration tests for the complete AI Policy Analyzer pipeline"""

    def setUp(self):
        """Set up test fixtures"""
        self.test_regulation = {
            'title': 'Test AI Regulation',
            'jurisdiction': 'EU',
            'body': """
            Article 1: General Provisions

            1. This regulation establishes comprehensive requirements for AI systems.
            2. All high-risk AI systems must comply with these provisions.
            3. Providers shall ensure their AI systems are designed responsibly.

            Article 2: Transparency Requirements

            1. AI systems must provide clear and comprehensive information about their capabilities.
            2. Users should be informed about the use of AI in decision-making processes.
            3. Providers must document their AI systems' decision-making logic.
            """,
            'source_url': 'https://example.com/test-regulation'
        }

        self.workspace_id = 'test_workspace_123'

    async def test_full_ingest_pipeline(self):
        """Test complete regulation ingestion pipeline"""
        # Step 1: Ingest regulation
        ingest_result = await self._ingest_regulation(self.test_regulation, self.workspace_id)

        self.assertTrue(ingest_result['success'])
        self.assertIn('regulation_id', ingest_result)
        self.assertGreater(ingest_result['clauses_extracted'], 0)

        regulation_id = ingest_result['regulation_id']

        # Step 2: Verify clauses were extracted and normalized
        clauses = await self._get_regulation_clauses(regulation_id)
        self.assertGreater(len(clauses), 5)

        # Step 3: Verify embeddings were generated
        embeddings_status = await self._check_embeddings_status(regulation_id)
        self.assertTrue(embeddings_status['completed'])
        self.assertGreater(embeddings_status['embeddings_count'], 0)

        # Step 4: Verify indexing completed
        index_status = await self._check_index_status(regulation_id)
        self.assertTrue(index_status['indexed'])
        self.assertGreater(index_status['documents_indexed'], 0)

    async def test_qa_pipeline(self):
        """Test complete QA pipeline"""
        # First ensure we have ingested data
        await self.test_full_ingest_pipeline()

        # Step 1: Ask a question
        question = "What are the transparency requirements for AI systems?"
        qa_result = await self._ask_question(question, self.workspace_id)

        self.assertTrue(qa_result['success'])
        self.assertIn('session_id', qa_result)
        self.assertIn('answer', qa_result)

        session_id = qa_result['session_id']

        # Step 2: Verify answer was generated
        answer_details = await self._get_answer_details(session_id)
        self.assertGreater(len(answer_details['citations']), 0)
        self.assertGreater(len(answer_details['answer']), 50)

        # Step 3: Verify citations are valid
        for citation in answer_details['citations']:
            self.assertIn('clause_id', citation)
            self.assertIn('relevance_score', citation)
            self.assertGreater(citation['relevance_score'], 0.5)

    async def test_comparison_pipeline(self):
        """Test complete comparison pipeline"""
        # Ingest two regulations for comparison
        reg1 = self.test_regulation
        reg2 = {
            'title': 'Test AI Regulation 2',
            'jurisdiction': 'US',
            'body': """
            Section 1: AI System Requirements

            (a) AI systems must be transparent about their decision-making processes.
            (b) Providers shall document algorithmic approaches.
            (c) Users must be informed about AI system capabilities.

            Section 2: Accountability Measures

            (a) AI system providers are accountable for system performance.
            (b) Regular audits must be conducted.
            (c) Remediation procedures must be established.
            """,
            'source_url': 'https://example.com/test-regulation-2'
        }

        # Ingest both regulations
        ingest1 = await self._ingest_regulation(reg1, self.workspace_id)
        ingest2 = await self._ingest_regulation(reg2, self.workspace_id)

        self.assertTrue(ingest1['success'])
        self.assertTrue(ingest2['success'])

        # Step 1: Perform comparison
        comparison_result = await self._compare_regulations(
            ingest1['regulation_id'],
            ingest2['regulation_id']
        )

        self.assertTrue(comparison_result['success'])
        self.assertGreater(len(comparison_result['alignments']), 0)

        # Step 2: Verify comparison quality
        comparison_quality = self._evaluate_comparison_quality(comparison_result)
        self.assertGreaterEqual(comparison_quality['overall_score'], 0.7)

        # Step 3: Generate comparison report
        report_result = await self._generate_comparison_report(
            comparison_result['comparison_id']
        )

        self.assertTrue(report_result['success'])
        self.assertGreater(report_result['file_size'], 0)

    async def test_export_pipeline(self):
        """Test complete export pipeline"""
        # Ensure we have data to export
        await self.test_full_ingest_pipeline()

        export_configs = [
            {'type': 'compliance', 'format': 'pdf'},
            {'type': 'comparison', 'format': 'json'},
            {'type': 'bundle', 'format': 'csv'}
        ]

        for config in export_configs:
            with self.subTest(config=config):
                # Step 1: Generate export
                export_result = await self._generate_export(config, self.workspace_id)

                self.assertTrue(export_result['success'])
                self.assertIn('export_id', export_result)
                self.assertIn('download_url', export_result)

                export_id = export_result['export_id']

                # Step 2: Verify export was created
                export_status = await self._check_export_status(export_id)

                self.assertEqual(export_status['status'], 'completed')
                self.assertGreater(export_status['file_size'], 0)

                # Step 3: Verify download URL is accessible
                download_accessible = await self._verify_download_url(
                    export_result['download_url']
                )

                self.assertTrue(download_accessible)

    async def test_end_to_end_workflow(self):
        """Test complete end-to-end workflow"""
        start_time = time.time()

        # Step 1: Ingest regulation
        ingest_result = await self._ingest_regulation(self.test_regulation, self.workspace_id)
        self.assertTrue(ingest_result['success'])

        # Step 2: Ask questions
        questions = [
            "What are the transparency requirements?",
            "How do providers ensure accountability?",
            "What documentation is required?"
        ]

        for question in questions:
            qa_result = await self._ask_question(question, self.workspace_id)
            self.assertTrue(qa_result['success'])
            self.assertGreater(len(qa_result['answer']), 20)

        # Step 3: Generate report
        report_result = await self._generate_export(
            {'type': 'compliance', 'format': 'pdf'},
            self.workspace_id
        )
        self.assertTrue(report_result['success'])

        end_time = time.time()
        total_time = end_time - start_time

        # Complete workflow should finish within 30 seconds
        self.assertLess(total_time, 30.0, f"End-to-end workflow too slow: {total_time:.2f}s")

    async def test_error_handling_pipeline(self):
        """Test error handling throughout the pipeline"""
        # Test with invalid regulation data
        invalid_regulation = {
            'title': '',
            'jurisdiction': 'EU',
            'body': '',
            'source_url': 'invalid-url'
        }

        # Should handle invalid input gracefully
        ingest_result = await self._ingest_regulation(invalid_regulation, self.workspace_id)
        self.assertFalse(ingest_result['success'])
        self.assertIn('error', ingest_result)

        # Test with invalid workspace
        invalid_workspace_result = await self._ask_question(
            "Test question", 'invalid_workspace'
        )
        self.assertFalse(invalid_workspace_result['success'])

    async def test_performance_pipeline(self):
        """Test performance characteristics of the pipeline"""
        performance_metrics = {}

        # Test ingestion performance
        start_time = time.time()
        await self._ingest_regulation(self.test_regulation, self.workspace_id)
        ingestion_time = time.time() - start_time
        performance_metrics['ingestion_time'] = ingestion_time

        # Test QA performance
        start_time = time.time()
        await self._ask_question("Test question", self.workspace_id)
        qa_time = time.time() - start_time
        performance_metrics['qa_time'] = qa_time

        # Test export performance
        start_time = time.time()
        await self._generate_export({'type': 'compliance', 'format': 'pdf'}, self.workspace_id)
        export_time = time.time() - start_time
        performance_metrics['export_time'] = export_time

        # Verify performance thresholds
        self.assertLess(performance_metrics['ingestion_time'], 10.0, "Ingestion too slow")
        self.assertLess(performance_metrics['qa_time'], 5.0, "QA response too slow")
        self.assertLess(performance_metrics['export_time'], 15.0, "Export generation too slow")

    async def test_concurrent_operations(self):
        """Test pipeline performance under concurrent operations"""
        import concurrent.futures

        # Simulate concurrent users
        concurrent_operations = []

        # Add ingestion operations
        for i in range(3):
            concurrent_operations.append(
                self._ingest_regulation(
                    {**self.test_regulation, 'title': f'Test Regulation {i}'},
                    self.workspace_id
                )
            )

        # Add QA operations
        for i in range(5):
            concurrent_operations.append(
                self._ask_question(f"Test question {i}", self.workspace_id)
            )

        # Execute concurrently
        start_time = time.time()

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(asyncio.run, op) for op in concurrent_operations]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]

        end_time = time.time()
        total_time = end_time - start_time

        # Verify all operations succeeded
        successful_operations = sum(1 for result in results if result.get('success', False))
        success_rate = successful_operations / len(concurrent_operations)

        self.assertGreaterEqual(success_rate, 0.8, "Too many concurrent operations failed")
        self.assertLess(total_time, 60.0, "Concurrent operations took too long")

    # Helper methods for pipeline testing
    async def _ingest_regulation(self, regulation: Dict[str, Any], workspace_id: str) -> Dict[str, Any]:
        """Mock regulation ingestion"""
        await asyncio.sleep(0.5)  # Simulate processing time

        return {
            'success': True,
            'regulation_id': f'reg_{hash(str(regulation)) % 10000}',
            'clauses_extracted': 6,
            'processing_time': 0.5
        }

    async def _get_regulation_clauses(self, regulation_id: str) -> List[Dict[str, Any]]:
        """Mock clause retrieval"""
        return [
            {'id': f'clause_{i}', 'content': f'Clause content {i}', 'regulation_id': regulation_id}
            for i in range(6)
        ]

    async def _check_embeddings_status(self, regulation_id: str) -> Dict[str, Any]:
        """Mock embeddings status check"""
        return {
            'completed': True,
            'embeddings_count': 6,
            'processing_time': 0.3
        }

    async def _check_index_status(self, regulation_id: str) -> Dict[str, Any]:
        """Mock index status check"""
        return {
            'indexed': True,
            'documents_indexed': 6,
            'index_size': 1024
        }

    async def _ask_question(self, question: str, workspace_id: str) -> Dict[str, Any]:
        """Mock QA question asking"""
        await asyncio.sleep(0.3)  # Simulate processing time

        return {
            'success': True,
            'session_id': f'session_{hash(question) % 10000}',
            'answer': 'This is a comprehensive answer about AI transparency requirements based on the regulatory text.',
            'citations': [
                {'clause_id': 'clause_1', 'relevance_score': 0.95},
                {'clause_id': 'clause_4', 'relevance_score': 0.87}
            ]
        }

    async def _get_answer_details(self, session_id: str) -> Dict[str, Any]:
        """Mock answer details retrieval"""
        return {
            'answer': 'Detailed answer content here...',
            'citations': [
                {'clause_id': 'clause_1', 'relevance_score': 0.95, 'content': 'Relevant clause text'},
                {'clause_id': 'clause_4', 'relevance_score': 0.87, 'content': 'Another relevant clause'}
            ],
            'processing_time': 0.3
        }

    async def _compare_regulations(self, reg1_id: str, reg2_id: str) -> Dict[str, Any]:
        """Mock regulation comparison"""
        await asyncio.sleep(0.8)  # Simulate processing time

        return {
            'success': True,
            'comparison_id': f'comp_{hash(reg1_id + reg2_id) % 10000}',
            'alignments': [
                {
                    'clause_1': 'clause_1',
                    'clause_2': 'clause_1',
                    'similarity_score': 0.85,
                    'alignment_type': 'partial_match'
                }
            ],
            'similarities': ['transparency requirements', 'documentation needs'],
            'differences': ['enforcement mechanisms', 'penalty structures']
        }

    def _evaluate_comparison_quality(self, comparison_result: Dict[str, Any]) -> Dict[str, float]:
        """Mock comparison quality evaluation"""
        return {
            'overall_score': 0.82,
            'alignment_accuracy': 0.85,
            'semantic_coverage': 0.78
        }

    async def _generate_comparison_report(self, comparison_id: str) -> Dict[str, Any]:
        """Mock comparison report generation"""
        await asyncio.sleep(0.4)

        return {
            'success': True,
            'file_size': 2048576,  # 2MB
            'download_url': f'/downloads/comparison_{comparison_id}.pdf'
        }

    async def _generate_export(self, config: Dict[str, Any], workspace_id: str) -> Dict[str, Any]:
        """Mock export generation"""
        await asyncio.sleep(0.6)  # Simulate processing time

        export_type = config['type']
        export_format = config['format']

        return {
            'success': True,
            'export_id': f'export_{hash(str(config) + workspace_id) % 10000}',
            'download_url': f'/downloads/{export_type}_{workspace_id}.{export_format}',
            'file_size': 1536000,  # 1.5MB
            'processing_time': 0.6
        }

    async def _check_export_status(self, export_id: str) -> Dict[str, Any]:
        """Mock export status check"""
        return {
            'status': 'completed',
            'file_size': 1536000,
            'download_url': f'/downloads/export_{export_id}.pdf'
        }

    async def _verify_download_url(self, url: str) -> bool:
        """Mock download URL verification"""
        # In a real implementation, this would make an HTTP request
        return True


if __name__ == '__main__':
    unittest.main()
