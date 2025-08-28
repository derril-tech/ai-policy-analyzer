#!/usr/bin/env python3
"""
Unit Test Runner for AI Policy Analyzer
Runs all unit tests and generates comprehensive test reports
"""

import unittest
import sys
import os
import time
import json
from datetime import datetime
from typing import Dict, List, Any
import argparse


class TestRunner:
    """Custom test runner with enhanced reporting"""

    def __init__(self, verbosity: int = 2):
        self.verbosity = verbosity
        self.test_results = {
            'timestamp': datetime.now().isoformat(),
            'test_suites': {},
            'summary': {
                'total_tests': 0,
                'passed': 0,
                'failed': 0,
                'errors': 0,
                'skipped': 0,
                'duration': 0
            }
        }

    def discover_tests(self, test_directory: str = 'workers') -> unittest.TestSuite:
        """Discover all test files in the specified directory"""
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()

        # Find all test files
        test_files = []
        for root, dirs, files in os.walk(test_directory):
            for file in files:
                if file.startswith('test_') and file.endswith('.py'):
                    test_files.append(os.path.join(root, file))

        # Load test suites from files
        for test_file in test_files:
            try:
                module_name = test_file.replace('.py', '').replace('/', '.')
                test_suite = loader.loadTestsFromName(module_name)
                suite.addTest(test_suite)
                print(f"✓ Loaded tests from {test_file}")
            except Exception as e:
                print(f"✗ Failed to load tests from {test_file}: {e}")

        return suite

    def run_tests(self, test_suite: unittest.TestSuite) -> unittest.TestResult:
        """Run the test suite and collect results"""
        start_time = time.time()

        # Create custom test result collector
        result = EnhancedTestResult(self.verbosity)
        result.startTestRun()

        # Run the tests
        test_suite.run(result)
        result.stopTestRun()

        end_time = time.time()
        duration = end_time - start_time

        # Store results
        self.test_results['summary']['duration'] = duration

        return result

    def generate_report(self, result: unittest.TestResult, output_file: str = None) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        report = self.test_results.copy()

        # Add detailed results
        report['details'] = {
            'failures': [{'test': str(test), 'error': str(err)} for test, err in result.failures],
            'errors': [{'test': str(test), 'error': str(err)} for test, err in result.errors],
            'skipped': [{'test': str(test), 'reason': reason} for test, reason in result.skipped],
            'passed': [str(test) for test in result.passed_tests] if hasattr(result, 'passed_tests') else []
        }

        # Update summary
        report['summary'].update({
            'total_tests': result.testsRun,
            'failed': len(result.failures),
            'errors': len(result.errors),
            'skipped': len(result.skipped),
            'passed': result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)
        })

        # Calculate success rate
        total_tests = report['summary']['total_tests']
        if total_tests > 0:
            success_rate = (report['summary']['passed'] / total_tests) * 100
            report['summary']['success_rate'] = round(success_rate, 2)

        # Add performance metrics
        report['performance'] = {
            'average_test_time': report['summary']['duration'] / max(total_tests, 1),
            'slowest_tests': [],  # Would be populated with actual timing data
            'fastest_tests': []
        }

        # Save report to file if specified
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            print(f"📄 Test report saved to {output_file}")

        return report

    def print_summary(self, report: Dict[str, Any]):
        """Print test summary to console"""
        summary = report['summary']

        print("\n" + "="*60)
        print("🧪 AI POLICY ANALYZER - UNIT TEST RESULTS")
        print("="*60)

        print(f"📊 Total Tests: {summary['total_tests']}")
        print(f"✅ Passed: {summary['passed']}")
        print(f"❌ Failed: {summary['failed']}")
        print(f"🚫 Errors: {summary['errors']}")
        print(f"⏭️  Skipped: {summary['skipped']}")
        print(".2f"        print(".2f"
        if summary.get('success_rate', 0) >= 80:
            print("🎉 Overall Status: PASS")
        elif summary.get('success_rate', 0) >= 60:
            print("⚠️  Overall Status: WARNING")
        else:
            print("💥 Overall Status: FAIL")

        print("\n" + "-"*60)

        # Show failures and errors
        if report['details']['failures']:
            print(f"\n❌ FAILURES ({len(report['details']['failures'])}):")
            for failure in report['details']['failures'][:5]:  # Show first 5
                print(f"  • {failure['test']}")

        if report['details']['errors']:
            print(f"\n🚫 ERRORS ({len(report['details']['errors'])}):")
            for error in report['details']['errors'][:5]:  # Show first 5
                print(f"  • {error['test']}")

        print("\n" + "="*60)


class EnhancedTestResult(unittest.TextTestResult):
    """Enhanced test result class with additional tracking"""

    def __init__(self, verbosity: int = 2):
        super().__init__(sys.stdout, True, verbosity)
        self.passed_tests = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed_tests.append(test)

    def startTestRun(self):
        """Called at the start of the test run"""
        print("🚀 Starting AI Policy Analyzer Unit Tests...")
        print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        super().startTestRun()

    def stopTestRun(self):
        """Called at the end of the test run"""
        super().stopTestRun()
        print(f"🏁 Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def main():
    parser = argparse.ArgumentParser(description='Run AI Policy Analyzer Unit Tests')
    parser.add_argument('--directory', '-d', default='workers', help='Test directory to search')
    parser.add_argument('--output', '-o', help='Output file for test report')
    parser.add_argument('--verbose', '-v', action='count', default=0, help='Increase verbosity')
    parser.add_argument('--pattern', '-p', default='test_*.py', help='Test file pattern')

    args = parser.parse_args()

    # Create test runner
    verbosity = min(args.verbose + 1, 3)  # Cap at verbosity level 3
    runner = TestRunner(verbosity)

    try:
        # Discover and run tests
        print(f"🔍 Discovering tests in {args.directory}/")
        test_suite = runner.discover_tests(args.directory)

        if test_suite.countTestCases() == 0:
            print("❌ No tests found!")
            sys.exit(1)

        print(f"📋 Found {test_suite.countTestCases()} tests")

        # Run tests
        result = runner.run_tests(test_suite)

        # Generate and display report
        report = runner.generate_report(result, args.output)
        runner.print_summary(report)

        # Exit with appropriate code
        success_rate = report['summary'].get('success_rate', 0)
        if success_rate >= 80:
            sys.exit(0)  # Success
        elif success_rate >= 60:
            sys.exit(1)  # Warning
        else:
            sys.exit(2)  # Failure

    except Exception as e:
        print(f"💥 Test runner failed: {e}")
        sys.exit(3)


if __name__ == '__main__':
    main()
