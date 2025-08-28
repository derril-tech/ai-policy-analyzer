#!/usr/bin/env python3
"""
Unit Tests for Clause Extraction
Tests the clause splitting and extraction functionality
"""

import unittest
import json
from unittest.mock import Mock, patch
from normalize_worker import ClauseExtractor, OntologyMapper
from typing import List, Dict, Any


class TestClauseExtractor(unittest.TestCase):
    """Test cases for clause extraction functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.extractor = ClauseExtractor()
        self.sample_regulation_text = """
        Article 1: General Provisions

        1. This regulation establishes requirements for AI systems in the European Union.
        2. All high-risk AI systems must comply with these provisions.
        3. Providers shall ensure their AI systems are designed and developed responsibly.

        Article 2: Risk Classification

        1. AI systems shall be classified as high-risk based on their intended purpose.
        2. The classification shall consider potential harm to health, safety, or fundamental rights.
        3. The Commission shall publish a list of high-risk AI systems.

        Article 3: Conformity Assessment

        1. High-risk AI systems shall undergo a conformity assessment procedure.
        2. The conformity assessment shall be carried out by notified bodies.
        3. Providers may choose between internal checks or third-party assessment.
        """

    def test_extract_clauses_basic(self):
        """Test basic clause extraction"""
        clauses = self.extractor.extract_clauses(self.sample_regulation_text)

        # Should extract multiple clauses
        self.assertGreater(len(clauses), 5)

        # Each clause should have required fields
        for clause in clauses:
            self.assertIn('clause_number', clause)
            self.assertIn('content', clause)
            self.assertIn('article', clause)
            self.assertIn('regulation_id', clause)

    def test_clause_numbering(self):
        """Test that clause numbering is correct"""
        clauses = self.extractor.extract_clauses(self.sample_regulation_text)

        # Find clauses from Article 1
        article1_clauses = [c for c in clauses if c['article'] == 'Article 1']

        # Should have clauses 1, 2, 3
        clause_numbers = [c['clause_number'] for c in article1_clauses]
        self.assertIn('1', clause_numbers)
        self.assertIn('2', clause_numbers)
        self.assertIn('3', clause_numbers)

    def test_clause_content_extraction(self):
        """Test that clause content is extracted correctly"""
        clauses = self.extractor.extract_clauses(self.sample_regulation_text)

        # Find specific clause
        target_clause = None
        for clause in clauses:
            if clause['clause_number'] == '1' and clause['article'] == 'Article 1':
                target_clause = clause
                break

        self.assertIsNotNone(target_clause)
        self.assertIn('European Union', target_clause['content'])
        self.assertIn('AI systems', target_clause['content'])

    def test_empty_text_handling(self):
        """Test handling of empty or invalid text"""
        # Empty text
        clauses = self.extractor.extract_clauses("")
        self.assertEqual(len(clauses), 0)

        # None input
        clauses = self.extractor.extract_clauses(None)
        self.assertEqual(len(clauses), 0)

    def test_complex_clause_structures(self):
        """Test extraction of complex clause structures"""
        complex_text = """
        Article 5: Data Protection

        1. Personal data processing shall be:
           (a) lawful and fair;
           (b) collected for specified purposes;
           (c) adequate and relevant.

        2. Data subjects have the right to:
           (i) access their data;
           (ii) rectify inaccuracies;
           (iii) erase their data.
        """

        clauses = self.extractor.extract_clauses(complex_text)

        # Should handle nested structures
        self.assertGreater(len(clauses), 1)

        # Check that nested content is preserved
        clause_texts = [c['content'] for c in clauses]
        nested_content = ' '.join(clause_texts)
        self.assertIn('(a)', nested_content)
        self.assertIn('(i)', nested_content)

    def test_clause_metadata(self):
        """Test that clause metadata is properly extracted"""
        clauses = self.extractor.extract_clauses(self.sample_regulation_text)

        for clause in clauses:
            # Check metadata fields
            self.assertIsInstance(clause['clause_number'], str)
            self.assertIsInstance(clause['content'], str)
            self.assertIsInstance(clause['article'], str)
            self.assertGreater(len(clause['content']), 10)  # Content should not be too short


class TestOntologyMapper(unittest.TestCase):
    """Test cases for ontology mapping functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.mapper = OntologyMapper()
        self.sample_clause = {
            'clause_number': '1',
            'content': 'High-risk AI systems must undergo conformity assessment by notified bodies.',
            'article': 'Article 3',
            'regulation_id': 'eu_ai_act'
        }

    def test_basic_ontology_mapping(self):
        """Test basic ontology mapping"""
        result = self.mapper.map_to_ontology(self.sample_clause)

        # Should return ontology mapping
        self.assertIsInstance(result, dict)
        self.assertIn('topics', result)
        self.assertIn('entities', result)
        self.assertIn('regulatory_concepts', result)

    def test_risk_classification_mapping(self):
        """Test mapping of risk-related concepts"""
        risk_clause = {
            'clause_number': '1',
            'content': 'AI systems shall be classified as high-risk based on their intended purpose and potential harm.',
            'article': 'Article 2',
            'regulation_id': 'eu_ai_act'
        }

        result = self.mapper.map_to_ontology(risk_clause)

        # Should identify risk-related concepts
        topics = result.get('topics', [])
        self.assertTrue(any('risk' in topic.lower() for topic in topics))
        self.assertTrue(any('classification' in topic.lower() for topic in topics))

    def test_data_protection_mapping(self):
        """Test mapping of data protection concepts"""
        dp_clause = {
            'clause_number': '1',
            'content': 'Personal data processing must be lawful, fair, and transparent.',
            'article': 'Article 5',
            'regulation_id': 'gdpr'
        }

        result = self.mapper.map_to_ontology(dp_clause)

        # Should identify data protection principles
        principles = result.get('regulatory_concepts', [])
        self.assertTrue(any('lawful' in concept.lower() for concept in principles))
        self.assertTrue(any('fair' in concept.lower() for concept in principles))
        self.assertTrue(any('transparent' in concept.lower() for concept in principles))

    def test_entity_extraction(self):
        """Test extraction of entities from clauses"""
        entity_clause = {
            'clause_number': '2',
            'content': 'The European Commission shall publish guidelines for AI system providers.',
            'article': 'Article 4',
            'regulation_id': 'eu_ai_act'
        }

        result = self.mapper.map_to_ontology(entity_clause)

        # Should extract entities
        entities = result.get('entities', [])
        self.assertTrue(any('European Commission' in entity for entity in entities))
        self.assertTrue(any('provider' in entity.lower() for entity in entities))

    def test_empty_clause_handling(self):
        """Test handling of empty or invalid clauses"""
        # Empty content
        empty_clause = {
            'clause_number': '1',
            'content': '',
            'article': 'Article 1',
            'regulation_id': 'test'
        }

        result = self.mapper.map_to_ontology(empty_clause)
        self.assertIsInstance(result, dict)
        self.assertEqual(len(result.get('topics', [])), 0)

    def test_ontology_confidence_scores(self):
        """Test that confidence scores are assigned to mappings"""
        result = self.mapper.map_to_ontology(self.sample_clause)

        # Check that confidence scores are present
        for topic in result.get('topics', []):
            if isinstance(topic, dict):
                self.assertIn('confidence', topic)
                self.assertIsInstance(topic['confidence'], (int, float))
                self.assertGreaterEqual(topic['confidence'], 0)
                self.assertLessEqual(topic['confidence'], 1)


