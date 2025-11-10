"""
Retry Logic with Exponential Backoff (#P1-9).

Provides robust retry mechanisms for external API calls to handle:
- Transient network failures
- Rate limit errors (429)
- Temporary service unavailability (503)
- Timeouts

Strategy:
- Exponential backoff: 1s, 2s, 4s, 8s, 16s...
- Jitter to prevent thundering herd
- Configurable max retries and timeouts
- Specific handling for different error types
"""

import logging
import random
import time
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type

logger = logging.getLogger(__name__)


class RetryError(Exception):
    """Raised when all retry attempts are exhausted."""

    def __init__(self, message: str, last_exception: Optional[Exception] = None):
        self.message = message
        self.last_exception = last_exception
        super().__init__(self.message)


def exponential_backoff_with_jitter(
    attempt: int, base_delay: float = 1.0, max_delay: float = 60.0, jitter: bool = True
) -> float:
    """
    Calculate exponential backoff delay with optional jitter (#P1-9).

    Args:
        attempt: Current attempt number (0-indexed)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        jitter: Whether to add random jitter

    Returns:
        Delay in seconds
    """
    delay = min(base_delay * (2**attempt), max_delay)

    if jitter:
        # Add random jitter: ±25% of delay
        jitter_amount = delay * 0.25
        delay = delay + random.uniform(-jitter_amount, jitter_amount)

    return max(0, delay)  # Ensure non-negative


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[int, Exception], None]] = None,
) -> Callable:
    """
    Decorator to retry function with exponential backoff (#P1-9).

    Args:
        max_retries: Maximum number of retry attempts (default: 3)
        base_delay: Base delay between retries in seconds (default: 1.0)
        max_delay: Maximum delay in seconds (default: 60.0)
        exceptions: Tuple of exception types to retry on (default: all exceptions)
        on_retry: Optional callback function(attempt, exception) called on retry

    Example:
        @retry_with_backoff(max_retries=3, base_delay=2.0, exceptions=(TimeoutError, ConnectionError))
        def call_external_api():
            response = requests.get('https://api.example.com/data')
            return response.json()

    Returns:
        Decorator function
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)

                except exceptions as e:
                    last_exception = e

                    if attempt < max_retries:
                        delay = exponential_backoff_with_jitter(attempt, base_delay=base_delay, max_delay=max_delay)

                        logger.warning(
                            f"Retry {attempt + 1}/{max_retries} for {func.__name__} "
                            f"after {delay:.2f}s due to: {type(e).__name__}: {e}"
                        )

                        # Call on_retry callback if provided
                        if on_retry:
                            try:
                                on_retry(attempt, e)
                            except Exception as callback_error:
                                logger.error(f"on_retry callback failed: {callback_error}")

                        time.sleep(delay)
                    else:
                        # Max retries exhausted
                        logger.error(
                            f"Max retries ({max_retries}) exhausted for {func.__name__}. "
                            f"Last error: {type(e).__name__}: {e}"
                        )
                        raise RetryError(
                            f"Failed after {max_retries} retries: {type(e).__name__}: {e}", last_exception=e
                        )

            # Should never reach here, but just in case
            raise RetryError(f"Unexpected error in retry logic for {func.__name__}", last_exception=last_exception)

        return wrapper

    return decorator


def retry_on_rate_limit(max_retries: int = 5, base_delay: float = 5.0, max_delay: float = 300.0) -> Callable:
    """
    Specialized retry decorator for rate limit errors (429) (#P1-9).

    Uses longer delays suitable for rate limiting scenarios.

    Args:
        max_retries: Maximum number of retry attempts (default: 5)
        base_delay: Base delay in seconds (default: 5.0)
        max_delay: Maximum delay in seconds (default: 300.0 = 5 minutes)

    Example:
        @retry_on_rate_limit(max_retries=5, base_delay=10.0)
        def call_gmail_api():
            return gmail_service.users().messages().list(userId='me').execute()

    Returns:
        Decorator function
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)

                except Exception as e:
                    # Check if this is a rate limit error
                    error_str = str(e).lower()
                    is_rate_limit = (
                        "429" in error_str
                        or "rate limit" in error_str
                        or "quota" in error_str
                        or "too many requests" in error_str
                    )

                    if not is_rate_limit:
                        # Not a rate limit error - re-raise immediately
                        raise

                    last_exception = e

                    if attempt < max_retries:
                        # Use longer backoff for rate limits
                        delay = exponential_backoff_with_jitter(attempt, base_delay=base_delay, max_delay=max_delay)

                        logger.warning(
                            f"Rate limit hit for {func.__name__}. "
                            f"Retry {attempt + 1}/{max_retries} after {delay:.2f}s"
                        )

                        time.sleep(delay)
                    else:
                        logger.error(
                            f"Max retries ({max_retries}) exhausted for {func.__name__} " f"due to rate limiting"
                        )
                        raise RetryError(f"Rate limit exceeded after {max_retries} retries", last_exception=e)

            raise RetryError(f"Unexpected error in rate limit retry for {func.__name__}", last_exception=last_exception)

        return wrapper

    return decorator


def retry_async_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
) -> Callable:
    """
    Async version of retry_with_backoff for async functions (#P1-9).

    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        exceptions: Tuple of exception types to retry on

    Returns:
        Decorator function for async functions
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            import asyncio

            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)

                except exceptions as e:
                    last_exception = e

                    if attempt < max_retries:
                        delay = exponential_backoff_with_jitter(attempt, base_delay=base_delay, max_delay=max_delay)

                        logger.warning(
                            f"Async retry {attempt + 1}/{max_retries} for {func.__name__} "
                            f"after {delay:.2f}s due to: {type(e).__name__}: {e}"
                        )

                        await asyncio.sleep(delay)
                    else:
                        logger.error(f"Max retries ({max_retries}) exhausted for async {func.__name__}")
                        raise RetryError(
                            f"Failed after {max_retries} retries: {type(e).__name__}: {e}", last_exception=e
                        )

            raise RetryError(
                f"Unexpected error in async retry logic for {func.__name__}", last_exception=last_exception
            )

        return wrapper

    return decorator
