"""
Input Validation Utilities

Provides validation functions for email addresses, paths, and other user inputs
to prevent injection attacks and security vulnerabilities.

Improvement: Audit Report #21 - Add path validation
             Audit Report #2 - Add email validation
             Audit Report #24 - Add input sanitization
"""

import os
import re
from pathlib import Path
from typing import Optional


def is_valid_email(email: str) -> bool:
    """
    Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        True if email is valid, False otherwise

    Examples:
        >>> is_valid_email("user@example.com")
        True
        >>> is_valid_email("invalid.email")
        False
        >>> is_valid_email("user@")
        False
    """
    if not email or not isinstance(email, str):
        return False

    # RFC 5322 compliant email regex (simplified)
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"

    # Additional checks
    if len(email) > 254:  # RFC 5321 maximum
        return False

    if ".." in email:  # No consecutive dots
        return False

    return re.match(pattern, email) is not None


def sanitize_subject(subject: str) -> Optional[str]:
    """
    Sanitize email subject to prevent header injection.

    Args:
        subject: Email subject line

    Returns:
        Sanitized subject or None if invalid

    Examples:
        >>> sanitize_subject("Meeting Tomorrow")
        'Meeting Tomorrow'
        >>> sanitize_subject("Subject\\nBcc: hacker@evil.com")
        None
    """
    if not subject or not isinstance(subject, str):
        return None

    # Reject subjects with newlines (header injection)
    if "\n" in subject or "\r" in subject:
        return None

    # Limit length
    if len(subject) > 998:  # RFC 5322 line length limit
        return None

    return subject.strip()


def sanitize_email_body(body: str, max_size: int = 50000) -> Optional[str]:
    """
    Sanitize email body and enforce size limits.

    Args:
        body: Email body content
        max_size: Maximum allowed size in characters

    Returns:
        Sanitized body or None if invalid
    """
    if not body or not isinstance(body, str):
        return None

    # Enforce size limit
    if len(body) > max_size:
        return None

    return body.strip()


def sanitize_html(text: str, max_length: int = 10000) -> str:
    """
    Remove all HTML tags and sanitize text to prevent XSS attacks.

    This is more aggressive than html.escape() - it completely strips HTML tags
    rather than escaping them. Use this for user inputs that should be plain text.

    Args:
        text: Text that may contain HTML
        max_length: Maximum allowed length

    Returns:
        Sanitized plain text (empty string if nothing left after sanitization)

    Examples:
        >>> sanitize_html("<script>alert('XSS')</script>Hello")
        'Hello'
        >>> sanitize_html("<b>Bold</b> text")
        'Bold text'
    """
    if not text or not isinstance(text, str):
        return ""

    # Remove all HTML tags using regex
    # Pattern matches: <anything> or </anything>
    clean_text = re.sub(r'<[^>]+>', '', text)

    # Also escape any remaining HTML entities as extra safety
    clean_text = html.escape(clean_text)

    # Remove any null bytes or control characters
    clean_text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', clean_text)

    result = clean_text.strip()

    # Enforce length limit AFTER sanitization
    if len(result) > max_length:
        return result[:max_length]

    return result


def sanitize_unicode(text: str, max_length: int = 10000) -> str:
    """
    Sanitize Unicode text to handle international characters properly.

    Ensures text is valid UTF-8 and handles emoji/special characters gracefully.

    Args:
        text: Text with potential Unicode characters
        max_length: Maximum allowed length

    Returns:
        Sanitized Unicode text (truncated if too long)

    Examples:
        >>> sanitize_unicode("会议 Meeting 📅")
        '会议 Meeting 📅'
        >>> sanitize_unicode("🎉" * 1000)
        '🎉🎉🎉...'  # Truncated to max_length
    """
    if not text or not isinstance(text, str):
        return ""

    try:
        # Ensure text is valid UTF-8
        # Try to encode/decode to catch any encoding issues
        text = text.encode('utf-8', errors='ignore').decode('utf-8')

        # Normalize Unicode (NFC form - composed characters)
        import unicodedata
        text = unicodedata.normalize('NFC', text)

        # Remove null bytes and other problematic control characters
        text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)

        result = text.strip()

        # Enforce length limit (count characters, not bytes) - truncate if too long
        if len(result) > max_length:
            return result[:max_length]

        return result

    except (UnicodeDecodeError, UnicodeEncodeError):
        return ""


