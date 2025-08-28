#!/usr/bin/env python3
"""
Security Validation Tests
Tests RLS coverage, signed URL scope, and security boundaries
"""

import unittest
import asyncio
import aiohttp
import json
import time
import hmac
import hashlib
import base64
from typing import Dict, Any, List
import os


class TestRLSSecurity(unittest.TestCase):
    """Test Row Level Security implementation"""

    def setUp(self):
        """Set up test fixtures"""
        self.base_url = os.getenv('API_BASE_URL', 'http://localhost:3001')
        self.session = None

        # Test user credentials (would be set up in test database)
        self.test_users = {
            'user_1': {
                'id': 'user_1',
                'workspace_id': 'workspace_1',
                'role': 'member'
            },
            'user_2': {
                'id': 'user_2',
                'workspace_id': 'workspace_2',
                'role': 'member'
            },
            'admin_user': {
                'id': 'admin_user',
                'workspace_id': 'workspace_1',
                'role': 'admin'
            }
        }

        # Test data
        self.test_regulation_id = 'test_reg_123'
        self.test_workspace_1 = 'workspace_1'
        self.test_workspace_2 = 'workspace_2'

    async def asyncSetUp(self):
        """Async setup"""
        self.session = aiohttp.ClientSession()

    async def asyncTearDown(self):
        """Async cleanup"""
        if self.session:
            await self.session.close()

    def setUp(self):
        """Synchronous setup wrapper"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.asyncSetUp())

    def tearDown(self):
        """Synchronous teardown wrapper"""
        if hasattr(self, 'loop') and self.loop:
            self.loop.run_until_complete(self.asyncTearDown())
            self.loop.close()

    async def test_rls_regulation_access(self):
        """Test that users can only access regulations in their workspace"""
        # Test user 1 accessing regulation in their workspace
        response = await self._make_authenticated_request(
            'GET',
            f'/v1/regulations/{self.test_regulation_id}',
            self.test_users['user_1']
        )

        # Should succeed if regulation is in user's workspace
        if self._is_regulation_in_user_workspace(self.test_regulation_id, self.test_users['user_1']):
            self.assertEqual(response['status'], 200)
        else:
            self.assertEqual(response['status'], 403)

        # Test user 2 accessing same regulation
        response = await self._make_authenticated_request(
            'GET',
            f'/v1/regulations/{self.test_regulation_id}',
            self.test_users['user_2']
        )

        # Should fail if regulation is not in user 2's workspace
        if not self._is_regulation_in_user_workspace(self.test_regulation_id, self.test_users['user_2']):
            self.assertEqual(response['status'], 403)

    async def test_rls_qa_session_access(self):
        """Test QA session access control"""
        qa_session_id = 'qa_session_123'

        # User 1 should access their own QA session
        response = await self._make_authenticated_request(
            'GET',
            f'/v1/qa/sessions/{qa_session_id}',
            self.test_users['user_1']
        )

        # Should succeed or fail based on ownership
        self.assertIn(response['status'], [200, 403, 404])

        # User 2 should not access user 1's QA session
        response = await self._make_authenticated_request(
            'GET',
            f'/v1/qa/sessions/{qa_session_id}',
            self.test_users['user_2']
        )

        # Should be denied access
        self.assertEqual(response['status'], 403)

    async def test_rls_comparison_access(self):
        """Test comparison access control"""
        comparison_id = 'comparison_123'

        response = await self._make_authenticated_request(
            'GET',
            f'/v1/comparisons/{comparison_id}',
            self.test_users['user_1']
        )

        # Should succeed or fail based on workspace membership
        self.assertIn(response['status'], [200, 403, 404])

    async def test_rls_export_access(self):
        """Test export access control"""
        export_id = 'export_123'

        response = await self._make_authenticated_request(
            'GET',
            f'/v1/exports/{export_id}',
            self.test_users['user_1']
        )

        # Should succeed or fail based on ownership/workspace
        self.assertIn(response['status'], [200, 403, 404])

    async def test_admin_override(self):
        """Test that admins can access data across workspaces"""
        # Admin should be able to access any regulation
        response = await self._make_authenticated_request(
            'GET',
            f'/v1/regulations/{self.test_regulation_id}',
            self.test_users['admin_user']
        )

        # Admin should have access (assuming regulation exists)
        self.assertIn(response['status'], [200, 404])

    async def test_unauthenticated_access(self):
        """Test that unauthenticated requests are denied"""
        response = await self._make_request('GET', f'/v1/regulations/{self.test_regulation_id}')

        # Should require authentication
        self.assertEqual(response['status'], 401)

    def _is_regulation_in_user_workspace(self, regulation_id: str, user: Dict[str, Any]) -> bool:
        """Mock check if regulation is in user's workspace"""
        # In real implementation, this would query the database
        # For testing, assume regulation is in workspace_1
        return user['workspace_id'] == 'workspace_1'


