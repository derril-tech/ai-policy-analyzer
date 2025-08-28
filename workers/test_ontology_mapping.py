#!/usr/bin/env python3
"""
Unit Tests for Ontology Mapping
Tests the ontology mapping and concept extraction functionality
"""

import unittest
import json
from unittest.mock import Mock, patch, MagicMock
from normalize_worker import OntologyMapper
from typing import List, Dict, Any


class TestOntologyMapper(unittest.TestCase):
    """Test cases for ontology mapping functionality"""

    def setUp(self):
        """Set up test fixtures"""
        self.mapper = OntologyMapper()

        # Mock ontology data
        self.mock_ontology = {
            'concepts': {
                'data_protection': ['personal data', 'processing', 'consent', 'privacy'],
                'risk_assessment': ['risk', 'assessment', 'safety', 'harm'],
                'transparency': ['transparency', 'explainability', 'disclosure'],
                'accountability': ['accountability', 'responsibility', 'oversight']
            },
            'entities': {
                'regulatory_bodies': ['European Commission', 'national authority', 'supervisory authority'],
                'stakeholders': ['provider', 'user', 'data subject', 'consumer']
            }
        }

    def test_concept_mapping(self):
        """Test mapping clauses to regulatory concepts"""
        test_cases = [
            {
                'clause': 'Personal data must be processed lawfully and fairly.',
                'expected_concepts': ['data_protection', 'lawfulness']
            },
            {
                'clause': 'High-risk AI systems require risk assessment.',
                'expected_concepts': ['risk_assessment', 'high_risk']
            },
            {
                'clause': 'Providers must ensure transparency of AI systems.',
                'expected_concepts': ['transparency', 'provider']
            }
        ]

        for test_case in test_cases:
            with self.subTest(clause=test_case['clause']):
                result = self.mapper.map_to_ontology({
                    'clause_number': '1',
                    'content': test_case['clause'],
                    'article': 'Article 1',
                    'regulation_id': 'test'
                })

                concepts = result.get('regulatory_concepts', [])
                for expected in test_case['expected_concepts']:
                    self.assertTrue(
                        any(expected.lower() in concept.lower() for concept in concepts),
                        f"Expected concept '{expected}' not found in {concepts}"
                    )

    def test_entity_extraction(self):
        """Test extraction of entities from regulatory text"""
        test_cases = [
            {
                'text': 'The European Commission shall adopt implementing acts.',
                'expected_entities': ['European Commission']
            },
            {
                'text': 'Data subjects have the right to access their personal data.',
                'expected_entities': ['data subjects']
            },
            {
                'text': 'AI system providers must conduct risk assessments.',
                'expected_entities': ['providers']
            }
        ]

        for test_case in test_cases:
            with self.subTest(text=test_case['text']):
                result = self.mapper.map_to_ontology({
                    'clause_number': '1',
                    'content': test_case['text'],
                    'article': 'Article 1',
                    'regulation_id': 'test'
                })

                entities = result.get('entities', [])
                for expected in test_case['expected_entities']:
                    self.assertTrue(
                        any(expected.lower() in entity.lower() for entity in entities),
                        f"Expected entity '{expected}' not found in {entities}"
                    )

    def test_topic_classification(self):
        """Test classification of clauses into topics"""
        test_cases = [
            {
                'clause': 'Personal data processing requires lawful basis.',
                'expected_topics': ['data protection', 'privacy']
            },
            {
                'clause': 'AI systems must not discriminate unfairly.',
                'expected_topics': ['fairness', 'discrimination']
            },
            {
                'clause': 'High-risk systems need conformity assessment.',
                'expected_topics': ['risk management', 'certification']
            }
        ]

        for test_case in test_cases:
            with self.subTest(clause=test_case['clause']):
                result = self.mapper.map_to_ontology({
                    'clause_number': '1',
                    'content': test_case['clause'],
                    'article': 'Article 1',
                    'regulation_id': 'test'
                })

                topics = result.get('topics', [])
                for expected in test_case['expected_topics']:
                    self.assertTrue(
                        any(expected.lower() in topic.lower() for topic in topics),
                        f"Expected topic '{expected}' not found in {topics}"
                    )

    def test_confidence_scoring(self):
        """Test that confidence scores are properly assigned"""
        clause = {
            'clause_number': '1',
            'content': 'Personal data processing must be transparent and fair.',
            'article': 'Article 1',
            'regulation_id': 'test'
        }

        result = self.mapper.map_to_ontology(clause)

        # Check confidence scores for concepts
        for concept in result.get('regulatory_concepts', []):
            if isinstance(concept, dict):
                self.assertIn('confidence', concept)
                self.assertIsInstance(concept['confidence'], (int, float))
                self.assertGreaterEqual(concept['confidence'], 0.0)
                self.assertLessEqual(concept['confidence'], 1.0)

    def test_multilingual_support(self):
        """Test ontology mapping for different languages"""
        multilingual_clauses = [
            {
                'content': 'Les données personnelles doivent être traitées de manière licite.',
                'language': 'fr'
            },
            {
                'content': 'Die Verarbeitung personenbezogener Daten muss rechtmäßig erfolgen.',
                'language': 'de'
            }
        ]

        for clause in multilingual_clauses:
            with self.subTest(language=clause['language']):
                result = self.mapper.map_to_ontology({
                    'clause_number': '1',
                    'content': clause['content'],
                    'article': 'Article 1',
                    'regulation_id': 'test'
                })

                # Should still extract data protection concepts
                concepts = result.get('regulatory_concepts', [])
                self.assertTrue(len(concepts) > 0)

    def test_ontology_update(self):
        """Test updating ontology with new concepts"""
        new_concept = {
            'name': 'algorithmic_auditing',
            'keywords': ['algorithmic audit', 'audit trail', 'algorithm transparency'],
            'related_concepts': ['accountability', 'transparency']
        }

        # This would test updating the ontology
        # For now, just verify the method exists
        self.assertTrue(hasattr(self.mapper, 'update_ontology'))

    def test_concept_relationships(self):
        """Test identification of relationships between concepts"""
        clause = {
            'clause_number': '1',
            'content': 'Providers must conduct data protection impact assessments for high-risk processing.',
            'article': 'Article 1',
            'regulation_id': 'test'
        }

        result = self.mapper.map_to_ontology(clause)

        # Should identify relationships between concepts
        relationships = result.get('relationships', [])
        if relationships:
            for rel in relationships:
                self.assertIn('from', rel)
                self.assertIn('to', rel)
                self.assertIn('type', rel)

    def test_performance_metrics(self):
        """Test performance metrics collection"""
        import time

        start_time = time.time()
        result = self.mapper.map_to_ontology({
            'clause_number': '1',
            'content': 'This is a test clause for performance measurement.',
            'article': 'Article 1',
            'regulation_id': 'test'
        })
        end_time = time.time()

        processing_time = end_time - start_time

        # Should process within reasonable time
        self.assertLess(processing_time, 1.0)  # Less than 1 second

        # Should include performance metrics
        metrics = result.get('performance', {})
        if metrics:
            self.assertIn('processing_time', metrics)


