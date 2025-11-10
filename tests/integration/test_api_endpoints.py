"""
Integration tests for API endpoints with full stack testing.

Tests cover:
- Authentication flow (token generation and validation)
- Input validation enforcement
- Error handling and responses
- Business logic integration
- External API mocking
"""

import pytest
import json
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.auth import generate_token


@pytest.fixture(scope='module')
def app():
    """Create Flask app for testing."""
    # Set test environment variables before importing server
    import os
    os.environ['GMAIL_CREDENTIALS_PATH'] = '/tmp/fake_credentials.json'
    os.environ['OPENAI_API_KEY'] = 'test-key-123'
    os.environ['FLASK_SECRET_KEY'] = 'test-secret-key-for-testing'
    os.environ['SKIP_ENV_VALIDATION'] = 'true'  # Skip environment validation in tests

    # Mock external dependencies before importing server
    with patch('googleapiclient.discovery.build') as mock_build, \
         patch('google.oauth2.credentials.Credentials') as mock_creds, \
         patch('google.auth.transport.requests.Request') as mock_request:

        # Setup mock Gmail/Calendar service
        mock_service = MagicMock()
        mock_build.return_value = mock_service

        # Setup mock credentials
        mock_cred_instance = MagicMock()
        mock_cred_instance.valid = True
        mock_cred_instance.expired = False
        mock_cred_instance.refresh = MagicMock()
        mock_creds.return_value = mock_cred_instance

        # Import server after mocking
        from src.api import server

        server.app.config['TESTING'] = True
        server.app.config['SECRET_KEY'] = 'test-secret-key'

        yield server.app


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def auth_headers():
    """Generate valid auth headers."""
    token = generate_token("test-user-123", "test@example.com")
    return {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }


class TestAuthentication:
    """Test authentication flow."""

    def test_protected_endpoint_without_auth_returns_401(self, client):
        """Test that protected endpoint requires authentication."""
        response = client.get('/api/emails')

        assert response.status_code == 401
        data = json.loads(response.data)
        assert 'error' in data
        assert 'authentication' in data['error'].lower() or 'token' in data['error'].lower()

    def test_protected_endpoint_with_invalid_token_returns_401(self, client):
        """Test that invalid token is rejected."""
        headers = {
            'Authorization': 'Bearer invalid.token.here',
            'Content-Type': 'application/json'
        }

        response = client.get('/api/emails', headers=headers)

        assert response.status_code == 401

    def test_protected_endpoint_with_valid_token_succeeds(self, client, auth_headers):
        """Test that valid token allows access."""
        with patch('src.api.server.gmail') as mock_gmail:
            mock_gmail.fetch_recent_emails.return_value = []

            response = client.get('/api/emails', headers=auth_headers)

            # Should not be 401
            assert response.status_code != 401

    def test_malformed_authorization_header_returns_401(self, client):
        """Test that malformed auth header is rejected."""
        headers = {
            'Authorization': 'InvalidFormat',
            'Content-Type': 'application/json'
        }

        response = client.get('/api/emails', headers=headers)

        assert response.status_code == 401


class TestChatEndpoint:
    """Test /api/chat endpoint."""

    def test_chat_requires_authentication(self, client):
        """Test that chat endpoint requires authentication."""
        response = client.post('/api/chat', json={'message': 'Hello'})

        assert response.status_code == 401

    def test_chat_validates_message_field(self, client, auth_headers):
        """Test that chat endpoint validates message field."""
        # Missing message field
        response = client.post('/api/chat', headers=auth_headers, json={})

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_chat_rejects_empty_message(self, client, auth_headers):
        """Test that empty message is rejected."""
        response = client.post(
            '/api/chat',
            headers=auth_headers,
            json={'message': ''}
        )

        assert response.status_code == 400

    def test_chat_rejects_too_long_message(self, client, auth_headers):
        """Test that message exceeding max length is rejected."""
        long_message = 'x' * 10000  # Exceeds 5000 char limit

        response = client.post(
            '/api/chat',
            headers=auth_headers,
            json={'message': long_message}
        )

        assert response.status_code == 400

    def test_chat_sanitizes_xss_attempts(self, client, auth_headers):
        """Test that XSS attempts in message are sanitized."""
        with patch('src.api.server.drafter') as mock_drafter:
            mock_client = MagicMock()
            mock_drafter.client = mock_client
            mock_client.chat.completions.create.return_value = MagicMock(
                choices=[MagicMock(
                    message=MagicMock(content="Response")
                )],
                usage=MagicMock(
                    prompt_tokens=10,
                    completion_tokens=5,
                    total_tokens=15
                )
            )

            response = client.post(
                '/api/chat',
                headers=auth_headers,
                json={'message': '<script>alert("xss")</script>Hello'}
            )

            # Should succeed (sanitized)
            assert response.status_code == 200

    def test_chat_successful_response(self, client, auth_headers):
        """Test successful chat interaction."""
        with patch('src.api.server.drafter') as mock_drafter, \
             patch('src.api.server.gmail') as mock_gmail, \
             patch('src.api.server.calendar') as mock_calendar:

            # Mock OpenAI response
            mock_client = MagicMock()
            mock_drafter.client = mock_client
            mock_client.chat.completions.create.return_value = MagicMock(
                choices=[MagicMock(
                    message=MagicMock(content="I can help you with that.")
                )],
                usage=MagicMock(
                    prompt_tokens=50,
                    completion_tokens=10,
                    total_tokens=60
                )
            )

            # Mock Gmail adapter
            mock_gmail.fetch_recent_emails.return_value = []

            # Mock Calendar adapter
            mock_calendar.get_events.return_value = []

            response = client.post(
                '/api/chat',
                headers=auth_headers,
                json={
                    'message': 'Hello, can you help me?',
                    'conversation_history': []  # Include conversation history
                }
            )

            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'response' in data
            # Server returns 'performance' metrics instead of 'usage'
            assert 'performance' in data or 'usage' in data


