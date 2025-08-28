#!/usr/bin/env python3
"""
Load Testing Script
Tests AI Policy Analyzer under various load conditions
"""

import asyncio
import aiohttp
import json
import time
import statistics
from typing import List, Dict, Any
import argparse
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LoadTester:
    def __init__(self, base_url: str = "http://localhost:3001"):
        self.base_url = base_url
        self.session: aiohttp.ClientSession = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def test_api_endpoints(self, concurrent_users: int = 10, duration: int = 60):
        """Test API endpoints under load"""
        logger.info(f"Testing API endpoints with {concurrent_users} concurrent users for {duration}s")

        results = {
            'requests_total': 0,
            'responses_2xx': 0,
            'responses_4xx': 0,
            'responses_5xx': 0,
            'response_times': [],
            'errors': []
        }

        start_time = time.time()
        end_time = start_time + duration

        async def make_request():
            nonlocal results
            try:
                url = f"{self.base_url}/v1/health"
                request_start = time.time()

                async with self.session.get(url, timeout=10) as response:
                    request_time = time.time() - request_start

                    results['requests_total'] += 1
                    results['response_times'].append(request_time)

                    if response.status // 100 == 2:
                        results['responses_2xx'] += 1
                    elif response.status // 100 == 4:
                        results['responses_4xx'] += 1
                    elif response.status // 100 == 5:
                        results['responses_5xx'] += 1

            except Exception as e:
                results['errors'].append(str(e))

        # Create concurrent tasks
        tasks = []
        while time.time() < end_time:
            for _ in range(concurrent_users - len(tasks)):
                tasks.append(asyncio.create_task(make_request()))

            # Wait for some tasks to complete
            if tasks:
                done, tasks = await asyncio.wait(tasks, timeout=1.0, return_when=asyncio.FIRST_COMPLETED)

        # Wait for remaining tasks
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        return self._analyze_results(results)

    async def test_regulation_ingestion(self, num_regulations: int = 10):
        """Test regulation ingestion under load"""
        logger.info(f"Testing regulation ingestion with {num_regulations} regulations")

        results = {
            'successful_uploads': 0,
            'failed_uploads': 0,
            'processing_times': [],
            'errors': []
        }

        # Sample regulation data
        sample_regulation = {
            "workspace_id": "load-test-workspace",
            "title": "Sample AI Regulation for Load Testing",
            "jurisdiction": "TEST",
            "body": "This is a sample regulation for load testing purposes. " * 100,
            "status": "draft",
            "source_url": "https://example.com/sample-regulation"
        }

        async def upload_regulation():
            nonlocal results
            try:
                url = f"{self.base_url}/v1/regulations/ingest"
                start_time = time.time()

                async with self.session.post(url, json=sample_regulation) as response:
                    processing_time = time.time() - start_time

                    if response.status == 201:
                        results['successful_uploads'] += 1
                        results['processing_times'].append(processing_time)
                    else:
                        results['failed_uploads'] += 1
                        results['errors'].append(f"HTTP {response.status}")

            except Exception as e:
                results['failed_uploads'] += 1
                results['errors'].append(str(e))

        # Upload regulations concurrently
        tasks = [upload_regulation() for _ in range(num_regulations)]
        await asyncio.gather(*tasks, return_exceptions=True)

        return self._analyze_ingestion_results(results)

    async def test_qa_system(self, num_questions: int = 20):
        """Test QA system under load"""
        logger.info(f"Testing QA system with {num_questions} questions")

        results = {
            'successful_questions': 0,
            'failed_questions': 0,
            'response_times': [],
            'errors': []
        }

        sample_questions = [
            "What are the transparency requirements for AI systems?",
            "How do EU and US regulations differ on data protection?",
            "What are the certification requirements for high-risk AI?",
            "What are the fairness obligations for AI systems?",
            "How do regulations address international cooperation on AI?"
        ]

        async def ask_question(question: str):
            nonlocal results
            try:
                url = f"{self.base_url}/v1/qa"
                payload = {
                    "question": question,
                    "workspace_id": "load-test-workspace"
                }

                start_time = time.time()
                async with self.session.post(url, json=payload) as response:
                    response_time = time.time() - start_time

                    if response.status in [200, 202]:
                        results['successful_questions'] += 1
                        results['response_times'].append(response_time)
                    else:
                        results['failed_questions'] += 1
                        results['errors'].append(f"HTTP {response.status}")

            except Exception as e:
                results['failed_questions'] += 1
                results['errors'].append(str(e))

        # Ask questions concurrently
        tasks = []
        for i in range(num_questions):
            question = sample_questions[i % len(sample_questions)]
            tasks.append(ask_question(f"{question} (Test {i+1})"))

        await asyncio.gather(*tasks, return_exceptions=True)

        return self._analyze_qa_results(results)

    def _analyze_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze load test results"""
        total_requests = results['requests_total']
        response_times = results['response_times']

        analysis = {
            'total_requests': total_requests,
            'successful_responses': results['responses_2xx'],
            'error_responses': results['responses_4xx'] + results['responses_5xx'],
            'success_rate': (results['responses_2xx'] / total_requests * 100) if total_requests > 0 else 0,
            'error_count': len(results['errors']),
            'response_times': {
                'min': min(response_times) if response_times else 0,
                'max': max(response_times) if response_times else 0,
                'avg': statistics.mean(response_times) if response_times else 0,
                'median': statistics.median(response_times) if response_times else 0,
                'p95': statistics.quantiles(response_times, n=20)[18] if len(response_times) >= 20 else max(response_times) if response_times else 0,
                'p99': statistics.quantiles(response_times, n=100)[98] if len(response_times) >= 100 else max(response_times) if response_times else 0
            } if response_times else None,
            'errors': results['errors'][:10]  # First 10 errors
        }

        return analysis

    def _analyze_ingestion_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze regulation ingestion results"""
        total_uploads = results['successful_uploads'] + results['failed_uploads']
        processing_times = results['processing_times']

        analysis = {
            'total_uploads': total_uploads,
            'successful_uploads': results['successful_uploads'],
            'failed_uploads': results['failed_uploads'],
            'success_rate': (results['successful_uploads'] / total_uploads * 100) if total_uploads > 0 else 0,
            'processing_times': {
                'min': min(processing_times) if processing_times else 0,
                'max': max(processing_times) if processing_times else 0,
                'avg': statistics.mean(processing_times) if processing_times else 0,
                'median': statistics.median(processing_times) if processing_times else 0,
                'p95': statistics.quantiles(processing_times, n=20)[18] if len(processing_times) >= 20 else max(processing_times) if processing_times else 0
            } if processing_times else None,
            'errors': results['errors'][:10]
        }

        return analysis

    def _analyze_qa_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze QA system results"""
        total_questions = results['successful_questions'] + results['failed_questions']
        response_times = results['response_times']

        analysis = {
            'total_questions': total_questions,
            'successful_questions': results['successful_questions'],
            'failed_questions': results['failed_questions'],
            'success_rate': (results['successful_questions'] / total_questions * 100) if total_questions > 0 else 0,
            'response_times': {
                'min': min(response_times) if response_times else 0,
                'max': max(response_times) if response_times else 0,
                'avg': statistics.mean(response_times) if response_times else 0,
                'median': statistics.median(response_times) if response_times else 0,
                'p95': statistics.quantiles(response_times, n=20)[18] if len(response_times) >= 20 else max(response_times) if response_times else 0
            } if response_times else None,
            'errors': results['errors'][:10]
        }

        return analysis

    async def run_comprehensive_test(self, config: Dict[str, str] = None):
        """Run comprehensive load test suite"""
        if config is None:
            config = {
                'concurrent_users': '10',
                'duration': '30',
                'regulations': '5',
                'questions': '10'
            }

        logger.info("Starting comprehensive load test")

        results = {}

        # Test 1: API Health Check
        async with self as tester:
            logger.info("Running API health check test...")
            results['api_health'] = await tester.test_api_endpoints(
                concurrent_users=int(config['concurrent_users']),
                duration=int(config['duration'])
            )

        # Test 2: Regulation Ingestion
        async with self as tester:
            logger.info("Running regulation ingestion test...")
            results['regulation_ingestion'] = await tester.test_regulation_ingestion(
                num_regulations=int(config['regulations'])
            )

        # Test 3: QA System
        async with self as tester:
            logger.info("Running QA system test...")
            results['qa_system'] = await tester.test_qa_system(
                num_questions=int(config['questions'])
            )

        # Generate report
        report = self._generate_comprehensive_report(results)

        # Save report
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"load_test_report_{timestamp}.json"

        with open(filename, 'w') as f:
            json.dump({
                'timestamp': timestamp,
                'config': config,
                'results': results,
                'report': report
            }, f, indent=2)

        logger.info(f"Load test completed. Report saved to {filename}")
        print(json.dumps(report, indent=2))

        return results

    def _generate_comprehensive_report(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        report = {
            'summary': {
                'tests_run': len(results),
                'overall_status': 'PASSED'
            },
            'tests': {}
        }

        # Check if any test failed
        for test_name, test_results in results.items():
            success_rate = test_results.get('success_rate', 0)
            report['tests'][test_name] = {
                'status': 'PASSED' if success_rate >= 95 else 'WARNING' if success_rate >= 80 else 'FAILED',
                'success_rate': success_rate,
                'metrics': test_results
            }

            if success_rate < 95:
                report['summary']['overall_status'] = 'WARNING'
            if success_rate < 80:
                report['summary']['overall_status'] = 'FAILED'

        return report

async def main():
    parser = argparse.ArgumentParser(description="AI Policy Analyzer Load Testing")
    parser.add_argument('--url', default='http://localhost:3001', help='API base URL')
    parser.add_argument('--concurrent-users', type=int, default=10, help='Number of concurrent users')
    parser.add_argument('--duration', type=int, default=30, help='Test duration in seconds')
    parser.add_argument('--regulations', type=int, default=5, help='Number of regulations to test')
    parser.add_argument('--questions', type=int, default=10, help='Number of questions to test')
    parser.add_argument('--comprehensive', action='store_true', help='Run comprehensive test suite')

    args = parser.parse_args()

    if args.comprehensive:
        config = {
            'concurrent_users': str(args.concurrent_users),
            'duration': str(args.duration),
            'regulations': str(args.regulations),
            'questions': str(args.questions)
        }

        tester = LoadTester(args.url)
        await tester.run_comprehensive_test(config)
    else:
        # Run individual API test
        async with LoadTester(args.url) as tester:
            results = await tester.test_api_endpoints(args.concurrent_users, args.duration)
            print(json.dumps(results, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
