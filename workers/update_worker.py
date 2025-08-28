#!/usr/bin/env python3
"""
Update Worker
Monitors regulation sources for updates and detects changes
"""

import asyncio
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import logging
import hashlib
import difflib

import asyncpg
import nats
import aiohttp
import feedparser
from bs4 import BeautifulSoup
import re

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UpdateWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.http_session: Optional[aiohttp.ClientSession] = None
        self.check_interval = int(os.getenv("UPDATE_CHECK_INTERVAL", "3600"))  # 1 hour
        self.sources = self.load_sources_config()

    def load_sources_config(self) -> List[Dict[str, Any]]:
        """Load configuration for regulation sources to monitor"""
        return [
            {
                'name': 'EU AI Act',
                'url': 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689',
                'type': 'webpage',
                'jurisdiction': 'EU',
                'check_interval': 3600  # 1 hour
            },
            {
                'name': 'US AI Regulations',
                'url': 'https://www.congress.gov/rss/most-viewed',
                'type': 'rss',
                'jurisdiction': 'US',
                'check_interval': 7200  # 2 hours
            },
            {
                'name': 'UK AI Regulations',
                'url': 'https://www.gov.uk/government/publications.rss',
                'type': 'rss',
                'jurisdiction': 'UK',
                'check_interval': 7200  # 2 hours
            }
        ]

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

        # Subscribe to update requests
        await self.nats_client.subscribe("update.check", cb=self.handle_update_check)
        await self.nats_client.subscribe("update.source_add", cb=self.handle_add_source)

    async def init_http(self):
        """Initialize HTTP client"""
        self.http_session = aiohttp.ClientSession(
            headers={
                'User-Agent': 'AI Policy Analyzer Update Worker/1.0'
            }
        )

    async def handle_update_check(self, msg):
        """Handle manual update check requests"""
        try:
            data = json.loads(msg.data.decode())
            logger.info(f"Processing manual update check: {data}")

            source_name = data.get('source_name')
            if source_name:
                await self.check_source_updates(source_name)
            else:
                await self.check_all_sources()

            await self.publish_result("update.check_completed", {"status": "success"})

        except Exception as e:
            logger.error(f"Error processing update check: {e}")
            await self.publish_result("update.check_error", {"error": str(e)})

    async def handle_add_source(self, msg):
        """Handle requests to add new sources"""
        try:
            data = json.loads(msg.data.decode())
            logger.info(f"Adding new source: {data}")

            # Add to sources list
            self.sources.append(data)

            # Test the source
            test_result = await self.test_source(data)
            if test_result['success']:
                await self.publish_result("update.source_added", {
                    "source": data['name'],
                    "status": "success"
                })
            else:
                await self.publish_result("update.source_error", {
                    "source": data['name'],
                    "error": test_result['error']
                })

        except Exception as e:
            logger.error(f"Error adding source: {e}")
            await self.publish_result("update.source_error", {"error": str(e)})

    async def check_all_sources(self):
        """Check all configured sources for updates"""
        logger.info(f"Checking {len(self.sources)} sources for updates")

        for source in self.sources:
            try:
                await self.check_source_updates(source['name'])
                await asyncio.sleep(1)  # Brief pause between checks
            except Exception as e:
                logger.error(f"Error checking source {source['name']}: {e}")

    async def check_source_updates(self, source_name: str):
        """Check specific source for updates"""
        source = next((s for s in self.sources if s['name'] == source_name), None)
        if not source:
            raise ValueError(f"Source {source_name} not found")

        logger.info(f"Checking updates for {source_name}")

        if source['type'] == 'webpage':
            await self.check_webpage_source(source)
        elif source['type'] == 'rss':
            await self.check_rss_source(source)
        elif source['type'] == 'api':
            await self.check_api_source(source)
        else:
            logger.warning(f"Unknown source type: {source['type']}")

    async def check_webpage_source(self, source: Dict[str, Any]):
        """Check webpage source for updates"""
        try:
            async with self.http_session.get(source['url']) as response:
                if response.status != 200:
                    logger.warning(f"Failed to fetch {source['url']}: {response.status}")
                    return

                html_content = await response.text()
                soup = BeautifulSoup(html_content, 'html.parser')

                # Extract relevant content (this would be customized per source)
                title = soup.find('title').text if soup.find('title') else source['name']
                last_modified = response.headers.get('last-modified')

                # Calculate content hash
                content_hash = hashlib.sha256(html_content.encode()).hexdigest()

                # Check if content has changed
                await self.check_content_change(source, content_hash, {
                    'title': title,
                    'last_modified': last_modified,
                    'content_length': len(html_content),
                    'url': source['url']
                })

        except Exception as e:
            logger.error(f"Error checking webpage source {source['name']}: {e}")

    async def check_rss_source(self, source: Dict[str, Any]):
        """Check RSS source for updates"""
        try:
            async with self.http_session.get(source['url']) as response:
                if response.status != 200:
                    logger.warning(f"Failed to fetch RSS {source['url']}: {response.status}")
                    return

                rss_content = await response.text()
                feed = feedparser.parse(rss_content)

                # Process feed entries
                for entry in feed.entries[:10]:  # Check latest 10 entries
                    entry_data = {
                        'title': entry.title,
                        'link': entry.link,
                        'published': entry.published if hasattr(entry, 'published') else None,
                        'summary': entry.summary if hasattr(entry, 'summary') else None
                    }

                    # Check if this entry represents a significant update
                    await self.process_feed_entry(source, entry_data)

        except Exception as e:
            logger.error(f"Error checking RSS source {source['name']}: {e}")

    async def check_api_source(self, source: Dict[str, Any]):
        """Check API source for updates"""
        try:
            async with self.http_session.get(source['url']) as response:
                if response.status != 200:
                    logger.warning(f"Failed to fetch API {source['url']}: {response.status}")
                    return

                api_data = await response.json()

                # Process API response (customized per API)
                await self.process_api_response(source, api_data)

        except Exception as e:
            logger.error(f"Error checking API source {source['name']}: {e}")

    async def check_content_change(self, source: Dict[str, Any],
                                 content_hash: str, metadata: Dict[str, Any]):
        """Check if content has changed since last check"""
        # Get last known hash from database
        last_hash = await self.get_last_content_hash(source['name'])

        if last_hash != content_hash:
            logger.info(f"Content change detected for {source['name']}")

            # Calculate diff if we have previous content
            diff_info = None
            if last_hash:
                diff_info = await self.calculate_content_diff(source['name'], content_hash)

            # Create update record
            update_record = {
                'source_name': source['name'],
                'update_type': 'content_change',
                'old_hash': last_hash,
                'new_hash': content_hash,
                'metadata': metadata,
                'diff_info': diff_info,
                'detected_at': datetime.now().isoformat()
            }

            # Store update record
            await self.store_update_record(update_record)

            # Update last hash
            await self.update_content_hash(source['name'], content_hash)

            # Notify about update
            await self.publish_result("update.detected", update_record)

        else:
            logger.debug(f"No content change for {source['name']}")

    async def calculate_content_diff(self, source_name: str, new_hash: str) -> Dict[str, Any]:
        """Calculate diff information between old and new content"""
        # This would retrieve old content and calculate detailed diff
        # For now, return basic diff info
        return {
            'has_significant_changes': True,
            'change_summary': 'Content has been modified',
            'estimated_change_percentage': 15.5
        }

    async def process_feed_entry(self, source: Dict[str, Any], entry_data: Dict[str, Any]):
        """Process individual RSS feed entry"""
        # Check if this entry is relevant and represents an update
        if self.is_relevant_entry(entry_data):
            update_record = {
                'source_name': source['name'],
                'update_type': 'feed_entry',
                'entry_data': entry_data,
                'detected_at': datetime.now().isoformat()
            }

            await self.store_update_record(update_record)
            await self.publish_result("update.feed_entry", update_record)

    async def process_api_response(self, source: Dict[str, Any], api_data: Dict[str, Any]):
        """Process API response for updates"""
        # Check if API response indicates updates
        if self.has_api_updates(api_data):
            update_record = {
                'source_name': source['name'],
                'update_type': 'api_update',
                'api_data': api_data,
                'detected_at': datetime.now().isoformat()
            }

            await self.store_update_record(update_record)
            await self.publish_result("update.api_change", update_record)

    def is_relevant_entry(self, entry_data: Dict[str, Any]) -> bool:
        """Check if RSS entry is relevant for AI policy updates"""
        title = entry_data.get('title', '').lower()
        summary = entry_data.get('summary', '').lower()

        relevant_keywords = [
            'ai', 'artificial intelligence', 'machine learning',
            'algorithm', 'automation', 'regulation', 'policy',
            'data protection', 'privacy', 'gdpr'
        ]

        text_to_check = f"{title} {summary}"
        return any(keyword in text_to_check for keyword in relevant_keywords)

    def has_api_updates(self, api_data: Dict[str, Any]) -> bool:
        """Check if API response contains updates"""
        # This would be customized based on the specific API structure
        return api_data.get('has_updates', False)

    async def get_last_content_hash(self, source_name: str) -> Optional[str]:
        """Get last known content hash for source"""
        if not self.db_pool:
            return None

        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT content_hash FROM source_content_hashes WHERE source_name = $1",
                source_name
            )

        return row['content_hash'] if row else None

    async def update_content_hash(self, source_name: str, content_hash: str):
        """Update content hash for source"""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO source_content_hashes (source_name, content_hash, updated_at)
                VALUES ($1, $2, NOW())
                ON CONFLICT (source_name)
                DO UPDATE SET content_hash = $2, updated_at = NOW()
                """,
                source_name, content_hash
            )

    async def store_update_record(self, update_record: Dict[str, Any]):
        """Store update record in database"""
        if not self.db_pool:
            return

        async with self.db_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO updates (
                    source_name, update_type, metadata, detected_at
                ) VALUES ($1, $2, $3, $4)
                """,
                update_record['source_name'],
                update_record['update_type'],
                json.dumps(update_record),
                datetime.now()
            )

    async def test_source(self, source: Dict[str, Any]) -> Dict[str, Any]:
        """Test if a source is accessible and valid"""
        try:
            if source['type'] == 'webpage':
                async with self.http_session.get(source['url']) as response:
                    return {
                        'success': response.status == 200,
                        'status_code': response.status,
                        'content_length': len(await response.text())
                    }
            elif source['type'] == 'rss':
                async with self.http_session.get(source['url']) as response:
                    rss_content = await response.text()
                    feed = feedparser.parse(rss_content)
                    return {
                        'success': response.status == 200 and len(feed.entries) > 0,
                        'status_code': response.status,
                        'entries_count': len(feed.entries)
                    }
            else:
                return {'success': False, 'error': f"Unsupported source type: {source['type']}"}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    async def publish_result(self, subject: str, data: Dict[str, Any]):
        """Publish result to NATS"""
        if self.nats_client:
            await self.nats_client.publish(subject, json.dumps(data).encode())

    async def run_scheduled_checks(self):
        """Run periodic checks for all sources"""
        while True:
            try:
                await self.check_all_sources()
                logger.info(f"Sleeping for {self.check_interval} seconds")
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in scheduled checks: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()
        await self.init_http()

        logger.info("Update Worker started")

        try:
            # Start scheduled checks in background
            asyncio.create_task(self.run_scheduled_checks())

            # Keep the worker running
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            logger.info("Update Worker shutting down")
        finally:
            if self.http_session:
                await self.http_session.close()
            if self.nats_client:
                await self.nats_client.close()
            if self.db_pool:
                await self.db_pool.close()


if __name__ == "__main__":
    worker = UpdateWorker()
    asyncio.run(worker.run())
