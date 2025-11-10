"""
Authentication and Authorization Module

Provides JWT-based authentication for all API endpoints.
Implements secure token generation, validation, and user session management.
"""

import os
import secrets
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Callable, Dict, Optional

import jwt
from flask import g, jsonify, request

# JWT Configuration
# CRITICAL: JWT_SECRET_KEY must be set in environment for production
# If not set, tokens will be invalidated on server restart
_secret_from_env = os.getenv("JWT_SECRET_KEY")
if not _secret_from_env:
    import warnings
    warnings.warn(
        "JWT_SECRET_KEY not set in environment! Generating ephemeral key. "
        "All tokens will be invalidated on server restart. "
        "Set JWT_SECRET_KEY in .env for production.",
        RuntimeWarning,
        stacklevel=2
    )
    _secret_from_env = secrets.token_urlsafe(32)

SECRET_KEY = _secret_from_env
ALGORITHM = "HS256"
TOKEN_EXPIRY_HOURS = 24


class AuthError(Exception):
    """Custom authentication error"""

    def __init__(self, message: str, status_code: int = 401):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


def generate_token(user_id: str, user_email: str) -> str:
    """
    Generate JWT token for authenticated user.

    Args:
        user_id: Unique user identifier
        user_email: User's email address

    Returns:
        JWT token string

    Example:
        >>> token = generate_token('user123', 'user@example.com')
        >>> print(token)
        eyJ0eXAiOiJKV1QiLCJhbGc...
    """
    payload = {
        "user_id": user_id,
        "email": user_email,
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS),
        "iat": datetime.utcnow(),
        "iss": "executive-ai-assistant",
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token


def verify_token(token: str) -> Dict[str, Any]:
    """
    Verify and decode JWT token.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload with user information

    Raises:
        AuthError: If token is invalid, expired, or malformed

    Example:
        >>> payload = verify_token(token)
        >>> print(payload['user_id'])
        user123
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthError("Token has expired", 401)
    except jwt.InvalidTokenError:
        raise AuthError("Invalid token", 401)
    except Exception as e:
        raise AuthError(f"Token verification failed: {str(e)}", 401)


def require_auth(f: Callable) -> Callable:
    """
    Decorator to require authentication on API endpoints.

    Extracts JWT token from Authorization header, validates it,
    and attaches user information to Flask's g object.

    Usage:
        @app.route('/api/protected')
        @require_auth
        def protected_route():
            user_id = g.user_id
            return jsonify({'message': f'Hello {user_id}'})

    Args:
        f: Flask route function to protect

    Returns:
        Decorated function with authentication check
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Extract token from Authorization header
        auth_header = request.headers.get("Authorization", "")

        if not auth_header:
            return jsonify({"error": "Missing authentication token", "message": "Authorization header required"}), 401

        # Parse Bearer token
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return (
                jsonify({"error": "Invalid authorization header", "message": "Format: Authorization: Bearer <token>"}),
                401,
            )

        token = parts[1]

        try:
            # Verify token and extract payload
            payload = verify_token(token)

            # Attach user info to Flask's g object
            g.user_id = payload.get("user_id")
            g.user_email = payload.get("email")

            # Call the original route function
            return f(*args, **kwargs)

        except AuthError as e:
            return jsonify({"error": "Authentication failed", "message": e.message}), e.status_code
        except Exception as e:
            return jsonify({"error": "Internal authentication error", "message": str(e)}), 500

    return decorated_function


def optional_auth(f: Callable) -> Callable:
    """
    Decorator for optional authentication.

    If token is provided and valid, attaches user info to g.
    If token is missing or invalid, allows request to proceed without auth.

    Usage:
        @app.route('/api/public')
        @optional_auth
        def public_route():
            if hasattr(g, 'user_id'):
                return jsonify({'message': f'Hello {g.user_id}'})
            return jsonify({'message': 'Hello anonymous'})

    Args:
        f: Flask route function

    Returns:
        Decorated function with optional authentication
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
                try:
                    payload = verify_token(token)
                    g.user_id = payload.get("user_id")
                    g.user_email = payload.get("email")
                except Exception:
                    # Silently ignore invalid tokens for optional auth
                    pass

        return f(*args, **kwargs)

    return decorated_function


def create_session_token(gmail_email: str) -> Dict[str, str]:
    """
    Create authentication session after OAuth flow.

    Called after successful Gmail OAuth authentication.
    Generates JWT token for subsequent API requests.

    Args:
        gmail_email: User's Gmail address from OAuth

    Returns:
        Dictionary with token and user information

    Example:
        >>> session = create_session_token('user@gmail.com')
        >>> print(session['token'])
        eyJ0eXAiOiJKV1QiLCJhbGc...
    """
    # Use email as user_id for simplicity
    # In production, map to internal user_id
    user_id = gmail_email

    token = generate_token(user_id, gmail_email)

    return {
        "token": token,
        "user_id": user_id,
        "email": gmail_email,
        "expires_in": TOKEN_EXPIRY_HOURS * 3600,  # seconds
        "token_type": "Bearer",
    }


def get_current_user() -> Optional[Dict[str, str]]:
    """
    Get currently authenticated user from Flask's g object.

    Returns:
        Dictionary with user_id and email, or None if not authenticated

    Example:
        >>> user = get_current_user()
        >>> if user:
        >>>     print(f"Current user: {user['email']}")
    """
    if hasattr(g, "user_id") and hasattr(g, "user_email"):
        return {"user_id": g.user_id, "email": g.user_email}
    return None