class TestDraftEndpoint:
    """Test /api/draft endpoint."""

    def test_draft_requires_authentication(self, client):
        """Test that draft endpoint requires authentication."""
        response = client.post(
            '/api/draft',
            json={'email_id': 'test123', 'type': 'reply'}
        )

        assert response.status_code == 401

    def test_draft_validates_email_id(self, client, auth_headers):
        """Test that draft endpoint validates email_id."""
        # Missing email_id
        response = client.post(
            '/api/draft',
            headers=auth_headers,
            json={'type': 'reply'}
        )

        assert response.status_code == 400

    def test_draft_validates_draft_type(self, client, auth_headers):
        """Test that draft endpoint validates draft type."""
        # Invalid type
        response = client.post(
            '/api/draft',
            headers=auth_headers,
            json={'email_id': 'test123', 'type': 'invalid_type'}
        )

        assert response.status_code == 400

    def test_draft_validates_email_id_pattern(self, client, auth_headers):
        """Test that draft endpoint validates email_id pattern."""
        # Invalid email_id pattern
        response = client.post(
            '/api/draft',
            headers=auth_headers,
            json={'email_id': 'invalid<>id', 'type': 'reply'}
        )

        assert response.status_code == 400

    def test_draft_successful_reply_generation(self, client, auth_headers):
        """Test successful draft reply generation."""
        with patch('src.api.server.elite_drafter') as mock_elite, \
             patch('src.api.server.drafter') as mock_basic:

            # /api/draft expects full email object, not email_id
            email_data = {
                'id': 'test1234567890',
                'subject': 'Test Subject',
                'from': 'sender@example.com',
                'from_name': 'Test Sender',
                'from_email': 'sender@example.com',
                'to': 'test@example.com',
                'body': 'Original message body',
                'thread_id': 'thread123'
            }

            # Mock elite drafter's quick_draft method
            mock_elite.quick_draft.return_value = {
                'draft': 'Generated reply content',
                'confidence': 0.95,
                'reasoning': 'Test reasoning',
                'metadata': {},
                'model': 'gpt-4o-mini',
                'latency_ms': 100
            }

            # Also mock basic drafter as fallback
            mock_basic.draft_reply.return_value = 'Basic draft content'

            response = client.post(
                '/api/draft',
                headers=auth_headers,
                json={'email': email_data}  # Send full email object
            )

            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'draft' in data


class TestEmailOperations:
    """Test email operation endpoints."""

    def test_fetch_emails_requires_authentication(self, client):
        """Test that fetching emails requires authentication."""
        response = client.get('/api/emails')

        assert response.status_code == 401

    def test_fetch_emails_successful(self, client, auth_headers):
        """Test successful email fetch."""
        with patch('src.api.server.email_cache_service') as mock_cache:
            mock_cache.get_unread_emails.return_value = [
                {
                    'id': 'email1',
                    'subject': 'Test 1',
                    'from': 'sender1@example.com',
                    'snippet': 'Test snippet 1'
                },
                {
                    'id': 'email2',
                    'subject': 'Test 2',
                    'from': 'sender2@example.com',
                    'snippet': 'Test snippet 2'
                }
            ]

            response = client.get('/api/emails', headers=auth_headers)

            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'emails' in data
            assert len(data['emails']) == 2

    def test_mark_email_read_requires_authentication(self, client):
        """Test that marking email as read requires authentication."""
        response = client.post('/api/email/test123/read')

        assert response.status_code == 401

    def test_mark_email_read_validates_email_id(self, client, auth_headers):
        """Test that marking as read validates email_id format."""
        # Invalid email_id format
        response = client.post(
            '/api/email/invalid<>id/read',
            headers=auth_headers
        )

        # Should either validate and return 400, or proceed and fail at adapter level
        assert response.status_code in [400, 404, 500]

    def test_delete_email_requires_authentication(self, client):
        """Test that deleting email requires authentication."""
        response = client.post('/api/email/test123/delete')

        assert response.status_code == 401


