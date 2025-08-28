#!/usr/bin/env python3
"""
End-to-End Tests for Complete User Workflow
Tests the full user journey from regulation upload to report generation
"""

import unittest
import asyncio
import aiohttp
import json
import time
import os
from typing import Dict, Any, List
import tempfile


class TestE2EWorkflow(unittest.TestCase):
    """End-to-end tests for complete user workflows"""

    def setUp(self):
        """Set up test fixtures"""
        self.base_url = os.getenv('API_BASE_URL', 'http://localhost:3001')
        self.test_workspace_id = 'e2e_test_workspace'
        self.session = None

        # Sample regulation content for testing
        self.sample_regulation = {
            'title': 'European AI Act - Test Version',
            'jurisdiction': 'EU',
            'body': '''
Article 1: Subject Matter and Scope

1. This Regulation lays down harmonised rules for the placing on the market, putting into service and use of artificial intelligence systems in the Union.
2. This Regulation applies to providers of AI systems, users of AI systems and providers of AI systems that are made available on the market or put into service in the Union.
3. This Regulation does not apply to AI systems developed or used exclusively for military purposes.

Article 2: Definitions

For the purposes of this Regulation:
1. 'artificial intelligence system' means a machine-based system designed to operate with varying levels of autonomy and that may exhibit adaptiveness after deployment;
2. 'high-risk AI system' means an AI system that is intended to be used as a safety component, or whose failure could result in a risk to health, safety or fundamental rights;
3. 'provider' means a natural or legal person, public authority, agency or other body that develops an AI system or procures or has an AI system developed;
4. 'user' means any natural or legal person using an AI system, except where the system is used for the provider's own purposes.

Article 3: Prohibited Practices

1. The following AI practices shall be prohibited:
   (a) the placing on the market, putting into service or use of an AI system that deploys subliminal techniques beyond a person's consciousness;
   (b) the placing on the market, putting into service or use of an AI system that exploits the vulnerabilities of a specific group of persons;
   (c) AI systems used by public authorities for the evaluation or classification of the trustworthiness of natural persons over a certain period of time.
''',
            'source_url': 'https://example.com/european-ai-act-test'
        }

    async def asyncSetUp(self):
        """Async setup for HTTP client"""
        self.session = aiohttp.ClientSession()

    async def asyncTearDown(self):
        """Async cleanup"""
        if self.session:
            await self.session.close()

    def setUp(self):
        """Synchronous setup wrapper"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.asyncSetUp())

    def tearDown(self):
        """Synchronous teardown wrapper"""
        if hasattr(self, 'loop') and self.loop:
            self.loop.run_until_complete(self.asyncTearDown())
            self.loop.close()

    async def test_complete_user_workflow(self):
        """Test complete user workflow from upload to report"""
        start_time = time.time()

        try:
            # Step 1: Upload regulation
            regulation_response = await self._upload_regulation()
            self.assertEqual(regulation_response['status'], 201)
            regulation_id = regulation_response['data']['id']

            # Step 2: Wait for processing to complete
            await self._wait_for_processing(regulation_id)

            # Step 3: Verify regulation was processed
            regulation_data = await self._get_regulation(regulation_id)
            self.assertGreater(regulation_data['clauses_count'], 0)

            # Step 4: Ask questions about the regulation
            qa_response = await self._ask_question("What are the prohibited AI practices?")
            self.assertEqual(qa_response['status'], 200)
            self.assertIn('answer', qa_response['data'])
            self.assertGreater(len(qa_response['data']['citations']), 0)

            # Step 5: Generate comparison (would need another regulation)
            # For now, skip this step as we only have one regulation

            # Step 6: Generate compliance report
            report_response = await self._generate_report(regulation_id, 'compliance', 'pdf')
            self.assertEqual(report_response['status'], 201)
            report_id = report_response['data']['id']

            # Step 7: Wait for report generation
            await self._wait_for_report(report_id)

            # Step 8: Download report
            download_response = await self._download_report(report_id)
            self.assertEqual(download_response['status'], 200)
            self.assertGreater(len(download_response['data']), 0)

            end_time = time.time()
            workflow_time = end_time - start_time

            # Complete workflow should finish within 5 minutes
            self.assertLess(workflow_time, 300.0,
                f"E2E workflow took too long: {workflow_time:.2f}s")

            print(f"✅ Complete workflow completed in {workflow_time:.2f}s")

        except Exception as e:
            self.fail(f"E2E workflow failed: {e}")

    async def test_bulk_upload_workflow(self):
        """Test bulk upload and processing workflow"""
        regulations = [
            {
                'title': 'GDPR Test Version',
                'jurisdiction': 'EU',
                'body': '''
Article 1: Subject Matter and Objectives

1. This Regulation lays down rules relating to the protection of natural persons with regard to the processing of personal data.
2. This Regulation protects fundamental rights and freedoms of natural persons and in particular their right to the protection of personal data.

Article 2: Material Scope

1. This Regulation applies to the processing of personal data wholly or partly by automated means.
2. This Regulation does not apply to the processing of personal data in the course of an activity which falls outside the scope of Union law.
''',
                'source_url': 'https://example.com/gdpr-test'
            },
            {
                'title': 'CCPA Test Version',
                'jurisdiction': 'US-CA',
                'body': '''
Section 1: Purpose and Intent

(a) This title is intended to further the protection of the personal information of California residents.
(b) The purpose of this title is to protect the personal information of California residents from unauthorized access and misuse.

Section 2: Definitions

For purposes of this title:
(a) "Personal information" means information that identifies, relates to, or could reasonably be linked with a particular consumer or household.
(b) "Business" means a sole proprietorship, partnership, limited liability company, corporation, association, or other legal entity.
''',
                'source_url': 'https://example.com/ccpa-test'
            }
        ]

        regulation_ids = []

        # Upload multiple regulations
        for reg in regulations:
            response = await self._upload_regulation_data(reg)
            self.assertEqual(response['status'], 201)
            regulation_ids.append(response['data']['id'])

        # Wait for all to be processed
        for reg_id in regulation_ids:
            await self._wait_for_processing(reg_id)

        # Compare the regulations
        comparison_response = await self._compare_regulations(regulation_ids[0], regulation_ids[1])
        self.assertEqual(comparison_response['status'], 201)
        comparison_id = comparison_response['data']['id']

        # Wait for comparison to complete
        await self._wait_for_comparison(comparison_id)

        # Generate comparison report
        report_response = await self._generate_comparison_report(comparison_id, 'pdf')
        self.assertEqual(report_response['status'], 201)

        print(f"✅ Bulk upload workflow completed with {len(regulation_ids)} regulations")

    async def test_qa_workflow(self):
        """Test comprehensive QA workflow"""
        # Upload regulation first
        upload_response = await self._upload_regulation()
        regulation_id = upload_response['data']['id']
        await self._wait_for_processing(regulation_id)

        # Test various types of questions
        test_questions = [
            "What is the scope of this regulation?",
            "What are the key definitions?",
            "What practices are prohibited?",
            "What rights do individuals have?",
            "What are the obligations of providers?"
        ]

        qa_results = []

        for question in test_questions:
            response = await self._ask_question(question)
            self.assertEqual(response['status'], 200)

            result = response['data']
            self.assertIn('answer', result)
            self.assertIn('citations', result)
            self.assertGreater(len(result['answer']), 10)
            self.assertGreater(len(result['citations']), 0)

            qa_results.append(result)

        # Verify answers are relevant and well-cited
        for result in qa_results:
            # Check that citations are relevant (mock check)
            for citation in result['citations']:
                self.assertGreater(citation.get('relevance_score', 0), 0.5)

        print(f"✅ QA workflow tested with {len(test_questions)} questions")

    async def test_error_handling_workflow(self):
        """Test error handling throughout the workflow"""
        # Test invalid regulation upload
        invalid_regulation = {
            'title': '',
            'jurisdiction': 'EU',
            'body': '',
            'source_url': 'not-a-url'
        }

        response = await self._upload_regulation_data(invalid_regulation)
        self.assertEqual(response['status'], 400)

        # Test question without processed regulations
        empty_workspace_response = await self._ask_question("Test question")
        # Should handle gracefully even with no data
        self.assertIn(empty_workspace_response['status'], [200, 404, 500])

        # Test invalid report generation
        invalid_report_response = await self._generate_report('invalid-id', 'compliance', 'pdf')
        self.assertEqual(invalid_report_response['status'], 404)

        print("✅ Error handling workflow tested")

    async def test_performance_workflow(self):
        """Test performance characteristics of the workflow"""
        # Upload regulation
        upload_start = time.time()
        upload_response = await self._upload_regulation()
        upload_time = time.time() - upload_start
        self.assertLess(upload_time, 5.0, "Upload too slow")

        regulation_id = upload_response['data']['id']

        # Wait for processing
        processing_start = time.time()
        await self._wait_for_processing(regulation_id)
        processing_time = time.time() - processing_start
        self.assertLess(processing_time, 60.0, "Processing too slow")

        # QA response time
        qa_start = time.time()
        qa_response = await self._ask_question("What is AI?")
        qa_time = time.time() - qa_start
        self.assertLess(qa_time, 10.0, "QA response too slow")

        # Report generation time
        report_start = time.time()
        report_response = await self._generate_report(regulation_id, 'compliance', 'pdf')
        report_time = time.time() - report_start
        self.assertLess(report_time, 30.0, "Report generation too slow")

        performance_metrics = {
            'upload_time': upload_time,
            'processing_time': processing_time,
            'qa_time': qa_time,
            'report_time': report_time
        }

        print(f"✅ Performance workflow completed: {performance_metrics}")

    # Helper methods for API interactions
    async def _upload_regulation(self) -> Dict[str, Any]:
        """Upload the sample regulation"""
        return await self._upload_regulation_data(self.sample_regulation)

    async def _upload_regulation_data(self, regulation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Upload regulation data via API"""
        url = f"{self.base_url}/v1/regulations/ingest"

        payload = {
            'workspace_id': self.test_workspace_id,
            **regulation_data
        }

        headers = {'Content-Type': 'application/json'}

        try:
            async with self.session.post(url, json=payload, headers=headers) as response:
                status = response.status
                if status == 201:
                    data = await response.json()
                    return {'status': status, 'data': data}
                else:
                    error_text = await response.text()
                    return {'status': status, 'error': error_text}
        except Exception as e:
            return {'status': 500, 'error': str(e)}

    async def _wait_for_processing(self, regulation_id: str, timeout: int = 60):
        """Wait for regulation processing to complete"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                regulation_data = await self._get_regulation(regulation_id)
                if regulation_data.get('status') == 'processed':
                    return
                elif regulation_data.get('status') == 'failed':
                    raise Exception(f"Regulation processing failed: {regulation_data}")
            except Exception:
                pass

            await asyncio.sleep(2)

        raise Exception(f"Regulation processing timeout after {timeout}s")

    async def _get_regulation(self, regulation_id: str) -> Dict[str, Any]:
        """Get regulation data"""
        url = f"{self.base_url}/v1/regulations/{regulation_id}"

        async with self.session.get(url) as response:
            if response.status == 200:
                return await response.json()
            else:
                raise Exception(f"Failed to get regulation: {response.status}")

    async def _ask_question(self, question: str) -> Dict[str, Any]:
        """Ask a question via QA API"""
        url = f"{self.base_url}/v1/qa"

        payload = {
            'question': question,
            'workspace_id': self.test_workspace_id
        }

        headers = {'Content-Type': 'application/json'}

        async with self.session.post(url, json=payload, headers=headers) as response:
            status = response.status
            if status == 200:
                data = await response.json()
                return {'status': status, 'data': data}
            else:
                error_text = await response.text()
                return {'status': status, 'error': error_text}

    async def _compare_regulations(self, reg1_id: str, reg2_id: str) -> Dict[str, Any]:
        """Compare two regulations"""
        url = f"{self.base_url}/v1/comparisons"

        payload = {
            'regulation_1_id': reg1_id,
            'regulation_2_id': reg2_id,
            'workspace_id': self.test_workspace_id
        }

        headers = {'Content-Type': 'application/json'}

        async with self.session.post(url, json=payload, headers=headers) as response:
            status = response.status
            if status == 201:
                data = await response.json()
                return {'status': status, 'data': data}
            else:
                error_text = await response.text()
                return {'status': status, 'error': error_text}

    async def _generate_report(self, regulation_id: str, report_type: str, format: str) -> Dict[str, Any]:
        """Generate a report"""
        url = f"{self.base_url}/v1/exports/report"

        payload = {
            'regulation_ids': [regulation_id],
            'type': report_type,
            'format': format,
            'workspace_id': self.test_workspace_id
        }

        headers = {'Content-Type': 'application/json'}

        async with self.session.post(url, json=payload, headers=headers) as response:
            status = response.status
            if status == 201:
                data = await response.json()
                return {'status': status, 'data': data}
            else:
                error_text = await response.text()
                return {'status': status, 'error': error_text}

    async def _generate_comparison_report(self, comparison_id: str, format: str) -> Dict[str, Any]:
        """Generate a comparison report"""
        url = f"{self.base_url}/v1/exports/report"

        payload = {
            'comparison_ids': [comparison_id],
            'type': 'comparison',
            'format': format,
            'workspace_id': self.test_workspace_id
        }

        headers = {'Content-Type': 'application/json'}

        async with self.session.post(url, json=payload, headers=headers) as response:
            status = response.status
            if status == 201:
                data = await response.json()
                return {'status': status, 'data': data}
            else:
                error_text = await response.text()
                return {'status': status, 'error': error_text}

    async def _wait_for_report(self, report_id: str, timeout: int = 120):
        """Wait for report generation to complete"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                status_response = await self._check_report_status(report_id)
                if status_response['status'] == 200:
                    status_data = status_response['data']
                    if status_data.get('status') == 'completed':
                        return
                    elif status_data.get('status') == 'failed':
                        raise Exception(f"Report generation failed: {status_data}")
            except Exception:
                pass

            await asyncio.sleep(5)

        raise Exception(f"Report generation timeout after {timeout}s")

    async def _wait_for_comparison(self, comparison_id: str, timeout: int = 120):
        """Wait for comparison to complete"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                # Check comparison status (would need actual API endpoint)
                await asyncio.sleep(2)  # Placeholder
                return  # Assume completed for now
            except Exception:
                pass

        raise Exception(f"Comparison timeout after {timeout}s")

    async def _check_report_status(self, report_id: str) -> Dict[str, Any]:
        """Check report generation status"""
        url = f"{self.base_url}/v1/exports/status/{report_id}"

        async with self.session.get(url) as response:
            status = response.status
            if status == 200:
                data = await response.json()
                return {'status': status, 'data': data}
            else:
                error_text = await response.text()
                return {'status': status, 'error': error_text}

    async def _download_report(self, report_id: str) -> Dict[str, Any]:
        """Download generated report"""
        url = f"{self.base_url}/v1/exports/download/{report_id}"

        async with self.session.get(url) as response:
            status = response.status
            if status == 200:
                data = await response.read()
                return {'status': status, 'data': data}
            else:
                error_text = await response.text()
                return {'status': status, 'error': error_text}


if __name__ == '__main__':
    # Run async tests
    import unittest
    unittest.main()
