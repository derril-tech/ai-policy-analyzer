#!/usr/bin/env python3
"""
Impact Worker
Analyzes regulatory impacts and generates stakeholder summaries with risk scoring
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from collections import defaultdict
import logging

import asyncpg
import nats
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ImpactWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.risk_weights = {
            'scope_change': 0.3,
            'obligation_change': 0.25,
            'penalty_change': 0.2,
            'timeline_change': 0.15,
            'stakeholder_impact': 0.1
        }

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

        # Subscribe to impact analysis requests
        await self.nats_client.subscribe("impact.analyze", cb=self.handle_impact_request)
        await self.nats_client.subscribe("impact.risk_assess", cb=self.handle_risk_assessment)

    async def handle_impact_request(self, msg):
        """Handle impact analysis requests"""
        try:
            data = json.loads(msg.data.decode())
            logger.info(f"Processing impact analysis request: {data}")

            result = await self.analyze_impact(data)
            await self.publish_result("impact.completed", result)

        except Exception as e:
            logger.error(f"Error processing impact request: {e}")
            await self.publish_result("impact.error", {"error": str(e)})

    async def handle_risk_assessment(self, msg):
        """Handle risk assessment requests"""
        try:
            data = json.loads(msg.data.decode())
            logger.info(f"Processing risk assessment request: {data}")

            result = await self.assess_risks(data)
            await self.publish_result("risk_assessment.completed", result)

        except Exception as e:
            logger.error(f"Error processing risk assessment: {e}")
            await self.publish_result("risk_assessment.error", {"error": str(e)})

    async def analyze_impact(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze regulatory impact for stakeholders"""
        regulation_id = request_data.get('regulation_id')
        workspace_id = request_data.get('workspace_id')

        # Get regulation data
        regulation = await self.get_regulation_data(regulation_id)
        clauses = await self.get_clause_data(regulation_id)

        # Identify stakeholders
        stakeholders = await self.identify_stakeholders(regulation, clauses)

        # Analyze impacts for each stakeholder
        impacts = {}
        for stakeholder in stakeholders:
            impact_analysis = await self.analyze_stakeholder_impact(
                stakeholder, regulation, clauses
            )
            impacts[stakeholder['type']] = impact_analysis

        # Generate summary
        summary = await self.generate_impact_summary(impacts, regulation)

        return {
            'regulation_id': regulation_id,
            'workspace_id': workspace_id,
            'stakeholders': stakeholders,
            'impacts': impacts,
            'summary': summary,
            'generated_at': datetime.now().isoformat()
        }

    async def assess_risks(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risks associated with regulatory changes"""
        regulation_id = request_data.get('regulation_id')
        baseline_regulation_id = request_data.get('baseline_regulation_id')

        # Get regulation data
        current_reg = await self.get_regulation_data(regulation_id)
        baseline_reg = await self.get_regulation_data(baseline_regulation_id) if baseline_regulation_id else None

        # Calculate risk scores
        risk_scores = await self.calculate_risk_scores(current_reg, baseline_reg)

        # Identify high-risk areas
        high_risk_areas = await self.identify_high_risk_areas(risk_scores)

        # Generate risk mitigation strategies
        mitigation_strategies = await self.generate_mitigation_strategies(high_risk_areas)

        return {
            'regulation_id': regulation_id,
            'baseline_regulation_id': baseline_regulation_id,
            'risk_scores': risk_scores,
            'high_risk_areas': high_risk_areas,
            'mitigation_strategies': mitigation_strategies,
            'overall_risk_level': self.calculate_overall_risk_level(risk_scores),
            'assessed_at': datetime.now().isoformat()
        }

    async def identify_stakeholders(self, regulation: Dict[str, Any], clauses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify stakeholders affected by the regulation"""
        stakeholders = []

        # Extract stakeholder mentions from clauses
        stakeholder_keywords = {
            'business': ['provider', 'manufacturer', 'company', 'enterprise', 'organization'],
            'government': ['authority', 'agency', 'commission', 'regulator', 'supervisor'],
            'consumer': ['user', 'consumer', 'individual', 'person', 'citizen'],
            'developer': ['developer', 'programmer', 'engineer', 'technologist'],
            'researcher': ['researcher', 'academic', 'scientist', 'institution']
        }

        stakeholder_counts = defaultdict(int)

        for clause in clauses:
            clause_text = clause.get('content', '').lower()

            for stakeholder_type, keywords in stakeholder_keywords.items():
                for keyword in keywords:
                    if keyword in clause_text:
                        stakeholder_counts[stakeholder_type] += 1

        # Convert to stakeholder objects
        for stakeholder_type, count in stakeholder_counts.items():
            if count > 0:
                stakeholders.append({
                    'type': stakeholder_type,
                    'mentions': count,
                    'impact_level': self.calculate_impact_level(count, len(clauses))
                })

        return stakeholders

    async def analyze_stakeholder_impact(self, stakeholder: Dict[str, Any],
                                       regulation: Dict[str, Any],
                                       clauses: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze impact for a specific stakeholder"""
        stakeholder_type = stakeholder['type']

        # Filter clauses relevant to this stakeholder
        relevant_clauses = []
        for clause in clauses:
            if self.is_clause_relevant_to_stakeholder(clause, stakeholder_type):
                relevant_clauses.append(clause)

        # Calculate impact metrics
        impact_metrics = {
            'relevant_clauses': len(relevant_clauses),
            'obligation_count': sum(1 for c in relevant_clauses if self.contains_obligation(c)),
            'requirement_count': sum(1 for c in relevant_clauses if self.contains_requirement(c)),
            'penalty_count': sum(1 for c in relevant_clauses if self.contains_penalty(c)),
            'timeline_count': sum(1 for c in relevant_clauses if self.contains_timeline(c))
        }

        # Generate impact summary
        impact_summary = await self.generate_stakeholder_summary(
            stakeholder_type, impact_metrics, relevant_clauses
        )

        return {
            'stakeholder': stakeholder,
            'impact_metrics': impact_metrics,
            'relevant_clauses': relevant_clauses,
            'summary': impact_summary
        }

    async def generate_stakeholder_summary(self, stakeholder_type: str,
                                         metrics: Dict[str, Any],
                                         clauses: List[Dict[str, Any]]) -> str:
        """Generate human-readable impact summary for stakeholder"""
        summary_parts = []

        if metrics['obligation_count'] > 0:
            summary_parts.append(f"{metrics['obligation_count']} new obligations")

        if metrics['requirement_count'] > 0:
            summary_parts.append(f"{metrics['requirement_count']} new requirements")

        if metrics['penalty_count'] > 0:
            summary_parts.append(f"{metrics['penalty_count']} penalty provisions")

        if metrics['timeline_count'] > 0:
            summary_parts.append(f"{metrics['timeline_count']} timeline requirements")

        if summary_parts:
            summary = f"This regulation introduces {', '.join(summary_parts)} for {stakeholder_type}s."
        else:
            summary = f"This regulation has minimal direct impact on {stakeholder_type}s."

        # Add specific recommendations
        if stakeholder_type == 'business':
            summary += " Businesses should conduct gap analysis and update compliance programs."
        elif stakeholder_type == 'consumer':
            summary += " Consumers will benefit from enhanced transparency and protection measures."
        elif stakeholder_type == 'developer':
            summary += " Developers should review AI system designs for compliance requirements."

        return summary

    async def calculate_risk_scores(self, current_reg: Dict[str, Any],
                                  baseline_reg: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
        """Calculate risk scores for regulatory changes"""
        if not baseline_reg:
            # Calculate inherent risks of the regulation
            return await self.calculate_inherent_risks(current_reg)

        # Calculate change-based risks
        risk_scores = {}

        # Scope change risk
        scope_risk = self.calculate_scope_change_risk(current_reg, baseline_reg)
        risk_scores['scope_change'] = scope_risk

        # Obligation change risk
        obligation_risk = self.calculate_obligation_change_risk(current_reg, baseline_reg)
        risk_scores['obligation_change'] = obligation_risk

        # Penalty change risk
        penalty_risk = self.calculate_penalty_change_risk(current_reg, baseline_reg)
        risk_scores['penalty_change'] = penalty_risk

        # Timeline change risk
        timeline_risk = self.calculate_timeline_change_risk(current_reg, baseline_reg)
        risk_scores['timeline_change'] = timeline_risk

        # Stakeholder impact risk
        stakeholder_risk = self.calculate_stakeholder_impact_risk(current_reg, baseline_reg)
        risk_scores['stakeholder_impact'] = stakeholder_risk

        return risk_scores

    async def calculate_inherent_risks(self, regulation: Dict[str, Any]) -> Dict[str, float]:
        """Calculate inherent risks of a regulation"""
        # This would analyze the regulation text for risk indicators
        return {
            'scope_change': 0.5,
            'obligation_change': 0.6,
            'penalty_change': 0.4,
            'timeline_change': 0.3,
            'stakeholder_impact': 0.7
        }

    def calculate_scope_change_risk(self, current: Dict[str, Any], baseline: Dict[str, Any]) -> float:
        """Calculate risk based on scope changes"""
        # Compare scope descriptions
        current_scope = current.get('description', '').lower()
        baseline_scope = baseline.get('description', '').lower()

        if 'all' in current_scope and 'specific' in baseline_scope:
            return 0.9  # High risk - scope expansion
        elif 'mandatory' in current_scope and 'voluntary' in baseline_scope:
            return 0.8  # High risk - mandatory requirements
        else:
            return 0.3  # Low risk - minor scope changes

    def calculate_obligation_change_risk(self, current: Dict[str, Any], baseline: Dict[str, Any]) -> float:
        """Calculate risk based on obligation changes"""
        # This would compare obligations between regulations
        return 0.7  # Placeholder

    def calculate_penalty_change_risk(self, current: Dict[str, Any], baseline: Dict[str, Any]) -> float:
        """Calculate risk based on penalty changes"""
        # This would compare penalty provisions
        return 0.6  # Placeholder

    def calculate_timeline_change_risk(self, current: Dict[str, Any], baseline: Dict[str, Any]) -> float:
        """Calculate risk based on timeline changes"""
        # This would compare implementation timelines
        return 0.4  # Placeholder

    def calculate_stakeholder_impact_risk(self, current: Dict[str, Any], baseline: Dict[str, Any]) -> float:
        """Calculate risk based on stakeholder impact"""
        # This would analyze stakeholder impact changes
        return 0.8  # Placeholder

    def calculate_overall_risk_level(self, risk_scores: Dict[str, float]) -> str:
        """Calculate overall risk level"""
        weighted_score = sum(
            score * self.risk_weights[risk_type]
            for risk_type, score in risk_scores.items()
        )

        if weighted_score >= 0.7:
            return 'high'
        elif weighted_score >= 0.4:
            return 'medium'
        else:
            return 'low'

    async def identify_high_risk_areas(self, risk_scores: Dict[str, float]) -> List[Dict[str, Any]]:
        """Identify areas with high risk scores"""
        high_risk_areas = []

        for risk_type, score in risk_scores.items():
            if score >= 0.7:
                high_risk_areas.append({
                    'area': risk_type,
                    'risk_score': score,
                    'description': self.get_risk_description(risk_type)
                })

        return high_risk_areas

    async def generate_mitigation_strategies(self, high_risk_areas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate risk mitigation strategies"""
        strategies = []

        for area in high_risk_areas:
            risk_type = area['area']
            strategy = {
                'risk_area': risk_type,
                'strategies': self.get_mitigation_strategies(risk_type),
                'timeline': self.get_mitigation_timeline(risk_type),
                'resources_needed': self.get_mitigation_resources(risk_type)
            }
            strategies.append(strategy)

        return strategies

    def get_risk_description(self, risk_type: str) -> str:
        """Get description for risk type"""
        descriptions = {
            'scope_change': 'Changes in regulatory scope may affect compliance requirements',
            'obligation_change': 'New or modified obligations may require system changes',
            'penalty_change': 'Changes in penalties may affect risk calculations',
            'timeline_change': 'Timeline changes may affect implementation planning',
            'stakeholder_impact': 'High stakeholder impact may require communication planning'
        }
        return descriptions.get(risk_type, 'Unknown risk type')

    def get_mitigation_strategies(self, risk_type: str) -> List[str]:
        """Get mitigation strategies for risk type"""
        strategies = {
            'scope_change': [
                'Conduct scope analysis workshop',
                'Update compliance documentation',
                'Review system boundaries'
            ],
            'obligation_change': [
                'Perform gap analysis',
                'Update implementation roadmap',
                'Allocate additional resources'
            ],
            'penalty_change': [
                'Review penalty calculation methods',
                'Update risk assessment models',
                'Implement monitoring systems'
            ],
            'timeline_change': [
                'Revise project timelines',
                'Update resource allocation',
                'Communicate changes to stakeholders'
            ],
            'stakeholder_impact': [
                'Develop communication plan',
                'Prepare stakeholder briefings',
                'Create support materials'
            ]
        }
        return strategies.get(risk_type, [])

    def get_mitigation_timeline(self, risk_type: str) -> str:
        """Get mitigation timeline for risk type"""
        timelines = {
            'scope_change': '1-2 months',
            'obligation_change': '2-3 months',
            'penalty_change': '1 month',
            'timeline_change': '2 weeks',
            'stakeholder_impact': '1 month'
        }
        return timelines.get(risk_type, 'TBD')

    def get_mitigation_resources(self, risk_type: str) -> List[str]:
        """Get resources needed for mitigation"""
        resources = {
            'scope_change': ['Legal team', 'Compliance officer', 'Technical experts'],
            'obligation_change': ['Development team', 'Project manager', 'QA team'],
            'penalty_change': ['Risk manager', 'Legal counsel', 'Finance team'],
            'timeline_change': ['Project manager', 'Team leads', 'Stakeholders'],
            'stakeholder_impact': ['Communications team', 'Legal team', 'Customer support']
        }
        return resources.get(risk_type, [])

    async def generate_impact_summary(self, impacts: Dict[str, Any],
                                    regulation: Dict[str, Any]) -> Dict[str, Any]:
        """Generate overall impact summary"""
        total_stakeholders = len(impacts)
        high_impact_stakeholders = sum(
            1 for impact in impacts.values()
            if impact['impact_metrics']['obligation_count'] > 5
        )

        return {
            'total_stakeholders': total_stakeholders,
            'high_impact_stakeholders': high_impact_stakeholders,
            'regulation_title': regulation.get('title', 'Unknown'),
            'key_impacts': self.summarize_key_impacts(impacts),
            'recommendations': self.generate_recommendations(impacts)
        }

    def summarize_key_impacts(self, impacts: Dict[str, Any]) -> List[str]:
        """Summarize key impacts across all stakeholders"""
        summaries = []

        for stakeholder_type, impact_data in impacts.items():
            metrics = impact_data['impact_metrics']
            if metrics['obligation_count'] > 0:
                summaries.append(f"{stakeholder_type}s: {metrics['obligation_count']} new obligations")

        return summaries

    def generate_recommendations(self, impacts: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on impacts"""
        recommendations = []

        # Check for high obligation counts
        high_obligation_stakeholders = [
            stakeholder_type for stakeholder_type, impact_data in impacts.items()
            if impact_data['impact_metrics']['obligation_count'] > 5
        ]

        if high_obligation_stakeholders:
            recommendations.append(
                f"High-priority compliance review needed for: {', '.join(high_obligation_stakeholders)}"
            )

        # Check for penalty provisions
        penalty_impacts = [
            stakeholder_type for stakeholder_type, impact_data in impacts.items()
            if impact_data['impact_metrics']['penalty_count'] > 0
        ]

        if penalty_impacts:
            recommendations.append(
                f"Risk assessment required for penalty provisions affecting: {', '.join(penalty_impacts)}"
            )

        return recommendations

    # Helper methods
    def is_clause_relevant_to_stakeholder(self, clause: Dict[str, Any], stakeholder_type: str) -> bool:
        """Check if clause is relevant to stakeholder"""
        clause_text = clause.get('content', '').lower()

        stakeholder_keywords = {
            'business': ['provider', 'manufacturer', 'company', 'enterprise'],
            'government': ['authority', 'agency', 'commission', 'regulator'],
            'consumer': ['user', 'consumer', 'individual', 'person'],
            'developer': ['developer', 'programmer', 'engineer', 'software'],
            'researcher': ['researcher', 'academic', 'scientist', 'study']
        }

        keywords = stakeholder_keywords.get(stakeholder_type, [])
        return any(keyword in clause_text for keyword in keywords)

    def contains_obligation(self, clause: Dict[str, Any]) -> bool:
        """Check if clause contains obligations"""
        obligation_words = ['shall', 'must', 'required', 'obliged', 'responsible']
        clause_text = clause.get('content', '').lower()
        return any(word in clause_text for word in obligation_words)

    def contains_requirement(self, clause: Dict[str, Any]) -> bool:
        """Check if clause contains requirements"""
        requirement_words = ['require', 'necessary', 'mandatory', 'essential']
        clause_text = clause.get('content', '').lower()
        return any(word in clause_text for word in requirement_words)

    def contains_penalty(self, clause: Dict[str, Any]) -> bool:
        """Check if clause contains penalties"""
        penalty_words = ['penalty', 'fine', 'sanction', 'punishment', 'violation']
        clause_text = clause.get('content', '').lower()
        return any(word in clause_text for word in penalty_words)

    def contains_timeline(self, clause: Dict[str, Any]) -> bool:
        """Check if clause contains timelines"""
        timeline_words = ['within', 'by', 'deadline', 'timeline', 'period']
        clause_text = clause.get('content', '').lower()
        return any(word in clause_text for word in timeline_words)

    def calculate_impact_level(self, mention_count: int, total_clauses: int) -> str:
        """Calculate impact level based on mention frequency"""
        ratio = mention_count / total_clauses

        if ratio >= 0.3:
            return 'high'
        elif ratio >= 0.1:
            return 'medium'
        else:
            return 'low'

    async def get_regulation_data(self, regulation_id: str) -> Dict[str, Any]:
        """Get regulation data from database"""
        if not self.db_pool:
            await self.init_db()

        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM regulations WHERE id = $1",
                regulation_id
            )

        if row:
            return dict(row)
        else:
            raise ValueError(f"Regulation {regulation_id} not found")

    async def get_clause_data(self, regulation_id: str) -> List[Dict[str, Any]]:
        """Get clause data for regulation"""
        if not self.db_pool:
            await self.init_db()

        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM clauses WHERE regulation_id = $1",
                regulation_id
            )

        return [dict(row) for row in rows]

    async def publish_result(self, subject: str, data: Dict[str, Any]):
        """Publish result to NATS"""
        if self.nats_client:
            await self.nats_client.publish(subject, json.dumps(data).encode())

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()

        logger.info("Impact Worker started")

        try:
            # Keep the worker running
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Impact Worker shutting down")
        finally:
            if self.nats_client:
                await self.nats_client.close()
            if self.db_pool:
                await self.db_pool.close()


if __name__ == "__main__":
    worker = ImpactWorker()
    asyncio.run(worker.run())
