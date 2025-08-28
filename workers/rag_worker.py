#!/usr/bin/env python3
"""
RAG Worker
Handles question answering with hybrid retrieval, reranking, and citation generation
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import re
import uuid

import asyncpg
import nats
import openai
from openai import AsyncOpenAI
import tiktoken
import logging

# Import OpenTelemetry instrumentation
from otel_instrumentation import (
    RAGInstrumentation,
    DatabaseInstrumentation,
    ErrorInstrumentation
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGWorker:
    def __init__(self):
        self.db_pool: Optional[asyncpg.Pool] = None
        self.nats_client: Optional[nats.NATS] = None
        self.openai_client: Optional[AsyncOpenAI] = None
        self.encoder = tiktoken.get_encoding("cl100k_base")
        self.max_context_tokens = 4000  # Leave room for system prompt and response
        self.top_k = int(os.getenv("RAG_TOP_K", "20"))
        self.rerank_threshold = float(os.getenv("RERANK_THRESHOLD", "0.7"))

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

    async def retrieve_clauses(self, query: str, workspace_id: str, top_k: int = None) -> List[Dict[str, Any]]:
        """Retrieve relevant clauses using hybrid search"""
        if top_k is None:
            top_k = self.top_k

        try:
            async with self.db_pool.acquire() as conn:
                # First, get a sample embedding for the query
                sample_embedding = await conn.fetchval("""
                    SELECT embedding FROM clauses
                    WHERE embedding IS NOT NULL
                    LIMIT 1
                """)

                if not sample_embedding:
                    logger.warning("No embeddings available for retrieval")
                    return []

                # Generate embedding for the query
                query_embedding = await self.generate_embedding(query)
                if not query_embedding:
                    logger.warning("Failed to generate query embedding")
                    return []

                # Perform hybrid search with tracing
                results = await conn.fetch("""
                    SELECT
                        c.id,
                        c.regulation_id,
                        c.content,
                        c.section_number,
                        r.title,
                        r.jurisdiction,
                        h.vector_similarity,
                        h.keyword_similarity,
                        h.combined_score
                    FROM hybrid_search($1, $2::vector, 0.7, 0.3, $3) h
                    JOIN clauses c ON h.id = c.id
                    JOIN regulations r ON c.regulation_id = r.id
                    WHERE r.workspace_id = $4
                    ORDER BY h.combined_score DESC;
                """, query, query_embedding, top_k, workspace_id)

                results_list = [dict(row) for row in results]

                # Trace retrieval operation
                await RAGInstrumentation.trace_rag_retrieval(
                    query, len(results_list), workspace_id
                )

                return results_list

        except Exception as e:
            logger.error(f"Error in retrieve_clauses: {e}")
            ErrorInstrumentation.trace_error("rag.retrieve", e, {
                "query": query,
                "workspace_id": workspace_id
            })
            return []

    async def rerank_clauses(self, query: str, clauses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rerank clauses based on relevance to query"""
        if not clauses:
            return clauses

        # Simple reranking based on keyword matches and recency
        reranked = []

        for clause in clauses:
            score = clause.get('combined_score', 0)

            # Boost score for exact keyword matches
            query_lower = query.lower()
            content_lower = clause['content'].lower()

            if query_lower in content_lower:
                score *= 1.5

            # Boost score for section matches
            if clause.get('section_number') and query_lower in clause['section_number'].lower():
                score *= 1.3

            clause['reranked_score'] = score
            reranked.append(clause)

        # Sort by reranked score
        reranked.sort(key=lambda x: x['reranked_score'], reverse=True)

        # Filter by threshold
        filtered = [c for c in reranked if c['reranked_score'] > self.rerank_threshold]

        return filtered[:self.top_k]

    def prepare_context(self, clauses: List[Dict[str, Any]], max_tokens: int = None) -> Tuple[str, List[Dict[str, Any]]]:
        """Prepare context from retrieved clauses within token limit"""
        if max_tokens is None:
            max_tokens = self.max_context_tokens

        context_parts = []
        used_clauses = []
        total_tokens = 0

        for clause in clauses:
            # Estimate tokens for this clause
            clause_text = f"Regulation: {clause['title']}\nJurisdiction: {clause['jurisdiction']}\nSection: {clause.get('section_number', 'N/A')}\nContent: {clause['content']}\n\n"
            clause_tokens = len(self.encoder.encode(clause_text))

            if total_tokens + clause_tokens > max_tokens:
                break

            context_parts.append(clause_text)
            used_clauses.append(clause)
            total_tokens += clause_tokens

        context = "".join(context_parts)
        return context, used_clauses

    async def generate_answer(self, query: str, context: str, workspace_id: str) -> Tuple[str, float]:
        """Generate answer using OpenAI with context"""
        system_prompt = """You are an AI policy analysis assistant. Your task is to answer questions about AI regulations and policies based on the provided context.

Key requirements:
1. Answer questions using ONLY the information provided in the context
2. If the context doesn't contain relevant information, say "I don't have enough information to answer this question based on the available regulations."
3. Always cite specific clauses, sections, and regulations when providing information
4. Be precise and factual - do not make assumptions or add external knowledge
5. Structure your answer clearly and logically
6. If asked about comparisons between jurisdictions, highlight similarities and differences explicitly

Format your response using citations like: [Regulation Name, Section X]"""

        user_prompt = f"""Question: {query}

Context from AI Regulations:
{context}

Please provide a comprehensive answer based on the regulatory context provided above."""

        try:
            response = await self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=1000,
                temperature=0.1,  # Low temperature for factual responses
            )

            answer = response.choices[0].message.content
            confidence = response.choices[0].finish_reason == "stop"

            return answer, 0.9 if confidence else 0.7

        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return f"I apologize, but I encountered an error while processing your question: {str(e)}", 0.0

    def extract_citations(self, answer: str, clauses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract citations from answer and match to clauses"""
        citations = []

        # Look for patterns that might indicate citations
        citation_patterns = [
            r'Regulation: ([^\n]+)',
            r'Jurisdiction: ([^\n]+)',
            r'Section: ([^\n]+)',
        ]

        for clause in clauses:
            # Check if clause content appears in answer (simple approach)
            clause_snippets = []
            content_lower = clause['content'].lower()
            answer_lower = answer.lower()

            # Find relevant snippets from this clause in the answer
            words = clause['content'].split()
            for i in range(0, len(words), 20):  # Check every 20 words
                snippet = " ".join(words[i:i+20])
                if snippet.lower() in answer_lower:
                    clause_snippets.append(snippet)

            if clause_snippets:
                citations.append({
                    "clause_id": clause['id'],
                    "regulation_id": clause['regulation_id'],
                    "snippets": clause_snippets[:3],  # Limit to 3 snippets
                    "relevance_score": clause.get('reranked_score', clause.get('combined_score', 0.5))
                })

        return citations

    async def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text (reuse from embed_worker logic)"""
        try:
            # Truncate if too long
            tokens = self.encoder.encode(text)
            if len(tokens) > 8191:
                truncated_text = self.encoder.decode(tokens[:8191])
            else:
                truncated_text = text

            response = await self.openai_client.embeddings.create(
                input=truncated_text,
                model="text-embedding-ada-002"
            )

            return response.data[0].embedding

        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return None

    async def store_qa_session(self, workspace_id: str, user_id: str, query: str,
                              answer: str, confidence: float, citations: List[Dict[str, Any]]) -> str:
        """Store QA session and related data"""
        async with self.db_pool.acquire() as conn:
            # Create QA session
            qa_session_id = await conn.fetchval("""
                INSERT INTO qa_sessions (workspace_id, user_id, question)
                VALUES ($1, $2, $3)
                RETURNING id
            """, workspace_id, user_id, query)

            # Store answer
            answer_id = await conn.fetchval("""
                INSERT INTO answers (qa_session_id, content, confidence_score, model_version)
                VALUES ($1, $2, $3, $4)
                RETURNING id
            """, qa_session_id, answer, confidence, "gpt-4")

            # Store citations
            for citation in citations:
                await conn.execute("""
                    INSERT INTO citations (answer_id, clause_id, snippet, relevance_score)
                    VALUES ($1, $2, $3, $4)
                """, answer_id, citation['clause_id'],
                     citation['snippets'][0] if citation['snippets'] else "",
                     citation['relevance_score'])

            logger.info(f"Stored QA session {qa_session_id}")
            return qa_session_id

    async def process_question(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single question"""
        query = data.get('question', '').strip()
        workspace_id = data.get('workspace_id')
        user_id = data.get('user_id', 'anonymous')
        session_id = data.get('session_id')

        if not query or not workspace_id:
            return {
                "error": "Missing required fields: question and workspace_id",
                "status": "error"
            }

        logger.info(f"Processing question: {query[:100]}...")

        try:
            # 1. Retrieve relevant clauses
            clauses = await self.retrieve_clauses(query, workspace_id)

            if not clauses:
                answer = "I don't have enough information to answer this question based on the available regulations."
                confidence = 0.0
                citations = []
            else:
                # 2. Rerank clauses
                reranked_clauses = await self.rerank_clauses(query, clauses)

                # 3. Prepare context
                context, used_clauses = self.prepare_context(reranked_clauses)

                # 4. Generate answer
                answer, confidence = await self.generate_answer(query, context, workspace_id)

                # 5. Extract citations
                citations = self.extract_citations(answer, used_clauses)

            # 6. Store results
            qa_session_id = await self.store_qa_session(
                workspace_id, user_id, query, answer, confidence, citations
            )

            result = {
                "session_id": qa_session_id,
                "question": query,
                "answer": answer,
                "confidence": confidence,
                "citations_count": len(citations),
                "clauses_used": len(used_clauses) if 'used_clauses' in locals() else 0,
                "status": "success"
            }

            logger.info(f"Question processed successfully: {qa_session_id}")
            return result

        except Exception as e:
            logger.error(f"Error processing question: {e}")
            return {
                "error": str(e),
                "status": "error"
            }

    async def handle_message(self, msg):
        """Handle incoming NATS messages"""
        try:
            data = json.loads(msg.data.decode())

            # Process the question
            result = await self.process_question(data)

            # Publish result back
            if self.nats_client:
                await self.nats_client.publish(
                    f"qa.result.{data.get('request_id', 'unknown')}",
                    json.dumps(result).encode()
                )

        except Exception as e:
            logger.error(f"Error handling message: {e}")

    async def run(self):
        """Main worker loop"""
        await self.init_db()
        await self.init_nats()
        await self.init_openai()

        logger.info("RAG Worker started")

        # Subscribe to QA requests
        await self.nats_client.subscribe("qa.ask", cb=self.handle_message)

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
    worker = RAGWorker()

    async def main():
        try:
            await worker.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            await worker.shutdown()

    asyncio.run(main())
