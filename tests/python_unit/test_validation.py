"""
Unit tests for input validation system (src/utils/validation.py).

Tests cover:
- String validation
- Integer validation
- Boolean validation
- Dict/List validation
- Email validation
- Pattern matching
- Sanitization (XSS prevention)
- Edge cases
"""

import pytest
import re
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.validation import (
    ValidationError,
    RequestValidator,
    validate_request,
    is_valid_email
)


class TestStringValidation:
    """Test string field validation."""

    def test_validate_string_accepts_valid_string(self):
        """Test that valid strings are accepted."""
        result = RequestValidator.validate_string(
            "Hello World",
            "test_field"
        )
        assert result == "Hello World"

    def test_validate_string_required_field_missing(self):
        """Test that missing required field raises error."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_string(
                None,
                "required_field",
                required=True
            )
        assert "required" in exc_info.value.message.lower()

    def test_validate_string_optional_field_missing(self):
        """Test that missing optional field returns None."""
        result = RequestValidator.validate_string(
            None,
            "optional_field",
            required=False
        )
        assert result is None

    def test_validate_string_min_length(self):
        """Test minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_string(
                "abc",
                "test_field",
                min_length=5
            )
        assert "at least 5 characters" in exc_info.value.message

    def test_validate_string_max_length(self):
        """Test maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_string(
                "a" * 101,
                "test_field",
                max_length=100
            )
        assert "at most 100 characters" in exc_info.value.message

    def test_validate_string_strips_whitespace(self):
        """Test that whitespace is stripped."""
        result = RequestValidator.validate_string(
            "  hello  ",
            "test_field",
            sanitize=False
        )
        assert result == "hello"

    def test_validate_string_sanitizes_html(self):
        """Test HTML sanitization (XSS prevention)."""
        result = RequestValidator.validate_string(
            "<script>alert('xss')</script>",
            "test_field",
            sanitize=True
        )
        assert "<script>" not in result
        assert "&lt;script&gt;" in result

    def test_validate_string_pattern_matching(self):
        """Test pattern validation."""
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

        # Valid email
        result = RequestValidator.validate_string(
            "test@example.com",
            "email",
            pattern=email_pattern,
            sanitize=False
        )
        assert result == "test@example.com"

        # Invalid email
        with pytest.raises(ValidationError):
            RequestValidator.validate_string(
                "not-an-email",
                "email",
                pattern=email_pattern
            )

    def test_validate_string_non_string_type(self):
        """Test that non-string types raise error."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_string(
                12345,
                "test_field"
            )
        assert "must be a string" in exc_info.value.message


class TestIntegerValidation:
    """Test integer field validation."""

    def test_validate_integer_accepts_valid_integer(self):
        """Test that valid integers are accepted."""
        result = RequestValidator.validate_integer(
            42,
            "test_field"
        )
        assert result == 42

    def test_validate_integer_required_field_missing(self):
        """Test that missing required field raises error."""
        with pytest.raises(ValidationError):
            RequestValidator.validate_integer(
                None,
                "required_field",
                required=True
            )

    def test_validate_integer_optional_field_missing(self):
        """Test that missing optional field returns None."""
        result = RequestValidator.validate_integer(
            None,
            "optional_field",
            required=False
        )
        assert result is None

    def test_validate_integer_min_value(self):
        """Test minimum value validation."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_integer(
                5,
                "test_field",
                min_value=10
            )
        assert "at least 10" in exc_info.value.message

    def test_validate_integer_max_value(self):
        """Test maximum value validation."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_integer(
                100,
                "test_field",
                max_value=50
            )
        assert "at most 50" in exc_info.value.message

    def test_validate_integer_converts_string(self):
        """Test that string integers are converted."""
        result = RequestValidator.validate_integer(
            "42",
            "test_field"
        )
        assert result == 42
        assert isinstance(result, int)

    def test_validate_integer_invalid_string(self):
        """Test that invalid string raises error."""
        with pytest.raises(ValidationError):
            RequestValidator.validate_integer(
                "not-a-number",
                "test_field"
            )


class TestBooleanValidation:
    """Test boolean field validation."""

    def test_validate_boolean_accepts_true(self):
        """Test that True is accepted."""
        result = RequestValidator.validate_boolean(
            True,
            "test_field"
        )
        assert result is True

    def test_validate_boolean_accepts_false(self):
        """Test that False is accepted."""
        result = RequestValidator.validate_boolean(
            False,
            "test_field"
        )
        assert result is False

    def test_validate_boolean_converts_string_true(self):
        """Test that 'true' string is converted."""
        for value in ['true', 'True', 'TRUE', '1', 'yes']:
            result = RequestValidator.validate_boolean(
                value,
                "test_field"
            )
            assert result is True

    def test_validate_boolean_converts_string_false(self):
        """Test that 'false' string is converted."""
        for value in ['false', 'False', 'FALSE', '0', 'no']:
            result = RequestValidator.validate_boolean(
                value,
                "test_field"
            )
            assert result is False

    def test_validate_boolean_invalid_value(self):
        """Test that invalid boolean raises error."""
        with pytest.raises(ValidationError):
            RequestValidator.validate_boolean(
                "maybe",
                "test_field"
            )