class TestOntologyValidation(unittest.TestCase):
    """Test cases for ontology validation"""

    def setUp(self):
        """Set up test fixtures"""
        self.mapper = OntologyMapper()

    def test_concept_validation(self):
        """Test validation of extracted concepts"""
        test_cases = [
            {
                'concept': 'data_protection',
                'should_be_valid': True
            },
            {
                'concept': 'invalid_concept_xyz',
                'should_be_valid': False
            },
            {
                'concept': '',
                'should_be_valid': False
            }
        ]

        for test_case in test_cases:
            with self.subTest(concept=test_case['concept']):
                is_valid = self._validate_concept(test_case['concept'])
                if test_case['should_be_valid']:
                    self.assertTrue(is_valid, f"Concept '{test_case['concept']}' should be valid")
                else:
                    self.assertFalse(is_valid, f"Concept '{test_case['concept']}' should be invalid")

    def test_entity_validation(self):
        """Test validation of extracted entities"""
        valid_entities = [
            'European Commission',
            'data subject',
            'provider',
            'national authority'
        ]

        for entity in valid_entities:
            with self.subTest(entity=entity):
                is_valid = self._validate_entity(entity)
                self.assertTrue(is_valid, f"Entity '{entity}' should be valid")

    def test_topic_hierarchy(self):
        """Test that topics maintain proper hierarchy"""
        topics = [
            'data protection',
            'privacy',
            'personal data',
            'consent'
        ]

        hierarchy = self._build_topic_hierarchy(topics)

        # Should have parent-child relationships
        self.assertIn('data protection', hierarchy)
        self.assertIn('privacy', hierarchy.get('data protection', []))

    def _validate_concept(self, concept: str) -> bool:
        """Mock concept validation"""
        valid_concepts = [
            'data_protection', 'risk_assessment', 'transparency',
            'accountability', 'fairness', 'lawfulness'
        ]
        return concept in valid_concepts

    def _validate_entity(self, entity: str) -> bool:
        """Mock entity validation"""
        valid_entities = [
            'European Commission', 'data subject', 'provider',
            'national authority', 'supervisory authority'
        ]
        return entity in valid_entities

    def _build_topic_hierarchy(self, topics: List[str]) -> Dict[str, List[str]]:
        """Mock topic hierarchy building"""
        return {
            'data protection': ['privacy', 'personal data', 'consent']
        }


if __name__ == '__main__':
    unittest.main()
