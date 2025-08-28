#!/usr/bin/env python3
"""
Report Worker
Generates PDF, DOCX, CSV, and JSON reports from regulation data
"""

import asyncio
import json
import os
import sys
import io
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import base64
import uuid

import asyncpg
import nats
import boto3
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from botocore.exceptions import NoCredentialsError
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ReportWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.s3_client = None
        self.templates_dir = Path(__file__).parent / "templates"
        self.output_dir = Path(__file__).parent / "reports"
        self.output_dir.mkdir(exist_ok=True)

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

    async def init_s3(self):
        """Initialize S3 client"""
        try:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
                region_name=os.getenv('AWS_REGION', 'us-east-1')
            )
        except NoCredentialsError:
            logger.warning("AWS credentials not found, S3 functionality disabled")
            self.s3_client = None

    async def generate_pdf_report(self, data: Dict[str, Any], template_name: str = "default") -> bytes:
        """Generate PDF report from data"""
        buffer = io.BytesIO()

        # Create PDF document
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            alignment=1,  # Center
            spaceAfter=30,
        )
        story.append(Paragraph(data.get('title', 'AI Policy Report'), title_style))
        story.append(Spacer(1, 12))

        # Metadata
        if 'metadata' in data:
            meta_style = styles['Normal']
            for key, value in data['metadata'].items():
                story.append(Paragraph(f"<b>{key}:</b> {value}", meta_style))
            story.append(Spacer(1, 12))

        # Content sections
        if 'sections' in data:
            for section in data['sections']:
                # Section header
                section_style = ParagraphStyle(
                    'SectionHeader',
                    parent=styles['Heading2'],
                    fontSize=14,
                    spaceAfter=10,
                )
                story.append(Paragraph(section['title'], section_style))

                # Section content
                if 'content' in section:
                    content_style = styles['Normal']
                    if isinstance(section['content'], str):
                        story.append(Paragraph(section['content'], content_style))
                    elif isinstance(section['content'], list):
                        for item in section['content']:
                            story.append(Paragraph(f"• {item}", content_style))

                # Tables
                if 'table' in section:
                    table_data = section['table']['data']
                    table_style = TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 14),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ])
                    table = Table(table_data)
                    table.setStyle(table_style)
                    story.append(table)

                story.append(Spacer(1, 20))

        # Footer
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=8,
            alignment=1,
        )
        story.append(Spacer(1, 30))
        story.append(Paragraph("Generated by AI Policy Analyzer", footer_style))
        story.append(Paragraph(f"Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}", footer_style))

        # Build PDF
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()

    async def generate_docx_report(self, data: Dict[str, Any], template_name: str = "default") -> bytes:
        """Generate DOCX report from data"""
        doc = Document()

        # Title
        title = doc.add_heading(data.get('title', 'AI Policy Report'), 0)
        title.alignment = WD_ALIGN_PARAGRAPH

        # Metadata
        if 'metadata' in data:
            doc.add_heading('Report Information', level=1)
            for key, value in data['metadata'].items():
                doc.add_paragraph(f"{key}: {value}", style='List Bullet')
            doc.add_paragraph()

        # Content sections
        if 'sections' in data:
            for section in data['sections']:
                doc.add_heading(section['title'], level=1)

                if 'content' in section:
                    if isinstance(section['content'], str):
                        doc.add_paragraph(section['content'])
                    elif isinstance(section['content'], list):
                        for item in section['content']:
                            doc.add_paragraph(item, style='List Bullet')

                # Tables
                if 'table' in section:
                    table_data = section['table']['data']
                    if table_data:
                        table = doc.add_table(rows=len(table_data), cols=len(table_data[0]))

                        # Add table data
                        for i, row in enumerate(table_data):
                            for j, cell in enumerate(row):
                                table.cell(i, j).text = str(cell)

                        # Style table
                        table.style = 'Table Grid'

                doc.add_paragraph()

        # Footer
        doc.add_paragraph()
        doc.add_paragraph("Generated by AI Policy Analyzer", style='Intense Quote')
        doc.add_paragraph(f"Generated on: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")

        # Save to buffer
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()

    async def generate_csv_export(self, data: Dict[str, Any]) -> bytes:
        """Generate CSV export from data"""
        if 'sections' not in data:
            return b""

        all_data = []

        for section in data['sections']:
            if 'table' in section:
                table_data = section['table']['data']
                if table_data:
                    # Add section header
                    all_data.append([section['title']])
                    all_data.append([])  # Empty row

                    # Add table data
                    all_data.extend(table_data)
                    all_data.append([])  # Empty row

        # Convert to CSV
        csv_content = ""
        for row in all_data:
            csv_content += ",".join(str(cell) for cell in row) + "\n"

        return csv_content.encode('utf-8')

    async def generate_json_bundle(self, workspace_id: str, regulation_ids: Optional[List[str]] = None) -> bytes:
        """Generate comprehensive JSON bundle"""
        async with self.db_pool.acquire() as conn:
            # Get regulations
            regulations_query = """
                SELECT id, title, jurisdiction, status, version, source_url, metadata, created_at
                FROM regulations
                WHERE workspace_id = $1
            """
            params = [workspace_id]

            if regulation_ids:
                regulations_query += " AND id = ANY($2)"
                params.append(regulation_ids)

            regulations = await conn.fetch(regulations_query, *params)

            # Get clauses for each regulation
            bundle_data = {
                "metadata": {
                    "generated_at": datetime.utcnow().isoformat(),
                    "workspace_id": workspace_id,
                    "generator": "AI Policy Analyzer",
                    "version": "1.0"
                },
                "regulations": []
            }

            for reg in regulations:
                reg_data = dict(reg)
                reg_data['created_at'] = reg_data['created_at'].isoformat()

                # Get clauses
                clauses = await conn.fetch("""
                    SELECT id, section_number, title, content, topics, ontology_tags, metadata, created_at
                    FROM clauses
                    WHERE regulation_id = $1
                    ORDER BY section_number, created_at
                """, reg['id'])

                reg_data['clauses'] = []
                for clause in clauses:
                    clause_data = dict(clause)
                    clause_data['created_at'] = clause_data['created_at'].isoformat()
                    reg_data['clauses'].append(clause_data)

                # Get comparisons if available
                comparisons = await conn.fetch("""
                    SELECT
                        c.id, c.similarity_score, c.differences, c.alignment_notes,
                        r2.title as target_title, r2.jurisdiction as target_jurisdiction
                    FROM comparisons c
                    JOIN regulations r2 ON c.target_clause_id IN (
                        SELECT id FROM clauses WHERE regulation_id = r2.id
                    )
                    WHERE c.source_clause_id IN (
                        SELECT id FROM clauses WHERE regulation_id = $1
                    )
                """, reg['id'])

                reg_data['comparisons'] = [dict(comp) for comp in comparisons]
                bundle_data['regulations'].append(reg_data)

        return json.dumps(bundle_data, indent=2, ensure_ascii=False).encode('utf-8')

    async def store_report_to_s3(self, content: bytes, filename: str, content_type: str) -> Optional[str]:
        """Store report to S3 and return signed URL"""
        if not self.s3_client:
            return None

        try:
            bucket = os.getenv('S3_BUCKET', 'ai-policy-analyzer-exports')
            key = f"reports/{datetime.utcnow().strftime('%Y%m%d')}/{filename}"

            self.s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=content,
                ContentType=content_type,
            )

            # Generate signed URL (expires in 24 hours)
            signed_url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': bucket, 'Key': key},
                ExpiresIn=86400
            )

            return signed_url

        except Exception as e:
            logger.error(f"Error storing report to S3: {e}")
            return None

    async def generate_compliance_report(self, workspace_id: str, regulation_ids: List[str]) -> Dict[str, Any]:
        """Generate compliance report for specific regulations"""
        async with self.db_pool.acquire() as conn:
            # Get regulation details
            regulations = await conn.fetch("""
                SELECT id, title, jurisdiction, status, effective_date
                FROM regulations
                WHERE id = ANY($1) AND workspace_id = $2
            """, regulation_ids, workspace_id)

            # Get compliance-related clauses
            compliance_clauses = await conn.fetch("""
                SELECT
                    c.id, c.section_number, c.title, c.content,
                    r.title as regulation_title, r.jurisdiction,
                    c.topics, c.ontology_tags
                FROM clauses c
                JOIN regulations r ON c.regulation_id = r.id
                WHERE r.id = ANY($1) AND r.workspace_id = $2
                AND (c.topics && ARRAY['compliance', 'enforcement', 'certification']::text[]
                     OR c.ontology_tags && ARRAY['compliance_monitoring', 'enforcement']::text[])
                ORDER BY r.jurisdiction, c.section_number
            """, regulation_ids, workspace_id)

        # Structure the report
        report_data = {
            "title": "AI Compliance Report",
            "metadata": {
                "workspace_id": workspace_id,
                "regulations_count": len(regulations),
                "generated_at": datetime.utcnow().isoformat(),
                "report_type": "compliance"
            },
            "sections": []
        }

        # Group by jurisdiction
        by_jurisdiction = {}
        for clause in compliance_clauses:
            jur = clause['jurisdiction']
            if jur not in by_jurisdiction:
                by_jurisdiction[jur] = []
            by_jurisdiction[jur].append(dict(clause))

        # Create sections for each jurisdiction
        for jurisdiction, clauses in by_jurisdiction.items():
            section = {
                "title": f"{jurisdiction} Compliance Requirements",
                "content": [
                    f"**{clause['section_number']}**: {clause['title'] or 'Untitled'}"
                    for clause in clauses[:10]  # Limit for summary
                ]
            }

            if len(clauses) > 10:
                section["content"].append(f"... and {len(clauses) - 10} more clauses")

            report_data["sections"].append(section)

        return report_data

    async def generate_comparison_report(self, workspace_id: str, comparison_ids: List[str]) -> Dict[str, Any]:
        """Generate comparison report"""
        async with self.db_pool.acquire() as conn:
            # Get comparison data
            comparisons = await conn.fetch("""
                SELECT
                    c.id, c.similarity_score, c.alignment_notes,
                    r1.title as source_title, r1.jurisdiction as source_jurisdiction,
                    r2.title as target_title, r2.jurisdiction as target_jurisdiction,
                    c1.content as source_content, c2.content as target_content
                FROM comparisons c
                JOIN clauses c1 ON c.source_clause_id = c1.id
                JOIN clauses c2 ON c.target_clause_id = c2.id
                JOIN regulations r1 ON c1.regulation_id = r1.id
                JOIN regulations r2 ON c2.regulation_id = r2.id
                WHERE c.id = ANY($1)
                ORDER BY c.similarity_score DESC
            """, comparison_ids)

        report_data = {
            "title": "Regulation Comparison Report",
            "metadata": {
                "workspace_id": workspace_id,
                "comparisons_count": len(comparisons),
                "generated_at": datetime.utcnow().isoformat(),
                "report_type": "comparison"
            },
            "sections": [
                {
                    "title": "Comparison Summary",
                    "table": {
                        "data": [
                            ["Source Regulation", "Target Regulation", "Similarity Score", "Category"],
                            *[
                                [
                                    f"{comp['source_title']} ({comp['source_jurisdiction']})",
                                    f"{comp['target_title']} ({comp['target_jurisdiction']})",
                                    f"{comp['similarity_score']:.3f}",
                                    comp['alignment_notes']['similarity_category']
                                ]
                                for comp in comparisons
                            ]
                        ]
                    }
                }
            ]
        }

        return report_data

    async def process_report_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Process a report generation request"""
        report_type = request.get('type', 'compliance')
        workspace_id = request.get('workspace_id')
        format_type = request.get('format', 'pdf')
        regulation_ids = request.get('regulation_ids', [])
        comparison_ids = request.get('comparison_ids', [])

        if not workspace_id:
            return {"error": "workspace_id is required"}

        try:
            # Generate report data based on type
            if report_type == 'compliance':
                report_data = await self.generate_compliance_report(workspace_id, regulation_ids)
            elif report_type == 'comparison':
                report_data = await self.generate_comparison_report(workspace_id, comparison_ids)
            else:
                return {"error": f"Unknown report type: {report_type}"}

            # Generate report in requested format
            if format_type == 'pdf':
                content = await self.generate_pdf_report(report_data)
                content_type = 'application/pdf'
                extension = 'pdf'
            elif format_type == 'docx':
                content = await self.generate_docx_report(report_data)
                content_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
                extension = 'docx'
            elif format_type == 'csv':
                content = await self.generate_csv_export(report_data)
                content_type = 'text/csv'
                extension = 'csv'
            elif format_type == 'json':
                content = await self.generate_json_bundle(workspace_id, regulation_ids)
                content_type = 'application/json'
                extension = 'json'
            else:
                return {"error": f"Unknown format: {format_type}"}

            # Generate filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{report_type}_report_{timestamp}.{extension}"

            # Store to S3 if configured
            download_url = await self.store_report_to_s3(content, filename, content_type)

            # Store report metadata in database
            report_id = await self.store_report_metadata(
                workspace_id, report_type, format_type, filename, download_url
            )

            return {
                "report_id": report_id,
                "filename": filename,
                "download_url": download_url,
                "content_type": content_type,
                "size_bytes": len(content),
                "status": "completed"
            }

        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return {"error": str(e)}

    async def store_report_metadata(self, workspace_id: str, report_type: str,
                                  format_type: str, filename: str, download_url: Optional[str]) -> str:
        """Store report metadata in database"""
        async with self.db_pool.acquire() as conn:
            report_id = str(uuid.uuid4())

            await conn.execute("""
                INSERT INTO reports (
                    id, workspace_id, type, format, filename, download_url,
                    size_bytes, status, created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            """,
                report_id, workspace_id, report_type, format_type, filename,
                download_url, 0, 'completed', datetime.utcnow()
            )

            return report_id

    async def handle_message(self, msg):
        """Handle incoming NATS messages"""
        try:
            data = json.loads(msg.data.decode())
            result = await self.process_report_request(data)

            # Publish result back
            if self.nats_client:
                await self.nats_client.publish(
                    f"report.result.{data.get('request_id', 'unknown')}",
                    json.dumps(result).encode()
                )

        except Exception as e:
            logger.error(f"Error handling report message: {e}")

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()
        await self.init_s3()

        logger.info("Report Worker started")

        # Subscribe to report requests
        await self.nats_client.subscribe("report.generate", cb=self.handle_message)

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
    worker = ReportWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
