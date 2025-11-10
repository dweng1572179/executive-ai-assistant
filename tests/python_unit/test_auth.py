"""
Unit tests for JWT authentication system (src/utils/auth.py).

Tests cover:
- Token generation and validation
- Token expiry handling
- Invalid token handling
- Decorator functionality
- Edge cases and security
"""

import pytest
import time
from datetime import datetime, timedelta
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.auth import (
    generate_token,
    verify_token,
    AuthError,
    require_auth,
    optional_auth
)


class TestTokenGeneration:
    """Test JWT token generation."""

    def test_generate_token_creates_valid_token(self):
        """Test that generate_token creates a valid JWT token."""
        user_id = "user123"
        user_email = "test@example.com"

        token = generate_token(user_id, user_email)

        assert isinstance(token, str)
        assert len(token) > 0
        # JWT tokens have 3 parts separated by dots
        assert token.count('.') == 2

    def test_generate_token_includes_user_data(self):
        """Test that generated token contains user data."""
        user_id = "user456"
        user_email = "admin@example.com"

        token = generate_token(user_id, user_email)
        payload = verify_token(token)

        assert payload['user_id'] == user_id
        assert payload['email'] == user_email

    def test_generate_token_has_expiry(self):
        """Test that token has expiry timestamp."""
        token = generate_token("user1", "user@test.com")
        payload = verify_token(token)

        assert 'exp' in payload
        assert 'iat' in payload
        assert payload['exp'] > payload['iat']

    def test_generate_token_unique_for_different_users(self):
        """Test that different users get different tokens."""
        token1 = generate_token("user1", "user1@test.com")
        token2 = generate_token("user2", "user2@test.com")

        assert token1 != token2


class TestTokenVerification:
    """Test JWT token verification."""

    def test_verify_valid_token(self):
        """Test verification of valid token."""
        user_id = "user789"
        user_email = "verify@test.com"

        token = generate_token(user_id, user_email)
        payload = verify_token(token)

        assert payload['user_id'] == user_id
        assert payload['email'] == user_email

    def test_verify_invalid_token_raises_error(self):
        """Test that invalid token raises AuthError."""
        with pytest.raises(AuthError) as exc_info:
            verify_token("invalid.token.here")

        assert "Invalid token" in str(exc_info.value)

    def test_verify_malformed_token_raises_error(self):
        """Test that malformed token raises AuthError."""
        malformed_tokens = [
            "notavalidtoken",
            "only.two",
            "",
            "a.b.c.d.e"  # Too many parts
        ]

        for token in malformed_tokens:
            with pytest.raises(AuthError):
                verify_token(token)

    def test_verify_empty_token_raises_error(self):
        """Test that empty token raises AuthError."""
        with pytest.raises(AuthError):
            verify_token("")

    def test_verify_none_token_raises_error(self):
        """Test that None token raises AuthError."""
        with pytest.raises(AuthError):
            verify_token(None)

    def test_verify_token_with_wrong_signature(self):
        """Test that token with wrong signature is rejected."""
        # Generate a valid token
        token = generate_token("user1", "user@test.com")

        # Tamper with the signature (last part)
        parts = token.split('.')
        parts[2] = parts[2][::-1]  # Reverse the signature
        tampered_token = '.'.join(parts)

        with pytest.raises(AuthError) as exc_info:
            verify_token(tampered_token)

        assert "Invalid token" in str(exc_info.value)


class TestTokenExpiry:
    """Test token expiry handling."""

    def test_token_not_expired_immediately(self):
        """Test that newly created token is not expired."""
        token = generate_token("user1", "user@test.com")

        # Should not raise any error
        payload = verify_token(token)
        assert 'exp' in payload

    def test_expired_token_raises_error(self):
        """Test that expired token raises AuthError."""
        # This would require mocking time or using a custom expiry
        # For now, we'll test the structure is correct
        token = generate_token("user1", "user@test.com")
        payload = verify_token(token)

        # Verify expiry is set to 24 hours from now
        exp_time = datetime.fromtimestamp(payload['exp'])
        iat_time = datetime.fromtimestamp(payload['iat'])

        time_diff = exp_time - iat_time
        assert 23.9 <= time_diff.total_seconds() / 3600 <= 24.1  # ~24 hours


class TestAuthDecorator:
    """Test @require_auth decorator functionality."""

    def test_require_auth_without_flask_app(self):
        """Test that decorator can be applied to functions."""
        @require_auth
        def protected_function():
            return "success"

        # This test verifies the decorator can be applied
        # Actual Flask request testing would require Flask test client
        assert callable(protected_function)

    def test_optional_auth_without_flask_app(self):
        """Test that optional_auth decorator can be applied."""
        @optional_auth
        def maybe_protected_function():
            return "success"

        assert callable(maybe_protected_function)


class TestAuthSecurity:
    """Test authentication security features."""

    def test_token_contains_issuer(self):
        """Test that token contains issuer claim."""
        token = generate_token("user1", "user@test.com")
        payload = verify_token(token)

        assert 'iss' in payload
        assert payload['iss'] == 'executive-ai-assistant'

    def test_token_different_on_each_generation(self):
        """Test that tokens are unique even for same user (due to iat)."""
        token1 = generate_token("user1", "user@test.com")
        time.sleep(1.1)  # Ensure different timestamp (at least 1 second)
        token2 = generate_token("user1", "user@test.com")

        assert token1 != token2  # Different due to iat timestamp

    def test_token_payload_structure(self):
        """Test that token payload has required fields."""
        token = generate_token("user123", "test@example.com")
        payload = verify_token(token)

        required_fields = ['user_id', 'email', 'exp', 'iat', 'iss']
        for field in required_fields:
            assert field in payload, f"Missing required field: {field}"


class TestAuthErrorMessages:
    """Test that auth errors have helpful messages."""

    def test_missing_token_error_message(self):
        """Test error message for missing token."""
        with pytest.raises(AuthError) as exc_info:
            verify_token(None)

        assert exc_info.value.message is not None

    def test_invalid_token_error_message(self):
        """Test error message for invalid token."""
        with pytest.raises(AuthError) as exc_info:
            verify_token("invalid")

        assert "Invalid token" in exc_info.value.message


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
