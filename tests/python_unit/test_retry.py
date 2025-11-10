"""
Unit tests for retry logic with exponential backoff (src/utils/retry.py).

Tests cover:
- Exponential backoff calculation
- Retry decorator functionality
- Rate limit handling
- Exception handling
- Max retries enforcement
- Jitter randomization
"""

import pytest
import time
import sys
from pathlib import Path
from unittest.mock import Mock, patch

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.retry import (
    exponential_backoff_with_jitter,
    retry_with_backoff,
    retry_on_rate_limit,
    RetryError
)


class TestExponentialBackoff:
    """Test exponential backoff calculation."""

    def test_backoff_increases_exponentially(self):
        """Test that backoff delay increases exponentially."""
        delays = [
            exponential_backoff_with_jitter(i, base_delay=1.0, jitter=False)
            for i in range(5)
        ]

        # Should be: 1, 2, 4, 8, 16
        assert delays[0] == 1.0
        assert delays[1] == 2.0
        assert delays[2] == 4.0
        assert delays[3] == 8.0
        assert delays[4] == 16.0

    def test_backoff_respects_max_delay(self):
        """Test that backoff respects maximum delay."""
        delay = exponential_backoff_with_jitter(
            10,  # Large attempt number
            base_delay=1.0,
            max_delay=30.0,
            jitter=False
        )

        assert delay <= 30.0

    def test_backoff_with_jitter_varies(self):
        """Test that jitter creates variation in delays."""
        delays = [
            exponential_backoff_with_jitter(2, base_delay=1.0, jitter=True)
            for _ in range(10)
        ]

        # With jitter, delays should vary
        unique_delays = set(delays)
        assert len(unique_delays) > 1  # Should have variation

    def test_backoff_without_jitter_consistent(self):
        """Test that without jitter, delays are consistent."""
        delays = [
            exponential_backoff_with_jitter(2, base_delay=1.0, jitter=False)
            for _ in range(5)
        ]

        # Without jitter, all delays should be same
        assert len(set(delays)) == 1

    def test_backoff_non_negative(self):
        """Test that backoff delay is never negative."""
        for attempt in range(10):
            delay = exponential_backoff_with_jitter(attempt, base_delay=0.5)
            assert delay >= 0


class TestRetryDecorator:
    """Test @retry_with_backoff decorator."""

    def test_retry_succeeds_on_first_attempt(self):
        """Test that function succeeding on first attempt works."""
        call_count = [0]

        @retry_with_backoff(max_retries=3)
        def succeeding_function():
            call_count[0] += 1
            return "success"

        result = succeeding_function()

        assert result == "success"
        assert call_count[0] == 1  # Called only once

    def test_retry_succeeds_after_failures(self):
        """Test that function succeeding after failures works."""
        call_count = [0]

        @retry_with_backoff(max_retries=3, base_delay=0.01)
        def eventually_succeeding():
            call_count[0] += 1
            if call_count[0] < 3:
                raise ConnectionError("Failed")
            return "success"

        result = eventually_succeeding()

        assert result == "success"
        assert call_count[0] == 3  # Failed twice, succeeded on third

    def test_retry_fails_after_max_retries(self):
        """Test that function fails after exhausting retries."""
        call_count = [0]

        @retry_with_backoff(max_retries=2, base_delay=0.01)
        def always_failing():
            call_count[0] += 1
            raise ValueError("Always fails")

        with pytest.raises(RetryError) as exc_info:
            always_failing()

        assert call_count[0] == 3  # Initial + 2 retries
        assert "Failed after 2 retries" in str(exc_info.value)

    def test_retry_only_on_specified_exceptions(self):
        """Test that retry only happens for specified exceptions."""
        call_count = [0]

        @retry_with_backoff(
            max_retries=3,
            base_delay=0.01,
            exceptions=(ConnectionError, TimeoutError)
        )
        def selective_retry():
            call_count[0] += 1
            if call_count[0] == 1:
                raise ValueError("Different error")
            return "success"

        # ValueError should not be retried, should raise immediately
        with pytest.raises(ValueError):
            selective_retry()

        assert call_count[0] == 1  # No retry

    def test_retry_calls_on_retry_callback(self):
        """Test that on_retry callback is called."""
        callback_calls = []

        def callback(attempt, exception):
            callback_calls.append((attempt, type(exception).__name__))

        @retry_with_backoff(
            max_retries=2,
            base_delay=0.01,
            on_retry=callback
        )
        def failing_function():
            if len(callback_calls) < 2:
                raise ConnectionError("Failed")
            return "success"

        failing_function()

        assert len(callback_calls) == 2
        assert callback_calls[0][0] == 0  # First attempt
        assert callback_calls[1][0] == 1  # Second attempt

    def test_retry_preserves_function_metadata(self):
        """Test that decorator preserves function metadata."""
        @retry_with_backoff(max_retries=3)
        def documented_function():
            """This is a documented function."""
            return "success"

        assert documented_function.__name__ == "documented_function"
        assert "documented function" in documented_function.__doc__