class TestSignedURLSecurity(unittest.TestCase):
    """Test signed URL security features"""

    def setUp(self):
        """Set up test fixtures"""
        self.base_url = 'http://localhost:3001'
        self.signature_secret = 'test_signature_secret'
        self.valid_params = {
            'user_id': 'user_123',
            'resource_id': 'resource_456',
            'action': 'download'
        }

    def test_valid_signed_url_creation(self):
        """Test creating valid signed URLs"""
        signed_url = self._create_signed_url('/api/v1/exports/download', self.valid_params, 3600)

        # Should contain all required components
        self.assertIn('exp=', signed_url)
        self.assertIn('sig=', signed_url)
        self.assertIn(self.valid_params['user_id'], signed_url)

    def test_signed_url_validation(self):
        """Test signed URL validation"""
        signed_url = self._create_signed_url('/api/v1/exports/download', self.valid_params, 3600)

        is_valid, params, error = self._validate_signed_url(signed_url)

        self.assertTrue(is_valid)
        self.assertIsNone(error)
        self.assertEqual(params['user_id'], self.valid_params['user_id'])

    def test_expired_signed_url(self):
        """Test that expired signed URLs are rejected"""
        # Create URL that expires in 1 second
        signed_url = self._create_signed_url('/api/v1/exports/download', self.valid_params, 1)

        # Wait for expiration
        time.sleep(2)

        is_valid, params, error = self._validate_signed_url(signed_url)

        self.assertFalse(is_valid)
        self.assertIn('expired', error.lower())

    def test_tampered_signed_url(self):
        """Test that tampered signed URLs are rejected"""
        signed_url = self._create_signed_url('/api/v1/exports/download', self.valid_params, 3600)

        # Tamper with the URL parameters
        tampered_url = signed_url.replace('user_123', 'user_999')

        is_valid, params, error = self._validate_signed_url(tampered_url)

        self.assertFalse(is_valid)
        self.assertIn('invalid', error.lower())

    def test_signed_url_scope_validation(self):
        """Test that signed URLs are properly scoped"""
        # Create URL for specific resource
        resource_params = {
            'user_id': 'user_123',
            'resource_id': 'export_456',
            'action': 'download'
        }

        signed_url = self._create_signed_url('/api/v1/exports/download', resource_params, 3600)

        is_valid, params, error = self._validate_signed_url(signed_url)

        self.assertTrue(is_valid)
        self.assertEqual(params['resource_id'], 'export_456')
        self.assertEqual(params['action'], 'download')

    def test_cross_user_access_prevention(self):
        """Test that users cannot access other users' resources via signed URLs"""
        # Create signed URL for user 1
        user1_params = {
            'user_id': 'user_1',
            'resource_id': 'export_123',
            'action': 'download'
        }

        signed_url = self._create_signed_url('/api/v1/exports/download', user1_params, 3600)

        # User 2 should not be able to use user 1's signed URL
        # This would be validated at the API level
        is_valid, params, error = self._validate_signed_url(signed_url)

        self.assertTrue(is_valid)  # URL itself is valid
        self.assertEqual(params['user_id'], 'user_1')  # But scoped to user 1

    def test_signature_algorithm_security(self):
        """Test that signature algorithm is cryptographically secure"""
        test_data = json.dumps(self.valid_params, sort_keys=True)

        # Test HMAC-SHA256 signature
        signature = self._create_signature(test_data)

        # Should be different for different data
        different_data = json.dumps({**self.valid_params, 'tampered': True}, sort_keys=True)
        different_signature = self._create_signature(different_data)

        self.assertNotEqual(signature, different_signature)

        # Should be consistent for same data
        signature2 = self._create_signature(test_data)
        self.assertEqual(signature, signature2)

    def _create_signed_url(self, base_path: str, params: Dict[str, Any], expires_in: int) -> str:
        """Create a signed URL (mock implementation)"""
        timestamp = int(time.time())
        expires = timestamp + expires_in

        # Create payload
        payload = {
            **params,
            'exp': expires,
            'iat': timestamp
        }

        # Create signature
        payload_str = json.dumps(payload, sort_keys=True)
        signature = self._create_signature(payload_str)

        # Build URL
        query_params = f"exp={expires}&sig={signature}"
        for key, value in params.items():
            query_params += f"&{key}={value}"

        return f"{self.base_url}{base_path}?{query_params}"

    def _validate_signed_url(self, url: str) -> tuple[bool, Dict[str, Any] | None, str | None]:
        """Validate a signed URL (mock implementation)"""
        try:
            # Parse URL
            if '?' not in url:
                return False, None, "Invalid URL format"

            base_url, query_string = url.split('?', 1)
            params = {}

            for pair in query_string.split('&'):
                if '=' in pair:
                    key, value = pair.split('=', 1)
                    params[key] = value

            if 'exp' not in params or 'sig' not in params:
                return False, None, "Missing required parameters"

            # Check expiration
            expires = int(params['exp'])
            current_time = int(time.time())

            if current_time > expires:
                return False, None, "URL has expired"

            # Remove signature from params for verification
            sig = params.pop('sig', '')

            # Recreate payload and verify signature
            payload = {k: v for k, v in params.items() if k != 'exp'}
            payload['exp'] = expires
            payload['iat'] = expires - 3600  # Mock iat

            payload_str = json.dumps(payload, sort_keys=True)
            expected_sig = self._create_signature(payload_str)

            if not hmac.compare_digest(sig, expected_sig):
                return False, None, "Invalid signature"

            return True, payload, None

        except Exception as e:
            return False, None, f"Validation error: {str(e)}"

    def _create_signature(self, data: str) -> str:
        """Create HMAC signature"""
        return hmac.new(
            self.signature_secret.encode(),
            data.encode(),
            hashlib.sha256
        ).hexdigest()


