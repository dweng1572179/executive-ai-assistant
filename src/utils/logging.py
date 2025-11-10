"""
Secure Logging Utility - Automatically redacts sensitive information (#26)

This module provides logging functions that automatically redact:
- Email addresses
- API keys and tokens
- Passwords
- OAuth credentials
- Secret keys
- Other sensitive data patterns
"""

import logging
import re
from typing import Any, Dict, List, Optional

# Sensitive data patterns to redact
REDACTION_PATTERNS = [
    # Email addresses
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL_REDACTED]"),
    # API keys (common patterns)
    (r'\b(api[_-]?key|apikey)[\s:=]+[\'"]?([A-Za-z0-9_\-]{20,})[\'"]?', r"\1=[API_KEY_REDACTED]"),
    # OAuth tokens
    (r'\b(access[_-]?token|accesstoken|bearer)[\s:=]+[\'"]?([A-Za-z0-9_\-\.]{20,})[\'"]?', r"\1=[TOKEN_REDACTED]"),
    # Refresh tokens
    (r'\b(refresh[_-]?token|refreshtoken)[\s:=]+[\'"]?([A-Za-z0-9_\-\.]{20,})[\'"]?', r"\1=[TOKEN_REDACTED]"),
    # Passwords
    (r'\b(password|passwd|pwd)[\s:=]+[\'"]?([^\s\'"]{4,})[\'"]?', r"\1=[PASSWORD_REDACTED]"),
    # Secret keys
    (
        r'\b(secret[_-]?key|secretkey|client[_-]?secret)[\s:=]+[\'"]?([A-Za-z0-9_\-]{20,})[\'"]?',
        r"\1=[SECRET_REDACTED]",
    ),
    # Generic secrets (environment variables)
    (r'\b([A-Z_]+_SECRET|[A-Z_]+_KEY|[A-Z_]+_TOKEN)[\s:=]+[\'"]?([A-Za-z0-9_\-\.]{10,})[\'"]?', r"\1=[REDACTED]"),
    # Credit card numbers (basic pattern)
    (r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b", "[CARD_REDACTED]"),
    # SSN (US Social Security Numbers)
    (r"\b\d{3}[\s\-]?\d{2}[\s\-]?\d{4}\b", "[SSN_REDACTED]"),
]


def redact_sensitive_data(text: str) -> str:
    """
    Redact sensitive information from a text string.

    Args:
        text: Input text that may contain sensitive data

    Returns:
        Text with sensitive information redacted

    Example:
        >>> redact_sensitive_data("User john@example.com logged in with token abc123xyz")
        "User [EMAIL_REDACTED] logged in with [TOKEN_REDACTED]"
    """
    if not isinstance(text, str):
        text = str(text)

    redacted = text
    for pattern, replacement in REDACTION_PATTERNS:
        redacted = re.sub(pattern, replacement, redacted, flags=re.IGNORECASE)

    return redacted


def redact_dict(data: Dict[str, Any], sensitive_keys: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Redact sensitive fields from a dictionary.

    Args:
        data: Dictionary that may contain sensitive fields
        sensitive_keys: Additional keys to redact (beyond automatic pattern matching)

    Returns:
        Dictionary with sensitive fields redacted

    Example:
        >>> redact_dict({"email": "user@example.com", "api_key": "secret123"})
        {"email": "[EMAIL_REDACTED]", "api_key": "[REDACTED]"}
    """
    # Default sensitive keys to redact
    default_sensitive_keys = {
        "password",
        "passwd",
        "pwd",
        "secret",
        "secret_key",
        "client_secret",
        "api_key",
        "apikey",
        "key",
        "token",
        "access_token",
        "refresh_token",
        "bearer_token",
        "credentials",
        "auth",
        "authorization",
        "private_key",
        "private",
    }

    # Add user-provided sensitive keys
    if sensitive_keys:
        default_sensitive_keys.update(k.lower() for k in sensitive_keys)

    redacted = {}
    for key, value in data.items():
        # Check if key name suggests sensitive data
        if key.lower() in default_sensitive_keys:
            redacted[key] = "[REDACTED]"
        # Recursively redact nested dictionaries
        elif isinstance(value, dict):
            redacted[key] = redact_dict(value, sensitive_keys)
        # Redact lists
        elif isinstance(value, list):
            redacted[key] = [
                (
                    redact_dict(item, sensitive_keys)
                    if isinstance(item, dict)
                    else redact_sensitive_data(str(item)) if isinstance(item, str) else item
                )
                for item in value
            ]
        # Redact string values
        elif isinstance(value, str):
            redacted[key] = redact_sensitive_data(value)
        else:
            redacted[key] = value

    return redacted


class SecureLogger:
    """
    Logger wrapper that automatically redacts sensitive information.

    Usage:
        logger = SecureLogger('my_module')
        logger.info("User john@example.com connected")
        # Output: "User [EMAIL_REDACTED] connected"

        logger.debug({"email": "user@test.com", "token": "abc123"})
        # Output: {"email": "[EMAIL_REDACTED]", "token": "[REDACTED]"}
    """

    def __init__(self, name: str, level: int = logging.INFO):
        """
        Initialize secure logger.

        Args:
            name: Logger name (typically module name)
            level: Logging level (default: INFO)
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)

        # Add console handler if not already present
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setLevel(level)

            # Format: timestamp - name - level - message
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def _redact_message(self, msg: Any) -> str:
        """Redact sensitive data from log message"""
        if isinstance(msg, dict):
            return str(redact_dict(msg))
        else:
            return redact_sensitive_data(str(msg))

    def debug(self, msg: Any, *args, **kwargs):
        """Log debug message with redaction"""
        self.logger.debug(self._redact_message(msg), *args, **kwargs)

    def info(self, msg: Any, *args, **kwargs):
        """Log info message with redaction"""
        self.logger.info(self._redact_message(msg), *args, **kwargs)

    def warning(self, msg: Any, *args, **kwargs):
        """Log warning message with redaction"""
        self.logger.warning(self._redact_message(msg), *args, **kwargs)

    def error(self, msg: Any, *args, **kwargs):
        """Log error message with redaction"""
        self.logger.error(self._redact_message(msg), *args, **kwargs)

    def critical(self, msg: Any, *args, **kwargs):
        """Log critical message with redaction"""
        self.logger.critical(self._redact_message(msg), *args, **kwargs)

    def exception(self, msg: Any, *args, **kwargs):
        """Log exception with redaction"""
        self.logger.exception(self._redact_message(msg), *args, **kwargs)


# Convenience function to get a secure logger
def get_secure_logger(name: str, level: int = logging.INFO) -> SecureLogger:
    """
    Get a secure logger instance.

    Args:
        name: Logger name (typically __name__)
        level: Logging level (default: INFO)

    Returns:
        SecureLogger instance

    Example:
        logger = get_secure_logger(__name__)
        logger.info("Processing email from user@example.com")
    """
    return SecureLogger(name, level)


# Global logger for quick usage
logger = SecureLogger("executive_assistant")
