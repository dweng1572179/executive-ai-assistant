"""
Configuration constants for the Executive AI Assistant.

This module centralizes all magic numbers, timeouts, limits, and configuration
values used throughout the application. Import from this module instead of
hardcoding values.

Improvement: Audit Report #29 - Extract magic numbers to constants
"""

from typing import Final


class EmailConfig:
    """Email fetching and processing configuration"""

    # Batch processing
    BATCH_SIZE: Final[int] = 10
    BATCH_DELAY_MS: Final[int] = 300  # Reduced from 1000ms for 3.3x speedup (#14)
    FETCH_LIMIT: Final[int] = 50

    # Email body limits
    BODY_MAX_SIZE: Final[int] = 50000  # 50KB limit for email bodies

    # Person search
    PERSON_SEARCH_MAX_RESULTS: Final[int] = 20
    PERSON_SEARCH_CACHE_SIZE: Final[int] = 100


class CacheConfig:
    """Caching configuration for various components"""

    # Contact cache
    CONTACT_CACHE_TTL_HOURS: Final[int] = 24
    CONTACT_CACHE_MAX_SIZE: Final[int] = 1000

    # Tone profile cache
    TONE_PROFILE_CACHE_SECONDS: Final[int] = 3600  # 1 hour

    # Calendar cache
    CALENDAR_CACHE_SIZE: Final[int] = 20
    CALENDAR_CACHE_TTL_HOURS: Final[int] = 1


class APIConfig:
    """External API configuration"""

    # OpenAI settings
    OPENAI_MAX_TOKENS: Final[int] = 500
    OPENAI_TEMPERATURE: Final[float] = 0.7
    OPENAI_RECENT_EMAIL_CUTOFF: Final[int] = 3  # Full details for 3 most recent

    # Google API quotas
    GMAIL_DAILY_QUOTA: Final[int] = 10000
    GMAIL_REQUESTS_PER_MINUTE: Final[int] = 250


class RetryConfig:
    """Retry logic configuration"""

    MAX_RETRIES: Final[int] = 3
    BASE_DELAY: Final[float] = 1.0
    MAX_DELAY: Final[float] = 10.0

    # Retryable error patterns
    RETRYABLE_PATTERNS: Final[tuple] = (
        "SSL",
        "socket",
        "Connection",
        "timeout",
        "429",
        "503",
        "500",
        "Temporary failure",
    )


class DatabaseConfig:
    """Database configuration"""

    # SQLite settings
    DEFAULT_DB_PATH: Final[str] = "data/email_cache.db"
    CONNECTION_TIMEOUT: Final[float] = 30.0
    CONNECTION_POOL_SIZE: Final[int] = 5

    # Query limits
    UNREAD_EMAIL_LIMIT: Final[int] = 50
    THREAD_EMAIL_LIMIT: Final[int] = 100


class SecurityConfig:
    """Security-related configuration"""

    # Rate limiting (requests per time period)
    # Increased for development - auth endpoints are called multiple times on startup
    RATE_LIMIT_DEFAULT: Final[str] = "1000 per day, 200 per hour"
    RATE_LIMIT_EMAIL_SEND: Final[str] = "10 per minute"
    RATE_LIMIT_CHAT: Final[str] = "60 per hour"

    # CORS
    DEFAULT_CORS_ORIGINS: Final[str] = "http://localhost:5173"

    # Secret key length
    SECRET_KEY_LENGTH: Final[int] = 32


class ClassificationConfig:
    """Email classification configuration"""

    BATCH_SIZE: Final[int] = 100
    PARALLEL_WORKERS: Final[int] = 5
    CONFIDENCE_THRESHOLD: Final[float] = 0.7


class CalendarConfig:
    """Calendar configuration"""

    # Timezone settings
    DEFAULT_TIMEZONE: Final[str] = "America/Los_Angeles"  # Configurable timezone (#31)

    # Event defaults
    EVENT_DURATION_DEFAULT_MINUTES: Final[int] = 60
    WORKING_HOURS_START: Final[int] = 9  # 9 AM
    WORKING_HOURS_END: Final[int] = 17  # 5 PM


# Convenience exports
__all__ = [
    "EmailConfig",
    "CacheConfig",
    "APIConfig",
    "RetryConfig",
    "DatabaseConfig",
    "SecurityConfig",
    "ClassificationConfig",
    "CalendarConfig",
]
