#!/usr/bin/env python3
"""
Policy Ingest Worker
Fetches, parses, and stores AI policy documents from various sources
"""

import asyncio
import json
import hashlib
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse

import aiohttp
import asyncpg
import nats
from bs4 import BeautifulSoup
from pypdf import PdfReader
import xml.etree.ElementTree as ET
import boto3
from botocore.exceptions import NoCredentialsError
import logging

# Import OpenTelemetry instrumentation
from otel_instrumentation import (
    PolicyInstrumentation,
    DatabaseInstrumentation,
    ErrorInstrumentation
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PolicyIngestWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.s3_client = None
        self.sources = self._load_sources_config()

    def _load_sources_config(self) -> List[Dict[str, Any]]:
        """Load configuration for policy sources"""
        return [
            {
                "name": "EU AI Act",
                "jurisdiction": "EU",
                "url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52021PC0206",
                "format": "html",
                "check_interval": 86400,  # Daily
            },
            {
                "name": "US AI Executive Order",
                "jurisdiction": "US",
                "url": "https://www.whitehouse.gov/briefing-room/presidential-actions/2023/10/30/executive-order-on-the-safe-secure-and-trustworthy-development-and-use-of-artificial-intelligence/",
                "format": "html",
                "check_interval": 86400,
            },
            {
                "name": "OECD AI Principles",
                "jurisdiction": "OECD",
                "url": "https://legalinstruments.oecd.org/en/instruments/OECD-LEGAL-0449",
                "format": "html",
                "check_interval": 604800,  # Weekly
            },
        ]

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

    async def fetch_document(self, url: str, format_type: str) -> Optional[Dict[str, Any]]:
        """Fetch document from URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=30) as response:
                    if response.status != 200:
                        logger.error(f"Failed to fetch {url}: HTTP {response.status}")
                        ErrorInstrumentation.trace_error("policy.fetch", Exception(f"HTTP {response.status}"), {"url": url})
                        return None

                    content = await response.read()

                    # Calculate content hash for versioning
                    content_hash = hashlib.sha256(content).hexdigest()

                    return {
                        "url": url,
                        "content": content,
                        "content_hash": content_hash,
                        "format": format_type,
                        "fetched_at": datetime.utcnow(),
                        "headers": dict(response.headers),
                    }

        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            ErrorInstrumentation.trace_error("policy.fetch", e, {"url": url})
            return None

    def parse_html(self, content: bytes, url: str) -> Dict[str, Any]:
        """Parse HTML content"""
        soup = BeautifulSoup(content, 'html.parser')

        # Extract title
        title = soup.title.string if soup.title else "Untitled Document"

        # Extract main content (simplified - would need customization per source)
        main_content = ""
        for tag in soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'article', 'section']):
            if tag.get_text().strip():
                main_content += tag.get_text() + "\n\n"

        return {
            "title": title,
            "body": main_content,
            "metadata": {
                "source_url": url,
                "parsed_at": datetime.utcnow().isoformat(),
                "content_type": "html",
            }
        }

    def parse_pdf(self, content: bytes, url: str) -> Dict[str, Any]:
        """Parse PDF content"""
        try:
            reader = PdfReader(content)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"

            return {
                "title": "PDF Document",  # Would need to extract from metadata
                "body": text,
                "metadata": {
                    "source_url": url,
                    "parsed_at": datetime.utcnow().isoformat(),
                    "content_type": "pdf",
                    "pages": len(reader.pages),
                }
            }
        except Exception as e:
            logger.error(f"Error parsing PDF: {e}")
            return {
                "title": "PDF Document",
                "body": "",
                "metadata": {
                    "source_url": url,
                    "parsed_at": datetime.utcnow().isoformat(),
                    "content_type": "pdf",
                    "error": str(e),
                }
            }

    def parse_xml(self, content: bytes, url: str) -> Dict[str, Any]:
        """Parse XML content"""
        try:
            root = ET.fromstring(content)

            # Extract text from XML (simplified)
            text = ""
            for elem in root.iter():
                if elem.text and elem.text.strip():
                    text += elem.text.strip() + "\n"

            return {
                "title": "XML Document",
                "body": text,
                "metadata": {
                    "source_url": url,
                    "parsed_at": datetime.utcnow().isoformat(),
                    "content_type": "xml",
                }
            }
        except Exception as e:
            logger.error(f"Error parsing XML: {e}")
            return {
                "title": "XML Document",
                "body": "",
                "metadata": {
                    "source_url": url,
                    "parsed_at": datetime.utcnow().isoformat(),
                    "content_type": "xml",
                    "error": str(e),
                }
            }

    async def store_to_s3(self, content: bytes, key: str, content_type: str) -> Optional[str]:
        """Store content to S3"""
        if not self.s3_client:
            return None

        try:
            bucket = os.getenv('S3_BUCKET', 'ai-policy-analyzer-documents')
            self.s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=content,
                ContentType=content_type,
            )
            return f"s3://{bucket}/{key}"
        except Exception as e:
            logger.error(f"Error storing to S3: {e}")
            return None

    async def check_existing_version(self, workspace_id: str, source_url: str, content_hash: str) -> Optional[Dict[str, Any]]:
        """Check if this version already exists"""
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT id, version, content_hash
                FROM regulations
                WHERE workspace_id = $1 AND source_url = $2
                ORDER BY version DESC
                LIMIT 1
            """, workspace_id, source_url)

            return dict(row) if row else None

    async def store_document(self, workspace_id: str, source_config: Dict[str, Any], document_data: Dict[str, Any]) -> str:
        """Store parsed document in database"""
        async with self.db_pool.acquire() as conn:
            # Check for existing version
            existing = await self.check_existing_version(
                workspace_id,
                source_config["url"],
                document_data["content_hash"]
            )

            if existing and existing["content_hash"] == document_data["content_hash"]:
                logger.info(f"Document {source_config['url']} already up to date")
                return existing["id"]

            # Determine new version number
            new_version = (existing["version"] + 1) if existing else 1

            # Store to S3 if configured
            s3_text_key = None
            if document_data.get("content"):
                s3_text_key = f"regulations/{workspace_id}/{source_config['name'].lower().replace(' ', '_')}/v{new_version}.txt"
                await self.store_to_s3(
                    document_data["content"],
                    s3_text_key,
                    "text/plain"
                )

            # Insert new regulation version
            regulation_id = await conn.fetchval("""
                INSERT INTO regulations (
                    workspace_id, title, jurisdiction, body, status,
                    version, source_url, s3_text_key, metadata
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                RETURNING id
            """,
                workspace_id,
                document_data["title"],
                source_config["jurisdiction"],
                document_data["body"],
                "published",
                new_version,
                source_config["url"],
                s3_text_key,
                json.dumps(document_data["metadata"])
            )

            # Create update record if this is a new version
            if existing:
                await conn.execute("""
                    INSERT INTO updates (
                        regulation_id, version_from, version_to,
                        changes, diff_summary, detected_at, applied_at
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                """,
                    regulation_id,
                    existing["version"],
                    new_version,
                    json.dumps({"content_hash_changed": True}),
                    f"Content updated for {source_config['name']}",
                    datetime.utcnow(),
                    datetime.utcnow()
                )

            logger.info(f"Stored regulation {regulation_id} (v{new_version})")
            return regulation_id

    async def process_source(self, workspace_id: str, source_config: Dict[str, Any]):
        """Process a single policy source"""
        logger.info(f"Processing source: {source_config['name']}")

        try:
            # Fetch document
            document = await self.fetch_document(source_config["url"], source_config["format"])
            if not document:
                return

            # Parse document based on format with tracing
            with PolicyInstrumentation.trace_policy_parse(source_config["url"], source_config["format"]):
                if source_config["format"] == "html":
                    parsed = self.parse_html(document["content"], document["url"])
                elif source_config["format"] == "pdf":
                    parsed = self.parse_pdf(document["content"], document["url"])
                elif source_config["format"] == "xml":
                    parsed = self.parse_xml(document["content"], document["url"])
                else:
                    logger.error(f"Unsupported format: {source_config['format']}")
                    return

            # Add content hash and other metadata
            parsed["content_hash"] = document["content_hash"]
            parsed["content"] = document["content"]

            # Store document with database tracing
            regulation_id = await self.store_document(workspace_id, source_config, parsed)

            # Publish event for next processing stage
            if self.nats_client:
                await self.nats_client.publish(
                    "policy.normalize",
                    json.dumps({
                        "regulation_id": regulation_id,
                        "workspace_id": workspace_id,
                        "source": source_config["name"],
                    }).encode()
                )

        except Exception as e:
            logger.error(f"Error processing source {source_config['name']}: {e}")
            ErrorInstrumentation.trace_error("policy.process_source", e, {
                "source_name": source_config['name'],
                "source_url": source_config['url'],
                "workspace_id": workspace_id
            })

    async def run_ingestion_cycle(self, workspace_id: str):
        """Run one complete ingestion cycle for all sources"""
        logger.info("Starting ingestion cycle")

        for source_config in self.sources:
            try:
                await self.process_source(workspace_id, source_config)
            except Exception as e:
                logger.error(f"Error processing {source_config['name']}: {e}")
                continue

        logger.info("Completed ingestion cycle")

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()
        await self.init_s3()

        # Get workspace ID from environment or use default
        workspace_id = os.getenv("WORKSPACE_ID", "00000000-0000-0000-0000-000000000000")

        logger.info("Policy Ingest Worker started")

        # Run initial ingestion
        await self.run_ingestion_cycle(workspace_id)

        # Set up periodic ingestion
        while True:
            await asyncio.sleep(3600)  # Check every hour
            await self.run_ingestion_cycle(workspace_id)

    async def shutdown(self):
        """Clean shutdown"""
        if self.db_pool:
            await self.db_pool.close()
        if self.nats_client:
            await self.nats_client.close()

if __name__ == "__main__":
    worker = PolicyIngestWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