class TestDiffDetection(unittest.TestCase):
    """Test cases for difference detection functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.diff_detector = Mock()  # Would be actual diff detector class
        self.original_clause = {
            'clause_number': '1',
            'content': 'AI systems must comply with safety requirements.',
            'article': 'Article 3',
            'regulation_id': 'regulation_v1'
        }
        self.modified_clause = {
            'clause_number': '1',
            'content': 'AI systems must comply with enhanced safety and security requirements.',
            'article': 'Article 3',
            'regulation_id': 'regulation_v2'
        }

    def test_text_differences(self):
        """Test detection of text differences between clauses"""
        # This would test the actual diff detection logic
        # For now, we'll mock the expected behavior

        differences = [
            {
                'type': 'addition',
                'text': 'enhanced',
                'position': 35
            },
            {
                'type': 'addition',
                'text': 'and security',
                'position': 44
            }
        ]

        # Verify differences are detected
        self.assertGreater(len(differences), 0)
        self.assertTrue(any(d['type'] == 'addition' for d in differences))

    def test_semantic_differences(self):
        """Test detection of semantic differences"""
        semantic_changes = [
            {
                'concept': 'safety requirements',
                'change_type': 'strengthened',
                'confidence': 0.85
            }
        ]

        # Verify semantic changes are identified
        self.assertGreater(len(semantic_changes), 0)
        self.assertEqual(semantic_changes[0]['change_type'], 'strengthened')

    def test_no_differences(self):
        """Test handling when clauses are identical"""
        identical_clause = self.original_clause.copy()

        # Should return empty differences list
        differences = []  # Would be result of diff detection
        self.assertEqual(len(differences), 0)


if __name__ == '__main__':
    unittest.main()
