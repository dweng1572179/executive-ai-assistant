"""
Centralized retry logic for API calls.

This module provides a unified retry decorator that can be used across
Gmail, Calendar, and other API adapters. It handles transient failures
with exponential backoff.

Improvement: Audit Report #30 - Centralize retry logic
             Audit Report #5 - Add retry to calendar operations
"""

import logging
import time
from functools import wraps
from typing import Any, Callable, Tuple

from ..config.constants import RetryConfig

logger = logging.getLogger(__name__)


def api_retry(
    max_retries: int = RetryConfig.MAX_RETRIES,
    base_delay: float = RetryConfig.BASE_DELAY,
    max_delay: float = RetryConfig.MAX_DELAY,
    retryable_patterns: Tuple[str, ...] = RetryConfig.RETRYABLE_PATTERNS,
) -> Callable:
    """
    Retry decorator for API calls with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        base_delay: Base delay in seconds for exponential backoff (default: 1.0)
        max_delay: Maximum delay between retries (default: 10.0)
        retryable_patterns: Tuple of error patterns that should trigger retry

    Returns:
        Decorated function that retries on transient failures

    Example:
        @api_retry(max_retries=3)
        def fetch_emails(self):
            return self.service.users().messages().list(...).execute()
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception = None

            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)

                except Exception as e:
                    last_exception = e
                    error_str = str(e)

                    # Check if error is retryable
                    is_retryable = any(pattern in error_str for pattern in retryable_patterns)

                    # Don't retry on last attempt or non-retryable errors
                    if attempt >= max_retries - 1 or not is_retryable:
                        logger.error(f"API call failed: {func.__name__} - {error_str}", exc_info=True)
                        raise

                    # Calculate delay with exponential backoff
                    delay = min(base_delay * (2**attempt), max_delay)

                    logger.warning(
                        f"Retry {attempt + 1}/{max_retries} for {func.__name__} "
                        f"after {delay:.1f}s due to: {error_str}"
                    )

                    time.sleep(delay)

            # Should never reach here, but raise last exception if we do
            raise last_exception

        return wrapper

    return decorator


def gmail_retry(max_retries: int = 3, base_delay: float = 1.0) -> Callable:
    """
    Specialized retry decorator for Gmail API calls.

    This is a convenience wrapper around api_retry with Gmail-specific
    retryable error patterns.

    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        base_delay: Base delay in seconds for exponential backoff (default: 1.0)

    Returns:
        Decorated function that retries on Gmail API failures
    """
    return api_retry(max_retries=max_retries, base_delay=base_delay, retryable_patterns=RetryConfig.RETRYABLE_PATTERNS)


def calendar_retry(max_retries: int = 3, base_delay: float = 1.0) -> Callable:
    """
    Specialized retry decorator for Google Calendar API calls.

    This is a convenience wrapper around api_retry with Calendar-specific
    retryable error patterns.

    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        base_delay: Base delay in seconds for exponential backoff (default: 1.0)

    Returns:
        Decorated function that retries on Calendar API failures
    """
    return api_retry(max_retries=max_retries, base_delay=base_delay, retryable_patterns=RetryConfig.RETRYABLE_PATTERNS)


__all__ = ["api_retry", "gmail_retry", "calendar_retry"]