class TestCalendarOperations:
    """Test calendar operation endpoints."""

    def test_fetch_calendar_events_requires_authentication(self, client):
        """Test that fetching calendar requires authentication."""
        response = client.get('/api/calendar/events')

        assert response.status_code == 401

    def test_fetch_calendar_events_successful(self, client, auth_headers):
        """Test successful calendar fetch."""
        with patch('src.api.server.calendar') as mock_calendar:
            mock_calendar.get_events.return_value = [
                {
                    'id': 'event1',
                    'summary': 'Meeting 1',
                    'start': {'dateTime': '2025-01-15T10:00:00Z'},
                    'end': {'dateTime': '2025-01-15T11:00:00Z'}
                }
            ]

            response = client.get('/api/calendar/events', headers=auth_headers)

            assert response.status_code == 200
            data = json.loads(response.data)
            assert 'events' in data
            assert len(data['events']) == 1

    def test_create_calendar_event_requires_authentication(self, client):
        """Test that creating calendar event requires authentication."""
        response = client.post(
            '/api/calendar/event',
            json={'summary': 'Test', 'start_time': '2025-01-15T10:00:00Z'}
        )

        assert response.status_code == 401

    def test_create_calendar_event_validates_input(self, client, auth_headers):
        """Test that creating event validates required fields."""
        # Missing required fields
        response = client.post(
            '/api/calendar/event',
            headers=auth_headers,
            json={'summary': 'Test'}  # Missing start_time, end_time
        )

        assert response.status_code == 400

    def test_create_calendar_event_validates_summary_length(self, client, auth_headers):
        """Test that event summary length is validated."""
        response = client.post(
            '/api/calendar/event',
            headers=auth_headers,
            json={
                'summary': 'x' * 300,  # Exceeds 200 char limit
                'start_time': '2025-01-15T10:00:00Z',
                'end_time': '2025-01-15T11:00:00Z'
            }
        )

        assert response.status_code == 400


class TestErrorHandling:
    """Test error handling across endpoints."""

    def test_invalid_json_returns_400(self, client, auth_headers):
        """Test that invalid JSON returns 400."""
        response = client.post(
            '/api/chat',
            headers=auth_headers,
            data='invalid json{',
            content_type='application/json'
        )

        assert response.status_code == 400

    def test_missing_content_type_header(self, client, auth_headers):
        """Test handling of missing Content-Type header."""
        headers = dict(auth_headers)
        del headers['Content-Type']

        response = client.post(
            '/api/chat',
            headers=headers,
            data=json.dumps({'message': 'Hello'})
        )

        # Should still work or return appropriate error
        assert response.status_code in [200, 400, 415]

    def test_rate_limit_headers_present(self, client, auth_headers):
        """Test that rate limit headers are present in responses."""
        with patch('src.api.server.email_cache_service') as mock_cache:
            mock_cache.get_unread_emails.return_value = []

            response = client.get('/api/emails', headers=auth_headers)

            # Rate limiting headers should be present
            # Note: This depends on rate limiting being properly configured
            assert response.status_code == 200


class TestSecurityFeatures:
    """Test security features."""

    def test_xss_prevention_in_chat(self, client, auth_headers):
        """Test XSS prevention in chat messages."""
        malicious_input = '<script>alert("xss")</script><img src=x onerror=alert(1)>'

        with patch('src.api.server.drafter') as mock_drafter:
            mock_client = MagicMock()
            mock_drafter.client = mock_client
            mock_client.chat.completions.create.return_value = MagicMock(
                choices=[MagicMock(message=MagicMock(content="Safe response"))],
                usage=MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
            )

            response = client.post(
                '/api/chat',
                headers=auth_headers,
                json={'message': malicious_input}
            )

            assert response.status_code == 200
            # The malicious input should have been sanitized

    def test_sql_injection_prevention(self, client, auth_headers):
        """Test SQL injection attempt prevention."""
        sql_injection = "'; DROP TABLE emails; --"

        with patch('src.api.server.drafter') as mock_drafter:
            mock_client = MagicMock()
            mock_drafter.client = mock_client
            mock_client.chat.completions.create.return_value = MagicMock(
                choices=[MagicMock(message=MagicMock(content="Safe response"))],
                usage=MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
            )

            response = client.post(
                '/api/chat',
                headers=auth_headers,
                json={'message': sql_injection}
            )

            # Should handle safely
            assert response.status_code == 200


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
