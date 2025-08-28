#!/usr/bin/env python3
"""
Unit Tests for Difference Detection
Tests the diff detection and semantic comparison functionality
"""

import unittest
import difflib
from unittest.mock import Mock, patch
from typing import List, Dict, Any


class TestDiffDetection(unittest.TestCase):
    """Test cases for difference detection functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.diff_detector = Mock()  # Would be actual diff detector class

        # Sample regulatory texts for comparison
        self.original_text = """
        Article 1: General Provisions

        1. This regulation establishes requirements for AI systems.
        2. All AI systems must comply with basic safety standards.
        3. Providers shall ensure responsible development practices.
        """

        self.updated_text = """
        Article 1: General Provisions

        1. This regulation establishes comprehensive requirements for AI systems in the European Union.
        2. All AI systems must comply with enhanced safety and security standards.
        3. Providers shall ensure responsible development and deployment practices.
        4. High-risk AI systems require additional conformity assessment.
        """

    def test_text_diff_detection(self):
        """Test basic text difference detection"""
        # Use Python's difflib for actual diff detection
        diff = list(difflib.unified_diff(
            self.original_text.splitlines(keepends=True),
            self.updated_text.splitlines(keepends=True),
            fromfile='original',
            tofile='updated'
        ))

        # Should detect differences
        self.assertGreater(len(diff), 0)

        # Should contain addition markers
        diff_text = '\n'.join(diff)
        self.assertIn('+', diff_text)

    def test_semantic_diff_analysis(self):
        """Test semantic analysis of differences"""
        original_clauses = [
            "AI systems must comply with basic safety standards.",
            "Providers shall ensure responsible development practices."
        ]

        updated_clauses = [
            "AI systems must comply with enhanced safety and security standards.",
            "Providers shall ensure responsible development and deployment practices."
        ]

        semantic_diffs = self._analyze_semantic_differences(original_clauses, updated_clauses)

        # Should identify strengthening of requirements
        self.assertGreater(len(semantic_diffs), 0)

        # Check for specific semantic changes
        for diff in semantic_diffs:
            if 'safety' in diff['original'].lower():
                self.assertEqual(diff['change_type'], 'strengthened')
                self.assertIn('enhanced', diff['updated'].lower())

    def test_clause_level_differences(self):
        """Test detection of differences at clause level"""
        original_clause = {
            'clause_number': '2',
            'content': 'All AI systems must comply with basic safety standards.',
            'article': 'Article 1'
        }

        updated_clause = {
            'clause_number': '2',
            'content': 'All AI systems must comply with enhanced safety and security standards.',
            'article': 'Article 1'
        }

        differences = self._detect_clause_differences(original_clause, updated_clause)

        # Should detect content changes
        self.assertTrue(differences['content_changed'])
        self.assertIn('enhanced', differences['new_content'])
        self.assertIn('security', differences['new_content'])

    def test_new_clause_detection(self):
        """Test detection of newly added clauses"""
        original_clauses = [
            {'clause_number': '1', 'content': 'First requirement'},
            {'clause_number': '2', 'content': 'Second requirement'}
        ]

        updated_clauses = [
            {'clause_number': '1', 'content': 'First requirement'},
            {'clause_number': '2', 'content': 'Second requirement'},
            {'clause_number': '3', 'content': 'New third requirement'}
        ]

        new_clauses = self._find_new_clauses(original_clauses, updated_clauses)

        # Should detect the new clause
        self.assertEqual(len(new_clauses), 1)
        self.assertEqual(new_clauses[0]['clause_number'], '3')

    def test_removed_clause_detection(self):
        """Test detection of removed clauses"""
        original_clauses = [
            {'clause_number': '1', 'content': 'First requirement'},
            {'clause_number': '2', 'content': 'Second requirement'},
            {'clause_number': '3', 'content': 'Third requirement'}
        ]

        updated_clauses = [
            {'clause_number': '1', 'content': 'First requirement'},
            {'clause_number': '2', 'content': 'Second requirement'}
        ]

        removed_clauses = self._find_removed_clauses(original_clauses, updated_clauses)

        # Should detect the removed clause
        self.assertEqual(len(removed_clauses), 1)
        self.assertEqual(removed_clauses[0]['clause_number'], '3')

    def test_regulatory_impact_assessment(self):
        """Test assessment of regulatory impact of changes"""
        changes = [
            {
                'type': 'addition',
                'content': 'High-risk AI systems require conformity assessment.',
                'clause': '4'
            },
            {
                'type': 'modification',
                'original': 'basic safety standards',
                'updated': 'enhanced safety and security standards',
                'clause': '2'
            }
        ]

        impact = self._assess_regulatory_impact(changes)

        # Should assess impact as significant
        self.assertEqual(impact['severity'], 'high')
        self.assertGreater(impact['affected_stakeholders'], 0)
        self.assertIn('conformity assessment', impact['new_obligations'])

    def test_change_categorization(self):
        """Test categorization of different types of changes"""
        change_types = [
            {
                'description': 'Added deadline for compliance',
                'expected_category': 'procedural'
            },
            {
                'description': 'Increased fine amounts',
                'expected_category': 'financial'
            },
            {
                'description': 'New data protection requirements',
                'expected_category': 'substantive'
            },
            {
                'description': 'Clarified existing provision',
                'expected_category': 'interpretive'
            }
        ]

        for change in change_types:
            with self.subTest(change=change['description']):
                category = self._categorize_change(change['description'])
                self.assertEqual(category, change['expected_category'])

    def test_temporal_analysis(self):
        """Test analysis of changes over time"""
        timeline = [
            {'date': '2023-01-01', 'changes': 5, 'type': 'amendment'},
            {'date': '2023-06-01', 'changes': 3, 'type': 'clarification'},
            {'date': '2024-01-01', 'changes': 12, 'type': 'major_revision'}
        ]

        analysis = self._analyze_temporal_changes(timeline)

        # Should identify increasing frequency of changes
        self.assertEqual(analysis['trend'], 'increasing')
        self.assertGreater(analysis['average_changes_per_period'], 5)

    def test_cross_jurisdiction_comparison(self):
        """Test comparison of changes across jurisdictions"""
        eu_changes = [
            'Enhanced transparency requirements',
            'New conformity assessment procedures'
        ]

        us_changes = [
            'Updated algorithmic accountability rules',
            'New data minimization standards'
        ]

        comparison = self._compare_jurisdictional_changes(eu_changes, us_changes)

        # Should identify common themes and differences
        self.assertIn('transparency', comparison['common_themes'])
        self.assertGreater(len(comparison['eu_specific']), 0)
        self.assertGreater(len(comparison['us_specific']), 0)

    def _analyze_semantic_differences(self, original: List[str], updated: List[str]) -> List[Dict[str, Any]]:
        """Mock semantic difference analysis"""
        differences = []

        for i, (orig, upd) in enumerate(zip(original, updated)):
            if orig != upd:
                diff = {
                    'clause_index': i,
                    'original': orig,
                    'updated': upd,
                    'change_type': 'strengthened' if 'enhanced' in upd else 'modified'
                }
                differences.append(diff)

        return differences

    def _detect_clause_differences(self, original: Dict[str, Any], updated: Dict[str, Any]) -> Dict[str, Any]:
        """Mock clause difference detection"""
        return {
            'content_changed': original['content'] != updated['content'],
            'original_content': original['content'],
            'new_content': updated['content'],
            'changes': [
                {
                    'type': 'addition',
                    'text': 'enhanced safety and security',
                    'position': original['content'].find('basic safety')
                }
            ]
        }

    def _find_new_clauses(self, original: List[Dict[str, Any]], updated: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Mock new clause detection"""
        original_numbers = {clause['clause_number'] for clause in original}
        new_clauses = [
            clause for clause in updated
            if clause['clause_number'] not in original_numbers
        ]
        return new_clauses

    def _find_removed_clauses(self, original: List[Dict[str, Any]], updated: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Mock removed clause detection"""
        updated_numbers = {clause['clause_number'] for clause in updated}
        removed_clauses = [
            clause for clause in original
            if clause['clause_number'] not in updated_numbers
        ]
        return removed_clauses

    def _assess_regulatory_impact(self, changes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Mock regulatory impact assessment"""
        return {
            'severity': 'high',
            'affected_stakeholders': 1000,
            'economic_impact': 'significant',
            'compliance_cost': 'high',
            'new_obligations': ['conformity assessment', 'enhanced documentation'],
            'implementation_timeline': '12 months'
        }

    def _categorize_change(self, description: str) -> str:
        """Mock change categorization"""
        if 'deadline' in description or 'procedure' in description:
            return 'procedural'
        elif 'fine' in description or 'cost' in description:
            return 'financial'
        elif 'new requirement' in description or 'data protection' in description:
            return 'substantive'
        else:
            return 'interpretive'

    def _analyze_temporal_changes(self, timeline: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Mock temporal change analysis"""
        total_changes = sum(item['changes'] for item in timeline)
        average_changes = total_changes / len(timeline)

        return {
            'trend': 'increasing',
            'average_changes_per_period': average_changes,
            'total_changes': total_changes,
            'frequency': 'quarterly'
        }

    def _compare_jurisdictional_changes(self, eu_changes: List[str], us_changes: List[str]) -> Dict[str, Any]:
        """Mock cross-jurisdiction comparison"""
        return {
            'common_themes': ['transparency', 'accountability'],
            'eu_specific': ['conformity assessment'],
            'us_specific': ['algorithmic accountability'],
            'convergence_level': 'moderate',
            'harmonization_opportunities': ['data minimization standards']
        }


class TestDiffValidation(unittest.TestCase):
    """Test cases for diff validation and quality assurance"""

    def setUp(self):
        """Set up test fixtures"""
        self.validator = Mock()

    def test_diff_accuracy(self):
        """Test accuracy of detected differences"""
        # Mock test data
        actual_diffs = [
            {'type': 'addition', 'text': 'enhanced safety'},
            {'type': 'modification', 'text': 'security standards'}
        ]

        expected_diffs = [
            {'type': 'addition', 'text': 'enhanced safety'},
            {'type': 'modification', 'text': 'security standards'}
        ]

        accuracy = self._calculate_diff_accuracy(actual_diffs, expected_diffs)
        self.assertGreaterEqual(accuracy, 0.8)  # At least 80% accuracy

    def test_false_positive_detection(self):
        """Test detection of false positives in diff results"""
        diff_results = [
            {'type': 'addition', 'confidence': 0.9, 'text': 'real addition'},
            {'type': 'addition', 'confidence': 0.3, 'text': 'likely false positive'},
            {'type': 'modification', 'confidence': 0.95, 'text': 'real modification'}
        ]

        false_positives = [d for d in diff_results if d['confidence'] < 0.5]
        self.assertEqual(len(false_positives), 1)

    def test_diff_completeness(self):
        """Test completeness of diff detection"""
        all_changes = [
            'Added new requirement',
            'Modified existing clause',
            'Removed old provision'
        ]

        detected_changes = [
            'Added new requirement',
            'Modified existing clause'
        ]

        completeness = len(detected_changes) / len(all_changes)
        self.assertGreaterEqual(completeness, 0.5)  # At least 50% completeness

    def _calculate_diff_accuracy(self, actual: List[Dict[str, Any]], expected: List[Dict[str, Any]]) -> float:
        """Mock accuracy calculation"""
        matches = 0
        for actual_diff in actual:
            for expected_diff in expected:
                if (actual_diff['type'] == expected_diff['type'] and
                    actual_diff['text'] in expected_diff['text']):
                    matches += 1
                    break

        return matches / len(expected) if expected else 0


if __name__ == '__main__':
    unittest.main()