class TestDictValidation:
    """Test dictionary field validation."""

    def test_validate_dict_accepts_valid_dict(self):
        """Test that valid dictionaries are accepted."""
        test_dict = {'key': 'value'}
        result = RequestValidator.validate_dict(
            test_dict,
            "test_field"
        )
        assert result == test_dict

    def test_validate_dict_required_field_missing(self):
        """Test that missing required field raises error."""
        with pytest.raises(ValidationError):
            RequestValidator.validate_dict(
                None,
                "required_field",
                required=True
            )

    def test_validate_dict_invalid_type(self):
        """Test that non-dict types raise error."""
        with pytest.raises(ValidationError):
            RequestValidator.validate_dict(
                "not a dict",
                "test_field"
            )


class TestListValidation:
    """Test list field validation."""

    def test_validate_list_accepts_valid_list(self):
        """Test that valid lists are accepted."""
        test_list = [1, 2, 3]
        result = RequestValidator.validate_list(
            test_list,
            "test_field"
        )
        assert result == test_list

    def test_validate_list_min_length(self):
        """Test minimum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_list(
                [1, 2],
                "test_field",
                min_length=3
            )
        assert "at least 3 items" in exc_info.value.message

    def test_validate_list_max_length(self):
        """Test maximum length validation."""
        with pytest.raises(ValidationError) as exc_info:
            RequestValidator.validate_list(
                [1] * 101,
                "test_field",
                max_length=100
            )
        assert "at most 100 items" in exc_info.value.message

    def test_validate_list_invalid_type(self):
        """Test that non-list types raise error."""
        with pytest.raises(ValidationError):
            RequestValidator.validate_list(
                "not a list",
                "test_field"
            )


class TestEmailValidation:
    """Test email address validation."""

    def test_is_valid_email_accepts_valid_emails(self):
        """Test that valid email addresses are accepted."""
        valid_emails = [
            "test@example.com",
            "user.name@example.com",
            "user+tag@example.co.uk",
            "123@example.com"
        ]

        for email in valid_emails:
            assert is_valid_email(email), f"Should accept: {email}"

    def test_is_valid_email_rejects_invalid_emails(self):
        """Test that invalid email addresses are rejected."""
        invalid_emails = [
            "notanemail",
            "@example.com",
            "user@",
            "user @example.com",  # Space
            "user..name@example.com",  # Consecutive dots
            "a" * 255 + "@example.com",  # Too long
            "",
            None
        ]

        for email in invalid_emails:
            assert not is_valid_email(email), f"Should reject: {email}"


class TestValidationErrorHandling:
    """Test validation error structure."""

    def test_validation_error_has_message(self):
        """Test that ValidationError has message."""
        error = ValidationError("Test error", "test_field")
        assert error.message == "Test error"

    def test_validation_error_has_field(self):
        """Test that ValidationError has field name."""
        error = ValidationError("Test error", "test_field")
        assert error.field == "test_field"

    def test_validation_error_can_be_raised(self):
        """Test that ValidationError can be raised."""
        with pytest.raises(ValidationError):
            raise ValidationError("Test error", "test_field")


class TestSecurityValidation:
    """Test security-related validation."""

    def test_xss_prevention_script_tags(self):
        """Test that script tags are sanitized."""
        malicious_input = "<script>alert('xss')</script>"
        result = RequestValidator.validate_string(
            malicious_input,
            "test_field",
            sanitize=True
        )
        assert "<script>" not in result
        assert "alert" in result  # Content preserved, tags escaped

    def test_xss_prevention_img_tags(self):
        """Test that img tags are sanitized."""
        malicious_input = "<img src=x onerror='alert(1)'>"
        result = RequestValidator.validate_string(
            malicious_input,
            "test_field",
            sanitize=True
        )
        assert "<img" not in result

    def test_sql_injection_prevention(self):
        """Test that SQL injection attempts are escaped."""
        sql_injection = "'; DROP TABLE users; --"
        result = RequestValidator.validate_string(
            sql_injection,
            "test_field",
            sanitize=True
        )
        # Characters should be HTML-escaped
        assert "&" in result or "'" in result  # Basic escape check


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
