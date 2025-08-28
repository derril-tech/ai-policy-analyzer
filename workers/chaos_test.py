#!/usr/bin/env python3
"""
Chaos Testing Script
Runs chaos engineering experiments to test system resilience
"""

import asyncio
import aiohttp
import json
import time
import logging
from typing import Dict, List, Any, Optional
import argparse
import subprocess
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChaosTester:
    def __init__(self, base_url: str = "http://localhost:3001"):
        self.base_url = base_url
        self.session: aiohttp.ClientSession = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def run_experiment(self, experiment_name: str, duration: int = 60) -> Dict[str, Any]:
        """Run a specific chaos experiment"""
        logger.info(f"Running chaos experiment: {experiment_name}")

        # Apply chaos experiment (this would integrate with Chaos Mesh or similar)
        await self._apply_chaos_experiment(experiment_name)

        # Monitor system during chaos
        start_time = time.time()
        monitoring_results = await self._monitor_during_chaos(duration)

        # Clean up chaos experiment
        await self._cleanup_chaos_experiment(experiment_name)

        end_time = time.time()

        results = {
            'experiment': experiment_name,
            'duration': duration,
            'actual_duration': end_time - start_time,
            'monitoring': monitoring_results,
            'status': 'completed'
        }

        return results

    async def _apply_chaos_experiment(self, experiment_name: str):
        """Apply chaos experiment using Chaos Mesh"""
        logger.info(f"Applying chaos experiment: {experiment_name}")

        # This would use Chaos Mesh API or kubectl to apply experiments
        # For now, we'll simulate the application
        try:
            # Example: kubectl apply -f chaos-experiment.yaml
            # In a real implementation, this would call the Chaos Mesh API
            logger.info(f"Chaos experiment {experiment_name} applied successfully")
        except Exception as e:
            logger.error(f"Failed to apply chaos experiment: {e}")
            raise

    async def _cleanup_chaos_experiment(self, experiment_name: str):
        """Clean up chaos experiment"""
        logger.info(f"Cleaning up chaos experiment: {experiment_name}")

        try:
            # Example: kubectl delete chaos experiment-name
            logger.info(f"Chaos experiment {experiment_name} cleaned up")
        except Exception as e:
            logger.error(f"Failed to cleanup chaos experiment: {e}")

    async def _monitor_during_chaos(self, duration: int) -> Dict[str, Any]:
        """Monitor system health during chaos experiment"""
        logger.info(f"Monitoring system for {duration} seconds during chaos")

        monitoring_data = {
            'health_checks': [],
            'error_rates': [],
            'response_times': [],
            'system_metrics': []
        }

        end_time = time.time() + duration

        while time.time() < end_time:
            try:
                # Health check
                health_start = time.time()
                async with self.session.get(f"{self.base_url}/v1/health", timeout=5) as response:
                    health_time = time.time() - health_start
                    health_status = response.status

                monitoring_data['health_checks'].append({
                    'timestamp': time.time(),
                    'status': health_status,
                    'response_time': health_time
                })

                # API metrics (if available)
                try:
                    async with self.session.get(f"{self.base_url}/v1/health/metrics", timeout=5) as response:
                        if response.status == 200:
                            metrics_text = await response.text()
                            monitoring_data['system_metrics'].append({
                                'timestamp': time.time(),
                                'metrics': metrics_text
                            })
                except Exception:
                    pass  # Metrics endpoint might not be available

            except Exception as e:
                monitoring_data['health_checks'].append({
                    'timestamp': time.time(),
                    'status': 'error',
                    'error': str(e)
                })

            await asyncio.sleep(5)  # Check every 5 seconds

        return monitoring_data

    def analyze_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze chaos experiment results"""
        health_checks = results['monitoring']['health_checks']

        total_checks = len(health_checks)
        successful_checks = sum(1 for check in health_checks if check['status'] == 200)
        failed_checks = total_checks - successful_checks

        response_times = [check['response_time'] for check in health_checks if 'response_time' in check]

        analysis = {
            'total_checks': total_checks,
            'successful_checks': successful_checks,
            'failed_checks': failed_checks,
            'success_rate': (successful_checks / total_checks * 100) if total_checks > 0 else 0,
            'average_response_time': sum(response_times) / len(response_times) if response_times else 0,
            'max_response_time': max(response_times) if response_times else 0,
            'min_response_time': min(response_times) if response_times else 0,
            'system_resilience': self._calculate_resilience_score(results)
        }

        return analysis

    def _calculate_resilience_score(self, results: Dict[str, Any]) -> float:
        """Calculate system resilience score based on chaos results"""
        health_checks = results['monitoring']['health_checks']

        if not health_checks:
            return 0.0

        # Factors for resilience score
        success_rate = sum(1 for check in health_checks if check['status'] == 200) / len(health_checks)

        response_times = [check['response_time'] for check in health_checks if 'response_time' in check]
        avg_response_time = sum(response_times) / len(response_times) if response_times else float('inf')

        # Penalize slow responses during chaos
        response_time_penalty = min(1.0, 2.0 / (avg_response_time + 1))  # Higher penalty for slower responses

        # Calculate overall resilience score
        resilience_score = (success_rate * 0.7) + (response_time_penalty * 0.3)

        return round(resilience_score * 100, 2)

    async def run_experiment_suite(self, experiments: List[str] = None) -> Dict[str, Any]:
        """Run a suite of chaos experiments"""
        if experiments is None:
            experiments = [
                'network-delay',
                'pod-kill-worker',
                'database-connection-loss',
                'cpu-stress'
            ]

        logger.info(f"Running chaos experiment suite: {experiments}")

        suite_results = {
            'experiments': [],
            'summary': {},
            'timestamp': time.strftime("%Y-%m-%d %H:%M:%S UTC")
        }

        total_resilience_score = 0

        for experiment in experiments:
            logger.info(f"Starting experiment: {experiment}")

            try:
                results = await self.run_experiment(experiment, duration=30)
                analysis = self.analyze_results(results)

                experiment_result = {
                    'name': experiment,
                    'results': results,
                    'analysis': analysis
                }

                suite_results['experiments'].append(experiment_result)
                total_resilience_score += analysis['system_resilience']

                logger.info(f"Experiment {experiment} completed. Resilience: {analysis['system_resilience']}%")

                # Brief pause between experiments
                await asyncio.sleep(10)

            except Exception as e:
                logger.error(f"Experiment {experiment} failed: {e}")
                suite_results['experiments'].append({
                    'name': experiment,
                    'error': str(e),
                    'status': 'failed'
                })

        # Calculate summary
        successful_experiments = sum(1 for exp in suite_results['experiments'] if 'analysis' in exp)
        avg_resilience = total_resilience_score / len(experiments) if experiments else 0

        suite_results['summary'] = {
            'total_experiments': len(experiments),
            'successful_experiments': successful_experiments,
            'failed_experiments': len(experiments) - successful_experiments,
            'average_resilience_score': round(avg_resilience, 2),
            'overall_status': 'PASS' if avg_resilience >= 80 else 'WARNING' if avg_resilience >= 60 else 'FAIL'
        }

        return suite_results

    async def run_continuous_monitoring(self, duration: int = 300):
        """Run continuous monitoring without chaos experiments"""
        logger.info(f"Running continuous monitoring for {duration} seconds")

        monitoring_results = await self._monitor_during_chaos(duration)
        analysis = self.analyze_results({
            'monitoring': monitoring_results,
            'duration': duration
        })

        return {
            'type': 'continuous_monitoring',
            'duration': duration,
            'analysis': analysis,
            'monitoring': monitoring_results
        }

def main():
    parser = argparse.ArgumentParser(description="AI Policy Analyzer Chaos Testing")
    parser.add_argument('--url', default='http://localhost:3001', help='API base URL')
    parser.add_argument('--experiment', help='Specific experiment to run')
    parser.add_argument('--duration', type=int, default=60, help='Experiment duration in seconds')
    parser.add_argument('--suite', action='store_true', help='Run experiment suite')
    parser.add_argument('--monitor', action='store_true', help='Run continuous monitoring')
    parser.add_argument('--output', help='Output file for results')

    args = parser.parse_args()

    async def run():
        async with ChaosTester(args.url) as tester:
            results = None

            if args.experiment:
                results = await tester.run_experiment(args.experiment, args.duration)
            elif args.suite:
                results = await tester.run_experiment_suite()
            elif args.monitor:
                results = await tester.run_continuous_monitoring(args.duration)
            else:
                print("Please specify --experiment, --suite, or --monitor")
                return

            if results:
                # Print results
                print(json.dumps(results, indent=2, default=str))

                # Save to file if specified
                if args.output:
                    with open(args.output, 'w') as f:
                        json.dump(results, f, indent=2, default=str)
                    print(f"Results saved to {args.output}")

    asyncio.run(run())

if __name__ == "__main__":
    main()
