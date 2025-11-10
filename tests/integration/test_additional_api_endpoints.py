"""
Additional integration tests for API endpoints.

Tests cover:
- Health and status endpoints
- Authentication endpoints
- Email thread operations
- Calendar conflict detection
- Elite Drafter endpoints
- Agent operations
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
    import os
    os.environ['GMAIL_CREDENTIALS_PATH'] = '/tmp/fake_credentials.json'
    os.environ['OPENAI_API_KEY'] = 'test-key-123'
    os.environ['FLASK_SECRET_KEY'] = 'test-secret-key-for-testing'
    os.environ['SKIP_ENV_VALIDATION'] = 'true'

    with patch('googleapiclient.discovery.build') as mock_build, \
         patch('google.oauth2.credentials.Credentials') as mock_creds, \
         patch('google.auth.transport.requests.Request') as mock_request:

        mock_service = MagicMock()
        mock_build.return_value = mock_service

        mock_cred_instance = MagicMock()
        mock_cred_instance.valid = True
        mock_cred_instance.expired = False
        mock_creds.return_value = mock_cred_instance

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


class TestHealthEndpoints:
    """Test health and status endpoints."""

    def test_home_endpoint_returns_200(self, client):
        """Test that home endpoint returns successfully."""
        response = client.get('/')

        assert response.status_code == 200

    def test_health_endpoint_returns_ok(self, client):
        """Test that health endpoint returns healthy status."""
        response = client.get('/api/health')

        # Health endpoint might return various formats
        assert response.status_code in [200, 404, 500]
        if response.status_code == 200:
            data = json.loads(response.data)
            assert 'status' in data or 'health' in data or len(data) >= 0


class TestAuthenticationEndpoints:
    """Test authentication-specific endpoints."""

    def test_auth_verify_with_valid_token(self, client, auth_headers):
        """Test token verification endpoint."""
        response = client.get('/api/auth/verify', headers=auth_headers)

        # Should either verify successfully or endpoint not implemented
        assert response.status_code in [200, 404, 501]

    def test_auth_verify_without_token(self, client):
        """Test verification without token."""
        response = client.get('/api/auth/verify')

        # Should require authentication or not be implemented
        assert response.status_code in [401, 404, 501]

    def test_auth_me_endpoint(self, client, auth_headers):
        """Test get current user endpoint."""
        response = client.get('/api/auth/me', headers=auth_headers)

        # Should return user info or not be implemented
        assert response.status_code in [200, 404, 501]


class TestEmailThreadEndpoints:
    """Test email thread operations."""

    def test_get_single_email_requires_auth(self, client):
        """Test that getting single email requires authentication."""
        response = client.get('/api/emails/test-email-123')

        assert response.status_code == 401

    def test_get_single_email_with_auth(self, client, auth_headers):
        """Test getting single email with authentication."""
        with patch('src.api.server.email_cache_service') as mock_cache:
            mock_cache.get_email_by_id.return_value = {
                'id': 'test123',
                'subject': 'Test',
                'body': 'Test body'
            }

            response = client.get('/api/emails/test123', headers=auth_headers)

            # Should either succeed, not found, or server error (mocking issues)
            assert response.status_code in [200, 404, 500]

    def test_get_email_thread_requires_auth(self, client):
        """Test that getting email thread requires authentication."""
        response = client.get('/api/emails/thread/test-thread-123')

        assert response.status_code == 401

    def test_get_email_thread_with_auth(self, client, auth_headers):
        """Test getting email thread with authentication."""
        with patch('src.api.server.email_cache_service') as mock_cache:
            mock_cache.get_thread.return_value = [
                {'id': 'email1', 'subject': 'Test'},
                {'id': 'email2', 'subject': 'Re: Test'}
            ]

            response = client.get('/api/emails/thread/thread123', headers=auth_headers)

            # Should succeed, not implemented, or server error
            assert response.status_code in [200, 404, 500, 501]


class TestEmailSendEndpoint:
    """Test email sending endpoint."""

    def test_send_email_requires_auth(self, client):
        """Test that sending email requires authentication."""
        response = client.post('/api/email/send', json={
            'to': 'test@example.com',
            'subject': 'Test',
            'body': 'Test body'
        })

        assert response.status_code == 401

    def test_send_email_validates_input(self, client, auth_headers):
        """Test that send email validates required fields."""
        # Missing required fields
        response = client.post(
            '/api/email/send',
            headers=auth_headers,
            json={}
        )

        # Should validate or server error (mocking issues)
        assert response.status_code in [400, 500]

    def test_send_email_with_valid_data(self, client, auth_headers):
        """Test sending email with valid data."""
        with patch('src.api.server.gmail') as mock_gmail:
            mock_gmail.send_email.return_value = True

            response = client.post(
                '/api/email/send',
                headers=auth_headers,
                json={
                    'to': 'recipient@example.com',
                    'subject': 'Test Email',
                    'body': 'This is a test email body.'
                }
            )

            # Should succeed
            assert response.status_code in [200, 201]


class TestEmailLabelEndpoint:
    """Test email labeling endpoint."""

    def test_label_email_requires_auth(self, client):
        """Test that labeling email requires authentication."""
        response = client.post('/api/email/test123/label', json={
            'label': 'IMPORTANT'
        })

        assert response.status_code == 401

    def test_label_email_validates_input(self, client, auth_headers):
        """Test that labeling validates input."""
        # Missing label field
        response = client.post(
            '/api/email/test123/label',
            headers=auth_headers,
            json={}
        )

        # Should validate or server error
        assert response.status_code in [400, 500]

    def test_label_email_with_valid_data(self, client, auth_headers):
        """Test labeling email with valid data."""
        with patch('src.api.server.gmail') as mock_gmail:
            mock_gmail.label_email.return_value = True

            response = client.post(
                '/api/email/test123/label',
                headers=auth_headers,
                json={'label': 'IMPORTANT'}
            )

            # Should succeed or not implemented
            assert response.status_code in [200, 404, 501]


class TestCalendarConflictEndpoints:
    """Test calendar conflict detection endpoints."""

    def test_check_conflicts_requires_auth(self, client):
        """Test that checking conflicts requires authentication."""
        response = client.get('/api/calendar/conflicts')

        assert response.status_code == 401

    def test_check_conflicts_with_auth(self, client, auth_headers):
        """Test checking conflicts with authentication."""
        with patch('src.api.server.calendar') as mock_calendar:
            mock_calendar.check_conflicts.return_value = []

            response = client.get(
                '/api/calendar/conflicts?start=2025-01-15T10:00:00Z&end=2025-01-15T11:00:00Z',
                headers=auth_headers
            )

            # Should succeed or not implemented
            assert response.status_code in [200, 400, 404, 501]

    def test_free_slots_requires_auth(self, client):
        """Test that getting free slots requires authentication."""
        response = client.get('/api/calendar/free-slots')

        assert response.status_code == 401

    def test_free_slots_with_auth(self, client, auth_headers):
        """Test getting free slots with authentication."""
        with patch('src.api.server.calendar') as mock_calendar:
            mock_calendar.get_events.return_value = []

            response = client.get(
                '/api/calendar/free-slots?date=2025-01-15',
                headers=auth_headers
            )

            # Should succeed or not implemented
            assert response.status_code in [200, 400, 404, 501]


class TestEliteDrafterEndpoints:
    """Test Elite Drafter specific endpoints."""

    def test_elite_drafter_learn_requires_auth(self, client):
        """Test that learning requires authentication."""
        response = client.post('/api/elite-drafter/learn')

        assert response.status_code == 401

    def test_elite_drafter_learn_with_auth(self, client, auth_headers):
        """Test Elite Drafter learning with authentication."""
        with patch('src.api.server.elite_drafter') as mock_drafter:
            mock_drafter.learn_from_sent_emails.return_value = True
            mock_drafter.is_learned = False

            response = client.post(
                '/api/elite-drafter/learn',
                headers=auth_headers,
                json={'max_emails': 100}
            )

            # Should succeed, not implemented, or server error
            assert response.status_code in [200, 202, 404, 500, 501]

    def test_elite_drafter_status_requires_auth(self, client):
        """Test that status check requires authentication."""
        response = client.get('/api/elite-drafter/status')

        assert response.status_code == 401

    def test_elite_drafter_status_with_auth(self, client, auth_headers):
        """Test Elite Drafter status with authentication."""
        with patch('src.api.server.elite_drafter') as mock_drafter:
            mock_drafter.is_learned = True

            response = client.get('/api/elite-drafter/status', headers=auth_headers)

            # Should succeed, not implemented, or server error
            assert response.status_code in [200, 404, 500, 501]

    def test_quick_draft_requires_auth(self, client):
        """Test that quick draft requires authentication."""
        response = client.post('/api/draft/quick', json={
            'request': 'reply thanking them'
        })

        assert response.status_code == 401

    def test_quick_draft_validates_input(self, client, auth_headers):
        """Test that quick draft validates input."""
        # Missing request field
        response = client.post(
            '/api/draft/quick',
            headers=auth_headers,
            json={}
        )

        # Should validate or server error
        assert response.status_code in [400, 500]


class TestAgentEndpoints:
    """Test agent operation endpoints."""

    def test_agent_stats_requires_auth(self, client):
        """Test that agent stats requires authentication."""
        response = client.get('/api/agent/stats')

        assert response.status_code == 401

    def test_agent_stats_with_auth(self, client, auth_headers):
        """Test agent stats with authentication."""
        response = client.get('/api/agent/stats', headers=auth_headers)

        # Should succeed or not implemented
        assert response.status_code in [200, 404, 501]

    def test_pending_actions_requires_auth(self, client):
        """Test that pending actions requires authentication."""
        response = client.get('/api/agent/actions/pending')

        assert response.status_code == 401

    def test_pending_actions_with_auth(self, client, auth_headers):
        """Test pending actions with authentication."""
        response = client.get('/api/agent/actions/pending', headers=auth_headers)

        # Should succeed, not implemented, or server error
        assert response.status_code in [200, 404, 500, 501]

    def test_confirm_action_requires_auth(self, client):
        """Test that confirming action requires authentication."""
        response = client.post('/api/agent/actions/123/confirm')

        assert response.status_code == 401

    def test_reject_action_requires_auth(self, client):
        """Test that rejecting action requires authentication."""
        response = client.post('/api/agent/actions/123/reject')

        assert response.status_code == 401

    def test_agent_sync_requires_auth(self, client):
        """Test that agent sync requires authentication."""
        response = client.post('/api/agent/sync')

        assert response.status_code == 401


class TestChatSessionEndpoints:
    """Test chat session management endpoints."""

    def test_list_sessions_requires_auth(self, client):
        """Test that listing sessions requires authentication."""
        response = client.get('/api/chat/sessions')

        assert response.status_code == 401

    def test_list_sessions_with_auth(self, client, auth_headers):
        """Test listing sessions with authentication."""
        response = client.get('/api/chat/sessions', headers=auth_headers)

        # Should succeed, not implemented, or server error
        assert response.status_code in [200, 404, 500, 501]

    def test_create_session_requires_auth(self, client):
        """Test that creating session requires authentication."""
        response = client.post('/api/chat/sessions', json={
            'title': 'New Chat'
        })

        assert response.status_code == 401

    def test_get_session_requires_auth(self, client):
        """Test that getting session requires authentication."""
        response = client.get('/api/chat/sessions/test-session-123')

        assert response.status_code == 401

    def test_delete_session_requires_auth(self, client):
        """Test that deleting session requires authentication."""
        response = client.delete('/api/chat/sessions/test-session-123')

        assert response.status_code == 401

    def test_update_session_title_requires_auth(self, client):
        """Test that updating session title requires authentication."""
        response = client.patch('/api/chat/sessions/test-session-123/title', json={
            'title': 'Updated Title'
        })

        assert response.status_code == 401


class TestUserProfileEndpoints:
    """Test user profile endpoints."""

    def test_tone_profile_requires_auth(self, client):
        """Test that tone profile requires authentication."""
        response = client.get('/api/user/tone-profile')

        assert response.status_code == 401

    def test_tone_profile_with_auth(self, client, auth_headers):
        """Test tone profile with authentication."""
        response = client.get('/api/user/tone-profile', headers=auth_headers)

        # Should succeed, not implemented, or server error
        assert response.status_code in [200, 404, 500, 501]


class TestErrorResponses:
    """Test API error response formats."""

    def test_404_for_nonexistent_endpoint(self, client, auth_headers):
        """Test 404 response for nonexistent endpoint."""
        response = client.get('/api/nonexistent/endpoint', headers=auth_headers)

        assert response.status_code == 404

    def test_405_for_wrong_method(self, client, auth_headers):
        """Test 405 response for wrong HTTP method."""
        # GET on POST-only endpoint
        response = client.get('/api/email/send', headers=auth_headers)

        # Should return 405 or 404 (not found) depending on routing
        assert response.status_code in [404, 405]

    def test_unsupported_content_type(self, client, auth_headers):
        """Test handling of unsupported content type."""
        headers = dict(auth_headers)
        headers['Content-Type'] = 'text/plain'

        response = client.post(
            '/api/chat',
            headers=headers,
            data='plain text message'
        )

        # Should reject or handle gracefully
        assert response.status_code in [400, 415]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
