#!/usr/bin/env python3
"""
Embed Worker
Generates embeddings for clauses using OpenAI's text-embedding-ada-002
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import time

import asyncpg
import nats
import openai
from openai import AsyncOpenAI
import tiktoken
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmbedWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.openai_client: Optional[AsyncOpenAI] = None
        self.encoder = tiktoken.get_encoding("cl100k_base")  # GPT-3.5/4 tokenizer
        self.batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "10"))
        self.max_tokens = 8191  # OpenAI's text-embedding-ada-002 limit

    async def init_db(self):
        """Initialize database connection pool"""
        db_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/ai_policy_analyzer")
        self.db_pool = await asyncpg.create_pool(db_url, min_size=1, max_size=10)

    async def init_nats(self):
        """Initialize NATS client"""
        nats_url = os.getenv("NATS_URL", "nats://localhost:4222")
        self.nats_client = await nats.connect(nats_url)

    async def init_openai(self):
        """Initialize OpenAI client"""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")

        self.openai_client = AsyncOpenAI(api_key=api_key)

    def truncate_text(self, text: str, max_tokens: int = None) -> str:
        """Truncate text to fit within token limit"""
        if max_tokens is None:
            max_tokens = self.max_tokens

        tokens = self.encoder.encode(text)
        if len(tokens) <= max_tokens:
            return text

        # Truncate to max_tokens, leaving room for some buffer
        truncated_tokens = tokens[:max_tokens - 100]
        return self.encoder.decode(truncated_tokens)

    def chunk_text(self, text: str, chunk_size: int = 1000) -> List[str]:
        """Split text into chunks for embedding"""
        tokens = self.encoder.encode(text)
        chunks = []

        for i in range(0, len(tokens), chunk_size):
            chunk_tokens = tokens[i:i + chunk_size]
            chunk_text = self.encoder.decode(chunk_tokens)
            chunks.append(chunk_text)

        return chunks

    async def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text using OpenAI"""
        try:
            # Truncate if too long
            truncated_text = self.truncate_text(text)

            response = await self.openai_client.embeddings.create(
                input=truncated_text,
                model="text-embedding-ada-002",
                encoding_format="float"
            )

            return response.data[0].embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return None

    async def generate_embeddings_batch(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts in batch"""
        try:
            # Truncate all texts
            truncated_texts = [self.truncate_text(text) for text in texts]

            response = await self.openai_client.embeddings.create(
                input=truncated_texts,
                model="text-embedding-ada-002",
                encoding_format="float"
            )

            return [data.embedding for data in response.data]

        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            return [None] * len(texts)

    async def store_embedding(self, clause_id: str, embedding: List[float], chunk_index: int = 0):
        """Store embedding in database"""
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE clauses
                SET embedding = $1,
                    updated_at = NOW()
                WHERE id = $2
            """, embedding, clause_id)

            logger.debug(f"Stored embedding for clause {clause_id}")

    async def process_clause(self, clause_id: str):
        """Process a single clause for embedding"""
        async with self.db_pool.acquire() as conn:
            # Get clause content
            clause = await conn.fetchrow("""
                SELECT content, embedding
                FROM clauses
                WHERE id = $1
            """, clause_id)

            if not clause:
                logger.error(f"Clause {clause_id} not found")
                return

            # Skip if already has embedding
            if clause['embedding'] is not None:
                logger.debug(f"Clause {clause_id} already has embedding")
                return

            content = clause['content']
            if not content or not content.strip():
                logger.warning(f"Clause {clause_id} has empty content")
                return

            # Check content length
            token_count = len(self.encoder.encode(content))

            if token_count > self.max_tokens:
                # Split into chunks and embed each chunk
                chunks = self.chunk_text(content, chunk_size=1000)
                logger.info(f"Clause {clause_id} split into {len(chunks)} chunks")

                for i, chunk in enumerate(chunks):
                    embedding = await self.generate_embedding(chunk)
                    if embedding:
                        # For now, store the first chunk's embedding
                        # In a more sophisticated approach, we might store multiple embeddings
                        if i == 0:
                            await self.store_embedding(clause_id, embedding, i)
                        break  # Only store first chunk for now
            else:
                # Generate single embedding
                embedding = await self.generate_embedding(content)
                if embedding:
                    await self.store_embedding(clause_id, embedding)

    async def process_regulation_clauses(self, regulation_id: str):
        """Process all clauses for a regulation"""
        logger.info(f"Processing embeddings for regulation {regulation_id}")

        async with self.db_pool.acquire() as conn:
            # Get all clause IDs for this regulation
            clause_ids = await conn.fetchval("""
                SELECT array_agg(id)
                FROM clauses
                WHERE regulation_id = $1 AND embedding IS NULL
            """, regulation_id)

            if not clause_ids:
                logger.info(f"No clauses without embeddings for regulation {regulation_id}")
                return

            logger.info(f"Found {len(clause_ids)} clauses to embed for regulation {regulation_id}")

            # Process clauses in batches
            for i in range(0, len(clause_ids), self.batch_size):
                batch_ids = clause_ids[i:i + self.batch_size]

                # Process batch concurrently
                tasks = [self.process_clause(clause_id) for clause_id in batch_ids]
                await asyncio.gather(*tasks)

                # Small delay to respect rate limits
                await asyncio.sleep(0.1)

            logger.info(f"Completed embedding generation for regulation {regulation_id}")

            # Publish event for indexing
            if self.nats_client:
                await self.nats_client.publish(
                    "rag.index",
                    json.dumps({
                        "regulation_id": regulation_id,
                        "embedded_clauses": len(clause_ids),
                    }).encode()
                )

    async def handle_message(self, msg):
        """Handle incoming NATS messages"""
        try:
            data = json.loads(msg.data.decode())
            regulation_id = data.get('regulation_id')

            if regulation_id:
                await self.process_regulation_clauses(regulation_id)
            else:
                logger.error("Invalid message data: missing regulation_id")

        except Exception as e:
            logger.error(f"Error handling message: {e}")

    async def run_maintenance_cycle(self):
        """Run maintenance cycle to process any missed clauses"""
        logger.info("Running embedding maintenance cycle")

        try:
            async with self.db_pool.acquire() as conn:
                # Find regulations with clauses that need embedding
                regulations = await conn.fetch("""
                    SELECT DISTINCT r.id, r.title, COUNT(c.id) as clause_count
                    FROM regulations r
                    JOIN clauses c ON r.id = c.regulation_id
                    WHERE c.embedding IS NULL
                    GROUP BY r.id, r.title
                    ORDER BY clause_count DESC
                    LIMIT 10
                """)

                for regulation in regulations:
                    logger.info(f"Processing regulation {regulation['title']} ({regulation['clause_count']} clauses)")
                    await self.process_regulation_clauses(regulation['id'])

        except Exception as e:
            logger.error(f"Error in maintenance cycle: {e}")

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()
        await self.init_openai()

        logger.info("Embed Worker started")

        # Subscribe to embedding events
        await self.nats_client.subscribe("index.upsert", cb=self.handle_message)

        # Run initial maintenance cycle
        await self.run_maintenance_cycle()

        # Run maintenance cycles periodically
        maintenance_interval = int(os.getenv("MAINTENANCE_INTERVAL", "3600"))  # Default 1 hour

        while True:
            await asyncio.sleep(maintenance_interval)
            await self.run_maintenance_cycle()

    async def shutdown(self):
        """Clean shutdown"""
        if self.db_pool:
            await self.db_pool.close()
        if self.nats_client:
            await self.nats_client.close()

if __name__ == "__main__":
    worker = EmbedWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