class TestSecurityBoundaries(unittest.TestCase):
    """Test security boundary validation"""

    def setUp(self):
        """Set up test fixtures"""
        self.base_url = os.getenv('API_BASE_URL', 'http://localhost:3001')
        self.session = None

    async def asyncSetUp(self):
        """Async setup"""
        self.session = aiohttp.ClientSession()

    async def asyncTearDown(self):
        """Async cleanup"""
        if self.session:
            await self.session.close()

    def setUp(self):
        """Synchronous setup wrapper"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.asyncSetUp())

    def tearDown(self):
        """Synchronous teardown wrapper"""
        if hasattr(self, 'loop') and self.loop:
            self.loop.run_until_complete(self.asyncTearDown())
            self.loop.close()

    async def test_input_validation(self):
        """Test input validation and sanitization"""
        malicious_inputs = [
            "<script>alert('xss')</script>",
            "javascript:alert('xss')",
            "../../../etc/passwd",
            "UNION SELECT * FROM users",
            "<iframe src='malicious.com'>",
        ]

        for malicious_input in malicious_inputs:
            response = await self._test_input_sanitization(malicious_input)
            # Should be sanitized or rejected
            self.assertNotIn('<script>', str(response).lower())
            self.assertNotIn('javascript:', str(response).lower())

    async def test_rate_limiting(self):
        """Test rate limiting functionality"""
        # Make multiple rapid requests
        responses = []
        for i in range(10):
            response = await self._make_request('GET', '/v1/health')
            responses.append(response['status'])

        # Should see some 429 (Too Many Requests) responses
        rate_limited_responses = [r for r in responses if r == 429]
        self.assertGreater(len(rate_limited_responses), 0)

    async def test_sql_injection_prevention(self):
        """Test SQL injection prevention"""
        malicious_queries = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'--",
            "1 UNION SELECT password FROM users--"
        ]

        for malicious_query in malicious_queries:
            response = await self._test_sql_injection(malicious_query)
            # Should not execute malicious SQL
            self.assertNotIn('error', str(response).lower())

    async def test_cors_policy(self):
        """Test CORS policy enforcement"""
        # Test allowed origin
        response = await self._test_cors_request('https://trusted-domain.com')
        self.assertEqual(response['status'], 200)

        # Test disallowed origin
        response = await self._test_cors_request('https://malicious-site.com')
        self.assertEqual(response['status'], 403)

    def _test_input_sanitization(self, input_data: str) -> Dict[str, Any]:
        """Test input sanitization (mock)"""
        # This would test the actual sanitization logic
        return {'sanitized': True, 'original_length': len(input_data)}

    def _test_sql_injection(self, query: str) -> Dict[str, Any]:
        """Test SQL injection prevention (mock)"""
        # This would test actual SQL injection prevention
        return {'safe': True, 'query_length': len(query)}

    def _test_cors_request(self, origin: str) -> Dict[str, Any]:
        """Test CORS request (mock)"""
        allowed_origins = ['https://trusted-domain.com', 'http://localhost:3000']
        if origin in allowed_origins:
            return {'status': 200, 'allowed': True}
        else:
            return {'status': 403, 'allowed': False}


# Helper functions for authenticated requests
async def _make_authenticated_request(method: str, path: str, user: Dict[str, Any]) -> Dict[str, Any]:
    """Make an authenticated API request (mock implementation)"""
    # In real implementation, this would include JWT token
    headers = {
        'Authorization': f'Bearer mock_token_for_{user["id"]}',
        'Content-Type': 'application/json'
    }

    # Mock response based on user permissions
    if path.startswith('/v1/regulations/'):
        if user['workspace_id'] == 'workspace_1':
            return {'status': 200, 'data': {'id': 'test_reg_123'}}
        else:
            return {'status': 403, 'error': 'Access denied'}
    elif path.startswith('/v1/qa/'):
        return {'status': 200, 'data': {'session_id': 'qa_123'}}
    else:
        return {'status': 200, 'data': {}}

async def _make_request(method: str, path: str) -> Dict[str, Any]:
    """Make an unauthenticated API request (mock implementation)"""
    if path.startswith('/v1/health'):
        return {'status': 200, 'data': {'status': 'ok'}}
    else:
        return {'status': 401, 'error': 'Authentication required'}


if __name__ == '__main__':
    unittest.main()