def sanitize_text_input(text: str, allow_html: bool = False, max_length: int = 10000) -> Optional[str]:
    """
    Comprehensive text sanitization combining HTML and Unicode handling.

    This is the recommended function for all user text inputs.

    Args:
        text: User input text
        allow_html: If False, strips all HTML tags. If True, only escapes them.
        max_length: Maximum allowed length

    Returns:
        Sanitized text or None if result is empty after sanitization

    Examples:
        >>> sanitize_text_input("<script>alert('XSS')</script>Meeting 会议")
        'Meeting 会议'
        >>> sanitize_text_input("Normal text with 🎉 emoji")
        'Normal text with 🎉 emoji'
    """
    if not text or not isinstance(text, str):
        return None

    # First, handle Unicode properly
    text = sanitize_unicode(text, max_length)
    if not text:  # Empty after Unicode sanitization
        return None

    # Then handle HTML
    if allow_html:
        # Just escape HTML entities
        text = html.escape(text)
    else:
        # Strip all HTML tags completely
        text = sanitize_html(text, max_length)

    # Return None if empty after sanitization
    if not text or not text.strip():
        return None

    return text


def validate_person_name(name: str) -> bool:
    """
    Validate person name format for searches.

    Args:
        name: Person's name

    Returns:
        True if valid, False otherwise
    """
    if not name or not isinstance(name, str):
        return False

    # Allow letters, spaces, hyphens, apostrophes
    pattern = r"^[a-zA-Z\s'-]+$"

    if len(name) < 2 or len(name) > 100:
        return False

    return re.match(pattern, name) is not None


def validate_db_path(db_path: str, project_root: Optional[str] = None) -> str:
    """
    Validate database path to prevent path traversal attacks.

    Ensures the database file is within the project directory and
    creates parent directories if needed.

    Args:
        db_path: Path to database file
        project_root: Project root directory (defaults to current working directory)

    Returns:
        Absolute validated path

    Raises:
        ValueError: If path is invalid or outside project directory

    Examples:
        >>> validate_db_path("data/email_cache.db")
        '/path/to/project/data/email_cache.db'
        >>> validate_db_path("../../etc/passwd")
        ValueError: Invalid DB path: ../../etc/passwd
    """
    if not db_path or not isinstance(db_path, str):
        raise ValueError(f"Invalid DB path: {db_path}")

    # Resolve to absolute path
    abs_path = os.path.abspath(db_path)

    # Get project root
    if project_root is None:
        project_root = os.path.abspath(os.getcwd())
    else:
        project_root = os.path.abspath(project_root)

    # Ensure path is within project directory
    if not abs_path.startswith(project_root):
        raise ValueError(f"Invalid DB path: {db_path} - must be within project directory")

    # Ensure it's a .db file
    if not abs_path.endswith(".db"):
        raise ValueError(f"Invalid DB path: {db_path} - must be a .db file")

    # Create parent directory if it doesn't exist
    parent_dir = os.path.dirname(abs_path)
    if not os.path.exists(parent_dir):
        os.makedirs(parent_dir, exist_ok=True)

    return abs_path


def validate_file_path(file_path: str, allowed_extensions: Optional[list] = None) -> bool:
    """
    Validate file path for security.

    Args:
        file_path: Path to validate
        allowed_extensions: List of allowed file extensions (e.g., ['.txt', '.json'])

    Returns:
        True if path is valid, False otherwise

    Examples:
        >>> validate_file_path("data/config.json", ['.json'])
        True
        >>> validate_file_path("/etc/passwd")
        False
    """
    if not file_path or not isinstance(file_path, str):
        return False

    try:
        path = Path(file_path)

        # Check for path traversal attempts
        if ".." in file_path or file_path.startswith("/etc"):
            return False

        # Check extension if specified
        if allowed_extensions and path.suffix not in allowed_extensions:
            return False

        return True

    except Exception:
        return False


# ============================================================================
# Enhanced Input Validation for API Endpoints (#P1-8)
# ============================================================================

import html
from functools import wraps

from flask import jsonify, request


class ValidationError(Exception):
    """Raised when validation fails (#P1-8)."""

    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(self.message)


