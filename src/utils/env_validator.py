"""
Environment Variable Validator (#32)

Validates all required environment variables on application startup.
Prevents runtime failures by catching missing configuration early.
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class EnvVar:
    """Environment variable configuration"""

    name: str
    required: bool = True
    description: str = ""
    default: Optional[str] = None
    sensitive: bool = False  # Don't log actual value


class EnvValidationError(Exception):
    """Raised when required environment variables are missing"""



class EnvValidator:
    """Validates environment variables on startup"""

    # Required environment variables for the application
    REQUIRED_VARS = [
        EnvVar(name="GMAIL_CLIENT_ID", description="Google OAuth 2.0 Client ID for Gmail API", sensitive=True),
        EnvVar(name="GMAIL_CLIENT_SECRET", description="Google OAuth 2.0 Client Secret for Gmail API", sensitive=True),
        EnvVar(name="GMAIL_REFRESH_TOKEN", description="Google OAuth 2.0 Refresh Token for Gmail API", sensitive=True),
        EnvVar(
            name="GOOGLE_CALENDAR_CLIENT_ID", description="Google OAuth 2.0 Client ID for Calendar API", sensitive=True
        ),
        EnvVar(
            name="GOOGLE_CALENDAR_CLIENT_SECRET",
            description="Google OAuth 2.0 Client Secret for Calendar API",
            sensitive=True,
        ),
        EnvVar(
            name="GOOGLE_CALENDAR_REFRESH_TOKEN",
            description="Google OAuth 2.0 Refresh Token for Calendar API",
            sensitive=True,
        ),
        EnvVar(name="OPENAI_API_KEY", description="OpenAI API key for AI features", sensitive=True),
    ]

    # Optional environment variables with defaults
    OPTIONAL_VARS = [
        EnvVar(
            name="FLASK_SECRET_KEY",
            required=False,
            description="Flask session secret key (auto-generated if missing)",
            default=None,
            sensitive=True,
        ),
        EnvVar(name="FLASK_PORT", required=False, description="Flask server port", default="5001"),
        EnvVar(name="FLASK_HOST", required=False, description="Flask server host", default="0.0.0.0"),
        EnvVar(
            name="CORS_ORIGINS",
            required=False,
            description="Allowed CORS origins (comma-separated)",
            default="http://localhost:5173",
        ),
        EnvVar(
            name="ANTHROPIC_API_KEY",
            required=False,
            description="Anthropic API key (optional, for Claude features)",
            sensitive=True,
        ),
    ]

    @classmethod
    def validate(cls, strict: bool = True) -> Dict[str, str]:
        """
        Validate all environment variables.

        Args:
            strict: If True, raise exception on missing required vars.
                   If False, only log warnings.

        Returns:
            Dictionary of validated environment variables

        Raises:
            EnvValidationError: If required variables are missing (when strict=True)
        """
        missing_vars: List[EnvVar] = []
        warnings: List[str] = []
        env_values: Dict[str, str] = {}

        # Check required variables
        for var in cls.REQUIRED_VARS:
            value = os.getenv(var.name)
            if not value:
                missing_vars.append(var)
            else:
                env_values[var.name] = value

        # Check optional variables (set defaults)
        for var in cls.OPTIONAL_VARS:
            value = os.getenv(var.name)
            if not value and var.default:
                warnings.append(f"⚠️  {var.name} not set, using default: {var.default}")
                env_values[var.name] = var.default
            elif value:
                env_values[var.name] = value

        # Report results
        if missing_vars:
            error_msg = cls._format_missing_vars_error(missing_vars)
            if strict:
                raise EnvValidationError(error_msg)
            else:
                print(f"\n⚠️  WARNING: Missing environment variables:\n{error_msg}")

        # Log warnings
        for warning in warnings:
            print(warning)

        # Log success
        if not missing_vars:
            print(f"✅ Environment validation passed ({len(env_values)} variables configured)")

        return env_values

    @classmethod
    def _format_missing_vars_error(cls, missing_vars: List[EnvVar]) -> str:
        """Format error message for missing variables"""
        lines = ["Missing required environment variables:\n"]

        for var in missing_vars:
            lines.append(f"  • {var.name}")
            if var.description:
                lines.append(f"    Description: {var.description}")

        lines.append("\nPlease set these in your config/.env file or environment.")
        return "\n".join(lines)

    @classmethod
    def get_masked_value(cls, var_name: str) -> str:
        """
        Get environment variable value, masked if sensitive.

        Args:
            var_name: Name of the environment variable

        Returns:
            Masked value for sensitive vars, actual value otherwise
        """
        value = os.getenv(var_name, "")

        # Check if variable is sensitive
        all_vars = cls.REQUIRED_VARS + cls.OPTIONAL_VARS
        for var in all_vars:
            if var.name == var_name:
                if var.sensitive and value:
                    # Show first 4 chars + asterisks
                    return f"{value[:4]}{'*' * (len(value) - 4)}"
                break

        return value

    @classmethod
    def print_config_summary(cls) -> None:
        """Print summary of all configuration (with sensitive values masked)"""
        print("\n" + "=" * 80)
        print("📋 Configuration Summary")
        print("=" * 80)

        all_vars = cls.REQUIRED_VARS + cls.OPTIONAL_VARS

        # Group by category
        print("\n🔐 Authentication:")
        for var in all_vars:
            if any(keyword in var.name.lower() for keyword in ["client_id", "secret", "token", "key"]):
                value = cls.get_masked_value(var.name)
                if value:
                    print(f"  ✓ {var.name}: {value}")
                else:
                    print(f"  ✗ {var.name}: NOT SET")

        print("\n🌐 Server:")
        for var in all_vars:
            if any(keyword in var.name.lower() for keyword in ["flask", "cors", "port", "host"]):
                value = os.getenv(var.name, var.default if hasattr(var, "default") else "")
                if value:
                    print(f"  ✓ {var.name}: {value}")

        print("=" * 80 + "\n")


# Convenience function
def validate_environment(strict: bool = True) -> Dict[str, str]:
    """
    Validate environment variables on startup.

    Usage:
        from src.utils.env_validator import validate_environment

        # At application startup:
        env_values = validate_environment(strict=True)

    Args:
        strict: Raise exception if required vars are missing

    Returns:
        Dictionary of validated environment variables

    Raises:
        EnvValidationError: If required variables are missing
    """
    return EnvValidator.validate(strict=strict)