class TestRateLimitRetry:
    """Test rate limit specific retry logic."""

    def test_rate_limit_retry_on_429_error(self):
        """Test retry on 429 rate limit error."""
        call_count = [0]

        @retry_on_rate_limit(max_retries=2, base_delay=0.01, max_delay=1.0)
        def rate_limited_function():
            call_count[0] += 1
            if call_count[0] < 2:
                raise Exception("429 Too Many Requests")
            return "success"

        result = rate_limited_function()

        assert result == "success"
        assert call_count[0] == 2  # Retried once

    def test_rate_limit_retry_on_quota_error(self):
        """Test retry on quota exceeded error."""
        call_count = [0]

        @retry_on_rate_limit(max_retries=2, base_delay=0.01, max_delay=1.0)
        def quota_limited_function():
            call_count[0] += 1
            if call_count[0] < 2:
                raise Exception("Quota exceeded")
            return "success"

        result = quota_limited_function()

        assert result == "success"
        assert call_count[0] == 2

    def test_rate_limit_no_retry_on_other_errors(self):
        """Test that non-rate-limit errors are not retried."""
        call_count = [0]

        @retry_on_rate_limit(max_retries=3, base_delay=0.01)
        def other_error_function():
            call_count[0] += 1
            raise ValueError("Different error")

        with pytest.raises(ValueError):
            other_error_function()

        assert call_count[0] == 1  # Not retried

    def test_rate_limit_fails_after_max_retries(self):
        """Test that rate limit retry fails after max attempts."""
        call_count = [0]

        @retry_on_rate_limit(max_retries=2, base_delay=0.01, max_delay=0.1)
        def always_rate_limited():
            call_count[0] += 1
            raise Exception("429 Too Many Requests")

        with pytest.raises(RetryError) as exc_info:
            always_rate_limited()

        assert call_count[0] == 3  # Initial + 2 retries
        assert "Rate limit exceeded" in str(exc_info.value)


class TestRetryTiming:
    """Test retry timing and delays."""

    def test_retry_delays_between_attempts(self):
        """Test that there are delays between retry attempts."""
        timestamps = []

        @retry_with_backoff(max_retries=2, base_delay=0.05, max_delay=0.2)
        def timed_function():
            timestamps.append(time.time())
            if len(timestamps) < 3:
                raise ConnectionError("Failed")
            return "success"

        timed_function()

        # Verify delays exist between attempts
        assert len(timestamps) == 3
        delay1 = timestamps[1] - timestamps[0]
        delay2 = timestamps[2] - timestamps[1]

        # Should have some delay (at least 0.04s with base of 0.05s allowing for jitter)
        assert delay1 >= 0.04
        assert delay2 >= 0.08  # Second delay should be longer


class TestRetryErrorHandling:
    """Test error handling in retry logic."""

    def test_retry_error_contains_last_exception(self):
        """Test that RetryError contains last exception."""
        @retry_with_backoff(max_retries=2, base_delay=0.01)
        def failing_function():
            raise ValueError("Original error")

        with pytest.raises(RetryError) as exc_info:
            failing_function()

        assert exc_info.value.last_exception is not None
        assert isinstance(exc_info.value.last_exception, ValueError)

    def test_retry_error_has_message(self):
        """Test that RetryError has descriptive message."""
        @retry_with_backoff(max_retries=1, base_delay=0.01)
        def failing_function():
            raise ConnectionError("Network failed")

        with pytest.raises(RetryError) as exc_info:
            failing_function()

        assert "Failed after 1 retries" in exc_info.value.message
        assert "ConnectionError" in exc_info.value.message


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_retry_with_zero_max_retries(self):
        """Test retry with max_retries=0 (no retries)."""
        call_count = [0]

        @retry_with_backoff(max_retries=0, base_delay=0.01)
        def no_retry_function():
            call_count[0] += 1
            if call_count[0] == 1:
                raise ValueError("First attempt fails")
            return "success"

        with pytest.raises(RetryError):
            no_retry_function()

        assert call_count[0] == 1  # Only initial attempt, no retries

    def test_retry_with_very_small_delay(self):
        """Test retry with very small base delay."""
        @retry_with_backoff(max_retries=2, base_delay=0.001)
        def fast_retry_function():
            return "success"

        result = fast_retry_function()
        assert result == "success"

    def test_retry_preserves_return_values(self):
        """Test that retry preserves various return value types."""
        @retry_with_backoff(max_retries=2)
        def returns_dict():
            return {'key': 'value'}

        @retry_with_backoff(max_retries=2)
        def returns_list():
            return [1, 2, 3]

        @retry_with_backoff(max_retries=2)
        def returns_none():
            return None

        assert returns_dict() == {'key': 'value'}
        assert returns_list() == [1, 2, 3]
        assert returns_none() is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
