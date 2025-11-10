"""
Error Handling Utility - Structured errors with unique IDs (#28)

This module provides:
- Unique error codes for better debugging and tracking
- Structured error responses with context
- Consistent error format across the application
- Error logging integration
"""

import traceback
import uuid
from datetime import datetime
from typing import Any, Dict, Optional


class ErrorCode:
    """
    Error code constants for the application.

    Format: <MODULE>_<TYPE>_<NUMBER>
    - MODULE: GMAIL, CALENDAR, AI, DB, API, AUTH, etc.
    - TYPE: CONN (connection), PERM (permission), VAL (validation), etc.
    - NUMBER: Sequential number
    """

    # Gmail errors (100-199)
    GMAIL_CONN_001 = "GMAIL_CONN_001"  # Gmail connection failed
    GMAIL_AUTH_002 = "GMAIL_AUTH_002"  # Gmail authentication failed
    GMAIL_API_003 = "GMAIL_API_003"  # Gmail API request failed
    GMAIL_RATE_004 = "GMAIL_RATE_004"  # Gmail rate limit exceeded
    GMAIL_PERM_005 = "GMAIL_PERM_005"  # Gmail permission denied

    # Calendar errors (200-299)
    CAL_CONN_201 = "CAL_CONN_201"  # Calendar connection failed
    CAL_AUTH_202 = "CAL_AUTH_202"  # Calendar authentication failed
    CAL_API_203 = "CAL_API_203"  # Calendar API request failed
    CAL_CONFLICT_204 = "CAL_CONFLICT_204"  # Calendar scheduling conflict
    CAL_PERM_205 = "CAL_PERM_205"  # Calendar permission denied

    # AI/LLM errors (300-399)
    AI_CONN_301 = "AI_CONN_301"  # AI service connection failed
    AI_API_302 = "AI_API_302"  # AI API request failed
    AI_RATE_303 = "AI_RATE_303"  # AI rate limit exceeded
    AI_QUOTA_304 = "AI_QUOTA_304"  # AI quota exceeded
    AI_TIMEOUT_305 = "AI_TIMEOUT_305"  # AI request timeout

    # Database errors (400-499)
    DB_CONN_401 = "DB_CONN_401"  # Database connection failed
    DB_QUERY_402 = "DB_QUERY_402"  # Database query failed
    DB_LOCK_403 = "DB_LOCK_403"  # Database lock timeout
    DB_CORRUPT_404 = "DB_CORRUPT_404"  # Database corruption detected
    DB_MIGRATE_405 = "DB_MIGRATE_405"  # Database migration failed

    # Validation errors (500-599)
    VAL_EMAIL_501 = "VAL_EMAIL_501"  # Invalid email address
    VAL_INPUT_502 = "VAL_INPUT_502"  # Invalid input data
    VAL_PATH_503 = "VAL_PATH_503"  # Invalid file path
    VAL_JSON_504 = "VAL_JSON_504"  # Invalid JSON data
    VAL_PARAM_505 = "VAL_PARAM_505"  # Invalid parameter

    # API errors (600-699)
    API_AUTH_601 = "API_AUTH_601"  # API authentication required
    API_PERM_602 = "API_PERM_602"  # API permission denied
    API_RATE_603 = "API_RATE_603"  # API rate limit exceeded
    API_NOTFOUND_604 = "API_NOTFOUND_604"  # Resource not found
    API_TIMEOUT_605 = "API_TIMEOUT_605"  # API request timeout

    # Internal errors (900-999)
    INT_UNKNOWN_901 = "INT_UNKNOWN_901"  # Unknown internal error
    INT_CONFIG_902 = "INT_CONFIG_902"  # Configuration error
    INT_STATE_903 = "INT_STATE_903"  # Invalid state


class AppError(Exception):
    """
    Base application error with structured information.

    All errors should include:
    - error_code: Unique error code (from ErrorCode)
    - message: Human-readable error message
    - context: Additional context (optional)
    - cause: Original exception (optional)
    """

    def __init__(
        self, error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
    ):
        self.error_code = error_code
        self.message = message
        self.context = context or {}
        self.cause = cause
        self.error_id = str(uuid.uuid4())  # Unique ID for this error instance
        self.timestamp = datetime.utcnow().isoformat()

        # Include cause in context if available
        if cause:
            self.context["cause"] = str(cause)
            self.context["cause_type"] = type(cause).__name__

        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for JSON responses."""
        return {
            "error": True,
            "error_code": self.error_code,
            "error_id": self.error_id,
            "message": self.message,
            "context": self.context,
            "timestamp": self.timestamp,
        }

    def to_log_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging (includes stack trace)."""
        result = self.to_dict()

        if self.cause:
            result["stack_trace"] = traceback.format_exception(type(self.cause), self.cause, self.cause.__traceback__)

        return result

    def __str__(self) -> str:
        """String representation of the error."""
        return f"[{self.error_code}] {self.message} (ID: {self.error_id})"


# Specialized error classes for different categories


class GmailError(AppError):
    """Gmail-related errors."""



class CalendarError(AppError):
    """Calendar-related errors."""



class AIError(AppError):
    """AI/LLM-related errors."""



class DatabaseError(AppError):
    """Database-related errors."""



class ValidationError(AppError):
    """Validation-related errors."""



class APIError(AppError):
    """API-related errors."""



# Convenience functions for creating errors


def gmail_error(
    error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
) -> GmailError:
    """Create a Gmail error."""
    return GmailError(error_code, message, context, cause)


def calendar_error(
    error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
) -> CalendarError:
    """Create a Calendar error."""
    return CalendarError(error_code, message, context, cause)


def ai_error(
    error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
) -> AIError:
    """Create an AI error."""
    return AIError(error_code, message, context, cause)


def database_error(
    error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
) -> DatabaseError:
    """Create a Database error."""
    return DatabaseError(error_code, message, context, cause)


def validation_error(
    error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
) -> ValidationError:
    """Create a Validation error."""
    return ValidationError(error_code, message, context, cause)


def api_error(
    error_code: str, message: str, context: Optional[Dict[str, Any]] = None, cause: Optional[Exception] = None
) -> APIError:
    """Create an API error."""
    return APIError(error_code, message, context, cause)


# Example usage:
"""
from src.utils.errors import ErrorCode, gmail_error, validation_error

# Gmail connection error
try:
    gmail.connect()
except Exception as e:
    raise gmail_error(
        ErrorCode.GMAIL_CONN_001,
        "Failed to connect to Gmail API",
        context={"client_id": "..."},
        cause=e
    )

# Validation error
if not is_valid_email(email):
    raise validation_error(
        ErrorCode.VAL_EMAIL_501,
        f"Invalid email address: {email}",
        context={"email": email}
    )

# Catch and return as JSON
try:
    # ... some operation ...
    pass
except AppError as e:
    return jsonify(e.to_dict()), 400

# Log error with full context
except AppError as e:
    logger.error(e.to_log_dict())
"""
