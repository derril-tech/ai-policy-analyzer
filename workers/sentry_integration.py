#!/usr/bin/env python3
"""
Sentry Integration
Error tracking and monitoring for AI Policy Analyzer
"""

import os
import sys
import sentry_sdk
from sentry_sdk.integrations.asyncio import AsyncioIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.redis import RedisIntegration
import logging

def init_sentry():
    """Initialize Sentry SDK for error tracking"""
    sentry_dsn = os.getenv("SENTRY_DSN")
    environment = os.getenv("ENVIRONMENT", "development")

    if not sentry_dsn:
        logging.warning("SENTRY_DSN not configured, Sentry integration disabled")
        return

    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=environment,
        release=os.getenv("RELEASE_VERSION", "1.0.0"),

        # Integrations
        integrations=[
            AsyncioIntegration(),
            LoggingIntegration(
                level=logging.INFO,
                event_level=logging.ERROR
            ),
            RedisIntegration(),
        ],

        # Performance monitoring
        traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        profiles_sample_rate=float(os.getenv("SENTRY_PROFILES_SAMPLE_RATE", "0.1")),

        # Error tracking
        send_default_pii=False,
        max_breadcrumbs=50,

        # Custom tags
        tags={
            "service": "ai-policy-analyzer",
            "component": "worker"
        }
    )

    logging.info("Sentry integration initialized")

def set_user_context(user_id: str = None, workspace_id: str = None):
    """Set user context for error tracking"""
    if user_id:
        sentry_sdk.set_user({"id": user_id})

    if workspace_id:
        sentry_sdk.set_tag("workspace_id", workspace_id)

def set_operation_context(operation: str, **kwargs):
    """Set operation context for better error tracking"""
    sentry_sdk.set_context("operation", {
        "name": operation,
        **kwargs
    })

def capture_exception(exception: Exception, **kwargs):
    """Capture exception with additional context"""
    sentry_sdk.capture_exception(exception, **kwargs)

def capture_message(message: str, level: str = "info", **kwargs):
    """Capture custom message"""
    sentry_sdk.capture_message(message, level=level, **kwargs)

def add_breadcrumb(message: str, category: str = "custom", **kwargs):
    """Add breadcrumb for debugging"""
    sentry_sdk.add_breadcrumb(
        message=message,
        category=category,
        **kwargs
    )

class SentryMonitor:
    """Context manager for monitoring operations"""

    def __init__(self, operation_name: str, **kwargs):
        self.operation_name = operation_name
        self.kwargs = kwargs
        self.transaction = None

    def __enter__(self):
        self.transaction = sentry_sdk.start_transaction(
            name=self.operation_name,
            op=self.operation_name
        )
        set_operation_context(self.operation_name, **self.kwargs)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.transaction:
            if exc_type:
                self.transaction.set_status("internal_error")
                sentry_sdk.capture_exception(exc_val)
            else:
                self.transaction.set_status("ok")
            self.transaction.finish()

# Initialize Sentry when module is imported
init_sentry()

# Export functions for use in other modules
__all__ = [
    'set_user_context',
    'set_operation_context',
    'capture_exception',
    'capture_message',
    'add_breadcrumb',
    'SentryMonitor'
]
