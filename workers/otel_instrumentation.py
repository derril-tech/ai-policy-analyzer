#!/usr/bin/env python3
"""
OpenTelemetry Instrumentation
Provides tracing and metrics for AI Policy Analyzer operations
"""

import os
import sys
from typing import Optional, Dict, Any
from contextlib import contextmanager
import time
import functools

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.semconv.resource import ResourceAttributes
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter

# Initialize OpenTelemetry
resource = Resource.create({
    ResourceAttributes.SERVICE_NAME: "ai-policy-analyzer",
    ResourceAttributes.SERVICE_VERSION: "1.0.0",
})

# Trace provider
trace_provider = TracerProvider(resource=resource)
trace.set_tracer_provider(trace_provider)

# Metrics provider
metric_reader = PeriodicExportingMetricReader(
    exporter=OTLPMetricExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
        insecure=True,
    ),
    export_interval_millis=10000,  # Export every 10 seconds
)
meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
metrics.set_meter_provider(meter_provider)

# Get tracer and meter
tracer = trace.get_tracer(__name__)
meter = metrics.get_meter(__name__)

# Metrics
request_counter = meter.create_counter(
    name="ai_policy_requests_total",
    description="Total number of requests",
    unit="1"
)

request_duration = meter.create_histogram(
    name="ai_policy_request_duration_seconds",
    description="Request duration in seconds",
    unit="s"
)

error_counter = meter.create_counter(
    name="ai_policy_errors_total",
    description="Total number of errors",
    unit="1"
)

# Operation-specific metrics
policy_parse_counter = meter.create_counter(
    name="policy_parse_operations_total",
    description="Total policy parsing operations",
    unit="1"
)

clause_split_counter = meter.create_counter(
    name="clause_split_operations_total",
    description="Total clause splitting operations",
    unit="1"
)

rag_retrieve_counter = meter.create_counter(
    name="rag_retrieve_operations_total",
    description="Total RAG retrieval operations",
    unit="1"
)

compare_run_counter = meter.create_counter(
    name="compare_run_operations_total",
    description="Total comparison operations",
    unit="1"
)

update_check_counter = meter.create_counter(
    name="update_check_operations_total",
    description="Total update check operations",
    unit="1"
)

def init_tracing():
    """Initialize tracing with OTLP exporter"""
    otlp_exporter = OTLPSpanExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
        insecure=True,
    )

    span_processor = BatchSpanProcessor(otlp_exporter)
    trace_provider.add_span_processor(span_processor)

    print("OpenTelemetry tracing initialized")

@contextmanager
def traced_operation(operation_name: str, attributes: Optional[Dict[str, Any]] = None):
    """Context manager for tracing operations"""
    with tracer.start_as_current_span(operation_name) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)

        start_time = time.time()
        try:
            yield span
            span.set_status(trace.Status(trace.StatusCode.OK))
        except Exception as e:
            span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise
        finally:
            duration = time.time() - start_time
            request_duration.record(duration, {
                "operation": operation_name,
                **(attributes or {})
            })

def traced_function(operation_name: str, attributes: Optional[Dict[str, Any]] = None):
    """Decorator for tracing functions"""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            with traced_operation(operation_name, attributes):
                return await func(*args, **kwargs)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            with traced_operation(operation_name, attributes):
                return func(*args, **kwargs)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator

class PolicyInstrumentation:
    """Instrumentation for policy parsing operations"""

    @staticmethod
    @traced_function("policy.parse")
    async def trace_policy_parse(source_url: str, format_type: str):
        """Trace policy parsing operation"""
        policy_parse_counter.add(1, {
            "source_url": source_url,
            "format": format_type
        })

    @staticmethod
    @traced_function("policy.parse.batch")
    async def trace_batch_policy_parse(count: int, jurisdiction: str):
        """Trace batch policy parsing"""
        policy_parse_counter.add(count, {
            "operation": "batch",
            "jurisdiction": jurisdiction
        })

class ClauseInstrumentation:
    """Instrumentation for clause splitting operations"""

    @staticmethod
    @traced_function("clause.split")
    async def trace_clause_split(regulation_id: str, clause_count: int):
        """Trace clause splitting operation"""
        clause_split_counter.add(1, {
            "regulation_id": regulation_id,
            "clauses_generated": clause_count
        })

    @staticmethod
    @traced_function("clause.ontology.map")
    async def trace_ontology_mapping(regulation_id: str, terms_mapped: int):
        """Trace ontology mapping operation"""
        clause_split_counter.add(1, {
            "operation": "ontology_mapping",
            "regulation_id": regulation_id,
            "terms_mapped": terms_mapped
        })

