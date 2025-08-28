#!/usr/bin/env python3
"""
Normalize Worker
Splits regulations into clauses, maps to ontology, and classifies by topic
"""

import asyncio
import json
import re
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from collections import defaultdict

import asyncpg
import nats
import spacy
import nltk
from nltk.tokenize import sent_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import logging

# Import OpenTelemetry instrumentation
from otel_instrumentation import (
    ClauseInstrumentation,
    DatabaseInstrumentation,
    ErrorInstrumentation
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NormalizeWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.nlp = None
        self.ontology = self._load_ontology()
        self.topic_keywords = self._load_topic_keywords()

    def _load_ontology(self) -> Dict[str, Any]:
        """Load AI policy ontology mapping"""
        return {
            "data_protection": {
                "terms": ["personal data", "privacy", "data protection", "gdpr", "data minimization", "consent", "data subject rights"],
                "synonyms": ["PII", "personal information", "data privacy", "information protection"]
            },
            "transparency": {
                "terms": ["explainability", "transparency", "interpretability", "decision explanation", "algorithmic accountability"],
                "synonyms": ["explainable AI", "XAI", "model interpretability", "black box"]
            },
            "accountability": {
                "terms": ["accountability", "responsibility", "liability", "oversight", "governance", "audit trail"],
                "synonyms": ["answerability", "accountability framework", "AI governance"]
            },
            "fairness": {
                "terms": ["fairness", "bias", "discrimination", "equity", "non-discrimination", "equal treatment"],
                "synonyms": ["algorithmic fairness", "bias detection", "fair AI", "equitable AI"]
            },
            "security": {
                "terms": ["security", "cybersecurity", "robustness", "adversarial attacks", "safety", "secure development"],
                "synonyms": ["AI security", "cyber threats", "robust AI", "adversarial robustness"]
            },
            "oversight": {
                "terms": ["oversight", "supervision", "monitoring", "audit", "compliance monitoring", "regulatory oversight"],
                "synonyms": ["regulatory supervision", "compliance oversight", "AI monitoring"]
            },
            "certification": {
                "terms": ["certification", "conformity assessment", "standards", "certification process", "accreditation"],
                "synonyms": ["AI certification", "conformity", "standardization"]
            },
            "risk_assessment": {
                "terms": ["risk assessment", "risk management", "impact assessment", "risk analysis", "hazard identification"],
                "synonyms": ["AI risk", "risk evaluation", "impact analysis"]
            },
            "documentation": {
                "terms": ["documentation", "record keeping", "logging", "traceability", "model documentation"],
                "synonyms": ["AI documentation", "model cards", "data sheets"]
            },
            "compliance_monitoring": {
                "terms": ["compliance", "monitoring", "enforcement", "violation", "non-compliance", "regulatory compliance"],
                "synonyms": ["regulatory monitoring", "compliance tracking", "enforcement actions"]
            },
            "international_cooperation": {
                "terms": ["international cooperation", "cross-border", "harmonization", "international standards", "global governance"],
                "synonyms": ["international AI governance", "global standards", "transnational cooperation"]
            },
            "enforcement": {
                "terms": ["enforcement", "penalties", "sanctions", "fines", "remedies", "enforcement actions"],
                "synonyms": ["regulatory enforcement", "penal measures", "compliance sanctions"]
            }
        }

    def _load_topic_keywords(self) -> Dict[str, List[str]]:
        """Load topic classification keywords"""
        return {
            "data_protection": [
                "personal data", "privacy", "data protection", "consent", "data subject",
                "information processing", "data collection", "data retention"
            ],
            "transparency": [
                "explainability", "transparency", "interpretability", "decision making",
                "algorithm explanation", "model transparency", "decision process"
            ],
            "accountability": [
                "accountability", "responsibility", "liability", "governance", "oversight",
                "audit", "traceability", "accountability framework"
            ],
            "fairness": [
                "fairness", "bias", "discrimination", "equity", "non-discrimination",
                "equal treatment", "algorithmic bias", "fair representation"
            ],
            "security": [
                "security", "cybersecurity", "robustness", "adversarial attacks",
                "system security", "data security", "AI security"
            ],
            "oversight": [
                "oversight", "supervision", "monitoring", "regulatory oversight",
                "compliance monitoring", "regulatory supervision"
            ],
            "certification": [
                "certification", "conformity assessment", "standards", "certification process",
                "quality assurance", "certification requirements"
            ],
            "risk_assessment": [
                "risk assessment", "risk management", "impact assessment", "risk analysis",
                "hazard identification", "risk mitigation", "safety assessment"
            ],
            "documentation": [
                "documentation", "record keeping", "logging", "model documentation",
                "data documentation", "traceability records"
            ],
            "compliance_monitoring": [
                "compliance", "monitoring", "enforcement", "regulatory compliance",
                "compliance tracking", "violation detection"
            ],
            "international_cooperation": [
                "international cooperation", "cross-border", "harmonization",
                "international standards", "global governance", "transnational"
            ],
            "enforcement": [
                "enforcement", "penalties", "sanctions", "fines", "remedies",
                "enforcement actions", "compliance measures"
            ]
        }

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

    async def init_nlp(self):
        """Initialize NLP models"""
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spaCy model not found, downloading...")
            import subprocess
            subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"])
            self.nlp = spacy.load("en_core_web_sm")

        # Download NLTK data if needed
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            nltk.download('punkt')

    def split_into_clauses(self, text: str) -> List[Dict[str, Any]]:
        """Split regulation text into clauses using various heuristics"""
        clauses = []

        # Pattern for numbered sections/articles
        section_patterns = [
            r'(?:Article|Section|Chapter|Part|Clause)\s+(\d+(?:\.\d+)*)',  # Article 1, Section 2.1
            r'(\d+(?:\.\d+)*)\.',  # 1., 1.1., 2.3.4.
            r'\(([a-z]\))',  # (a), (b), etc.
            r'\((\d+)\)',  # (1), (2), etc.
        ]

        # Split by paragraphs first
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

        current_clause = ""
        current_section = ""
        clause_counter = 1

        for paragraph in paragraphs:
            # Check if this paragraph starts a new section
            section_match = None
            for pattern in section_patterns:
                match = re.search(pattern, paragraph, re.IGNORECASE)
                if match:
                    section_match = match
                    break

            if section_match:
                # Save previous clause if exists
                if current_clause.strip():
                    clauses.append({
                        "section_number": current_section,
                        "content": current_clause.strip(),
                        "clause_number": clause_counter,
                        "word_count": len(current_clause.split()),
                    })
                    clause_counter += 1

                # Start new clause
                current_section = section_match.group(0)
                current_clause = paragraph
            else:
                # Continue current clause
                current_clause += "\n\n" + paragraph

        # Add final clause
        if current_clause.strip():
            clauses.append({
                "section_number": current_section,
                "content": current_clause.strip(),
                "clause_number": clause_counter,
                "word_count": len(current_clause.split()),
            })

        return clauses

    def map_to_ontology(self, text: str) -> List[str]:
        """Map text to ontology terms"""
        text_lower = text.lower()
        matched_terms = []

        for category, data in self.ontology.items():
            # Check main terms
            for term in data["terms"]:
                if term.lower() in text_lower:
                    matched_terms.append(f"{category}:{term}")
                    break

            # Check synonyms
            for synonym in data["synonyms"]:
                if synonym.lower() in text_lower:
                    matched_terms.append(f"{category}:{synonym}")
                    break

        return matched_terms

    def classify_topics(self, text: str) -> List[str]:
        """Classify text by topics using keyword matching and TF-IDF"""
        text_lower = text.lower()
        topics = []

        # Keyword-based classification
        for topic, keywords in self.topic_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    score += 1

            if score > 0:
                topics.append(topic)

        # TF-IDF similarity for additional topics
        if len(text.split()) > 50:  # Only for substantial text
            vectorizer = TfidfVectorizer(stop_words='english', max_features=100)
            try:
                tfidf_matrix = vectorizer.fit_transform([text])
                feature_names = vectorizer.get_feature_names_out()

                # Simple keyword density check for additional topics
                for topic, keywords in self.topic_keywords.items():
                    if topic not in topics:
                        topic_keywords = [k for k in keywords if k in feature_names]
                        if len(topic_keywords) > 0:
                            topics.append(topic)
            except Exception as e:
                logger.warning(f"TF-IDF classification failed: {e}")

        return list(set(topics))  # Remove duplicates

    def extract_metadata(self, text: str) -> Dict[str, Any]:
        """Extract metadata from clause text"""
        metadata = {}

        # Extract potential stakeholder mentions
        stakeholders = []
        stakeholder_patterns = [
            r'(?:data subject|individual|user|consumer|citizen|business|provider|developer|manufacturer)',
            r'(?:public authority|regulator|supervisory body|competent authority)',
            r'(?:company|organization|entity|undertaking)',
        ]

        for pattern in stakeholder_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            stakeholders.extend(matches)

        if stakeholders:
            metadata["stakeholders"] = list(set(stakeholders))

        # Extract potential obligations/requirements
        obligations = []
        obligation_patterns = [
            r'(?:shall|must|required to|obliged to|have to)',
            r'(?:ensure|guarantee|provide|maintain|implement)',
        ]

        for pattern in obligation_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                obligations.append("obligation")

        if obligations:
            metadata["obligation_type"] = list(set(obligations))

        # Extract time periods
        time_patterns = [
            r'(\d+)\s*(?:day|month|year)s?',
            r'within\s+(\d+)\s*(?:day|month|year)s?',
        ]

        for pattern in time_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                metadata["time_periods"] = matches

        return metadata

    async def process_regulation(self, regulation_id: str, workspace_id: str):
        """Process a single regulation into clauses"""
        logger.info(f"Processing regulation {regulation_id}")

        try:
            async with self.db_pool.acquire() as conn:
                # Get regulation content
                regulation = await conn.fetchrow("""
                    SELECT title, body, jurisdiction, source_url
                    FROM regulations
                    WHERE id = $1
                """, regulation_id)

                if not regulation:
                    logger.error(f"Regulation {regulation_id} not found")
                    return

                # Split into clauses
                clauses = self.split_into_clauses(regulation['body'])

                # Trace clause splitting operation
                await ClauseInstrumentation.trace_clause_split(regulation_id, len(clauses))

                logger.info(f"Split regulation into {len(clauses)} clauses")

                # Process each clause
                for clause_data in clauses:
                    try:
                        # Map to ontology with tracing
                        ontology_tags = self.map_to_ontology(clause_data['content'])
                        await ClauseInstrumentation.trace_ontology_mapping(
                            regulation_id, len(ontology_tags)
                        )

                        # Classify topics
                        topics = self.classify_topics(clause_data['content'])

                        # Extract metadata
                        metadata = self.extract_metadata(clause_data['content'])

                        # Store clause with database tracing
                        clause_id = await conn.fetchval("""
                            INSERT INTO clauses (
                                regulation_id, section_number, title, content,
                                topics, ontology_tags, metadata
                            )
                            VALUES ($1, $2, $3, $4, $5, $6, $7)
                            RETURNING id
                        """,
                            regulation_id,
                            clause_data['section_number'],
                            f"Clause {clause_data['clause_number']}",
                            clause_data['content'],
                            topics,
                            ontology_tags,
                            json.dumps(metadata)
                        )

                        logger.debug(f"Stored clause {clause_id}")

                    except Exception as e:
                        logger.error(f"Error processing clause: {e}")
                        ErrorInstrumentation.trace_error("clause.process", e, {
                            "regulation_id": regulation_id,
                            "clause_number": clause_data.get('clause_number', 'unknown')
                        })

                # Publish event for embedding generation
                if self.nats_client:
                    await self.nats_client.publish(
                        "index.upsert",
                        json.dumps({
                            "regulation_id": regulation_id,
                            "workspace_id": workspace_id,
                            "clause_count": len(clauses),
                        }).encode()
                    )

        except Exception as e:
            logger.error(f"Error processing regulation {regulation_id}: {e}")
            ErrorInstrumentation.trace_error("regulation.process", e, {
                "regulation_id": regulation_id,
                "workspace_id": workspace_id
            })

    async def handle_message(self, msg):
        """Handle incoming NATS messages"""
        try:
            data = json.loads(msg.data.decode())
            regulation_id = data.get('regulation_id')
            workspace_id = data.get('workspace_id')

            if regulation_id and workspace_id:
                await self.process_regulation(regulation_id, workspace_id)
            else:
                logger.error("Invalid message data: missing regulation_id or workspace_id")

        except Exception as e:
            logger.error(f"Error handling message: {e}")

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()
        await self.init_nlp()

        logger.info("Normalize Worker started")

        # Subscribe to normalization events
        await self.nats_client.subscribe("policy.normalize", cb=self.handle_message)

        # Keep the worker running
        while True:
            await asyncio.sleep(1)

    async def shutdown(self):
        """Clean shutdown"""
        if self.db_pool:
            await self.db_pool.close()
        if self.nats_client:
            await self.nats_client.close()

if __name__ == "__main__":
    worker = NormalizeWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