class RequestValidator:
    """
    Comprehensive request validator for API endpoints (#P1-8).

    Validates incoming JSON request data against defined schemas.
    """

    # Common regex patterns
    EMAIL_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{10,}$")  # Gmail message IDs
    THREAD_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{10,}$")  # Gmail thread IDs
    SESSION_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{8,64}$")
    LABEL_PATTERN = re.compile(r"^[A-Z_]{1,50}$")  # Gmail labels

    @staticmethod
    def validate_string(
        value,
        field_name: str,
        required: bool = True,
        min_length: int = 0,
        max_length: int = 10000,
        pattern: Optional[re.Pattern] = None,
        sanitize: bool = True,
    ) -> Optional[str]:
        """Validate string field with optional sanitization (#P1-8)."""
        if value is None or value == "":
            if required:
                raise ValidationError(f"{field_name} is required", field_name)
            return None

        if not isinstance(value, str):
            raise ValidationError(f"{field_name} must be a string", field_name)

        value = value.strip()

        if len(value) < min_length:
            raise ValidationError(f"{field_name} must be at least {min_length} characters", field_name)

        if len(value) > max_length:
            raise ValidationError(f"{field_name} must be at most {max_length} characters", field_name)

        if pattern and not pattern.match(value):
            raise ValidationError(f"{field_name} has invalid format", field_name)

        # Sanitize HTML to prevent XSS (#P1-8)
        if sanitize:
            value = html.escape(value)

        return value

    @staticmethod
    def validate_integer(
        value, field_name: str, required: bool = True, min_value: Optional[int] = None, max_value: Optional[int] = None
    ) -> Optional[int]:
        """Validate integer field (#P1-8)."""
        if value is None:
            if required:
                raise ValidationError(f"{field_name} is required", field_name)
            return None

        if not isinstance(value, int):
            try:
                value = int(value)
            except (ValueError, TypeError):
                raise ValidationError(f"{field_name} must be an integer", field_name)

        if min_value is not None and value < min_value:
            raise ValidationError(f"{field_name} must be at least {min_value}", field_name)

        if max_value is not None and value > max_value:
            raise ValidationError(f"{field_name} must be at most {max_value}", field_name)

        return value

    @staticmethod
    def validate_boolean(value, field_name: str, required: bool = True) -> Optional[bool]:
        """Validate boolean field (#P1-8)."""
        if value is None:
            if required:
                raise ValidationError(f"{field_name} is required", field_name)
            return None

        if not isinstance(value, bool):
            if isinstance(value, str):
                if value.lower() in ("true", "1", "yes"):
                    return True
                elif value.lower() in ("false", "0", "no"):
                    return False
            raise ValidationError(f"{field_name} must be a boolean", field_name)

        return value

    @staticmethod
    def validate_dict(value, field_name: str, required: bool = True) -> Optional[dict]:
        """Validate dictionary field (#P1-8)."""
        if value is None:
            if required:
                raise ValidationError(f"{field_name} is required", field_name)
            return None

        if not isinstance(value, dict):
            raise ValidationError(f"{field_name} must be an object", field_name)

        return value

    @staticmethod
    def validate_list(
        value, field_name: str, required: bool = True, min_length: int = 0, max_length: int = 1000
    ) -> Optional[list]:
        """Validate list field (#P1-8)."""
        if value is None:
            if required:
                raise ValidationError(f"{field_name} is required", field_name)
            return None

        if not isinstance(value, list):
            raise ValidationError(f"{field_name} must be an array", field_name)

        if len(value) < min_length:
            raise ValidationError(f"{field_name} must have at least {min_length} items", field_name)

        if len(value) > max_length:
            raise ValidationError(f"{field_name} must have at most {max_length} items", field_name)

        return value


def validate_request(schema: dict):
    """
    Decorator to validate request JSON against schema (#P1-8).

    Args:
        schema: Dict mapping field names to validation params

    Example:
        @validate_request({
            'message': {'type': 'string', 'required': True, 'max_length': 5000},
            'session_id': {'type': 'string', 'required': False}
        })
        def my_endpoint():
            data = request.validated_json
            ...

    Returns:
        Decorator function
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get JSON data
            try:
                data = request.get_json(silent=True) or {}
            except Exception as e:
                return jsonify({"error": "Invalid JSON", "details": str(e)}), 400

            validated_data = {}
            validator = RequestValidator()

            # Validate each field
            for field_name, field_schema in schema.items():
                field_type = field_schema.get("type", "string")
                value = data.get(field_name)

                try:
                    if field_type == "string":
                        validated_data[field_name] = validator.validate_string(
                            value,
                            field_name,
                            required=field_schema.get("required", False),
                            min_length=field_schema.get("min_length", 0),
                            max_length=field_schema.get("max_length", 10000),
                            pattern=field_schema.get("pattern"),
                            sanitize=field_schema.get("sanitize", True),
                        )
                    elif field_type == "integer":
                        validated_data[field_name] = validator.validate_integer(
                            value,
                            field_name,
                            required=field_schema.get("required", False),
                            min_value=field_schema.get("min_value"),
                            max_value=field_schema.get("max_value"),
                        )
                    elif field_type == "boolean":
                        validated_data[field_name] = validator.validate_boolean(
                            value, field_name, required=field_schema.get("required", False)
                        )
                    elif field_type == "dict":
                        validated_data[field_name] = validator.validate_dict(
                            value, field_name, required=field_schema.get("required", False)
                        )
                    elif field_type == "list":
                        validated_data[field_name] = validator.validate_list(
                            value,
                            field_name,
                            required=field_schema.get("required", False),
                            min_length=field_schema.get("min_length", 0),
                            max_length=field_schema.get("max_length", 1000),
                        )

                except ValidationError as e:
                    return jsonify({"error": "Validation failed", "field": e.field, "message": e.message}), 400

            # Store validated data on request object
            request.validated_json = validated_data

            return f(*args, **kwargs)

        return decorated_function

    return decorator