class RAGInstrumentation:
    """Instrumentation for RAG operations"""

    @staticmethod
    @traced_function("rag.retrieve")
    async def trace_rag_retrieval(query: str, clauses_returned: int, workspace_id: str):
        """Trace RAG retrieval operation"""
        rag_retrieve_counter.add(1, {
            "query_length": len(query),
            "clauses_returned": clauses_returned,
            "workspace_id": workspace_id
        })

    @staticmethod
    @traced_function("rag.generate")
    async def trace_answer_generation(query: str, model: str, tokens_used: int):
        """Trace answer generation"""
        rag_retrieve_counter.add(1, {
            "operation": "answer_generation",
            "model": model,
            "tokens_used": tokens_used,
            "query_length": len(query)
        })

    @staticmethod
    @traced_function("rag.citation.extract")
    async def trace_citation_extraction(answer_id: str, citations_found: int):
        """Trace citation extraction"""
        rag_retrieve_counter.add(1, {
            "operation": "citation_extraction",
            "answer_id": answer_id,
            "citations_found": citations_found
        })

class CompareInstrumentation:
    """Instrumentation for comparison operations"""

    @staticmethod
    @traced_function("compare.run")
    async def trace_comparison_run(
        workspace_id: str,
        source_regulations: int,
        target_regulations: int,
        comparisons_generated: int
    ):
        """Trace comparison operation"""
        compare_run_counter.add(1, {
            "workspace_id": workspace_id,
            "source_regulations": source_regulations,
            "target_regulations": target_regulations,
            "comparisons_generated": comparisons_generated
        })

    @staticmethod
    @traced_function("compare.similarity")
    async def trace_similarity_calculation(
        clause1_id: str,
        clause2_id: str,
        similarity_score: float,
        method: str
    ):
        """Trace similarity calculation"""
        compare_run_counter.add(1, {
            "operation": "similarity_calculation",
            "clause1_id": clause1_id,
            "clause2_id": clause2_id,
            "similarity_score": similarity_score,
            "method": method
        })

class UpdateInstrumentation:
    """Instrumentation for update checking operations"""

    @staticmethod
    @traced_function("update.check")
    async def trace_update_check(source_url: str, has_updates: bool, jurisdiction: str):
        """Trace update check operation"""
        update_check_counter.add(1, {
            "source_url": source_url,
            "has_updates": has_updates,
            "jurisdiction": jurisdiction
        })

    @staticmethod
    @traced_function("update.diff")
    async def trace_diff_generation(
        regulation_id: str,
        changes_detected: int,
        diff_size: int
    ):
        """Trace diff generation"""
        update_check_counter.add(1, {
            "operation": "diff_generation",
            "regulation_id": regulation_id,
            "changes_detected": changes_detected,
            "diff_size": diff_size
        })

class DatabaseInstrumentation:
    """Instrumentation for database operations"""

    @staticmethod
    @traced_function("db.query")
    async def trace_database_query(operation: str, table: str, records_affected: int = 0):
        """Trace database operations"""
        request_counter.add(1, {
            "operation": operation,
            "table": table,
            "records_affected": records_affected
        })

    @staticmethod
    def trace_database_error(operation: str, error: str):
        """Trace database errors"""
        error_counter.add(1, {
            "operation": operation,
            "error_type": "database",
            "error_message": error
        })

class ErrorInstrumentation:
    """Instrumentation for error tracking"""

    @staticmethod
    def trace_error(operation: str, error: Exception, context: Optional[Dict[str, Any]] = None):
        """Trace application errors"""
        error_counter.add(1, {
            "operation": operation,
            "error_type": type(error).__name__,
            "error_message": str(error),
            **(context or {})
        })

# Initialize tracing on import
init_tracing()

# Export all instrumentation classes
__all__ = [
    'PolicyInstrumentation',
    'ClauseInstrumentation',
    'RAGInstrumentation',
    'CompareInstrumentation',
    'UpdateInstrumentation',
    'DatabaseInstrumentation',
    'ErrorInstrumentation',
    'traced_operation',
    'traced_function'
]
