"""
User Preferences System

Manages user-specific settings for email drafting and calendar operations.
Stores preferences in JSON file for single-user deployment.

FIX-ID: FIX-20251102-user-preferences
"""

import json
from pathlib import Path
from typing import Optional, Tuple
from pydantic import BaseModel, Field, validator


class UserPreferences(BaseModel):
    """
    User preferences for email drafting and calendar operations.

    Storage: JSON file (single-user), migrates to Supabase for multi-user.
    """

    user_email: str = Field(..., description="User's email address")

    # Calendar preferences
    timezone: str = Field(
        default="America/Los_Angeles",
        description="Timezone for meeting proposals (e.g., America/New_York, Europe/London)"
    )
    working_hours: Tuple[int, int] = Field(
        default=(9, 17),
        description="Working hours for meeting proposals (start_hour, end_hour) in 24h format"
    )
    default_meeting_duration: int = Field(
        default=30,
        description="Default meeting duration in minutes"
    )
    num_proposals: int = Field(
        default=3,
        description="Number of meeting time proposals to generate"
    )

    # Email drafting preferences
    email_signature: Optional[str] = Field(
        default=None,
        description="Email signature to append to drafts (optional)"
    )
    tone: str = Field(
        default="professional",
        description="Email tone: professional, friendly, or concise"
    )
    auto_include_availability: bool = Field(
        default=True,
        description="Automatically include availability in scheduling responses"
    )

    # RSVP preferences
    default_rsvp_status: str = Field(
        default="tentative",
        description="Default RSVP status: accept, decline, or tentative"
    )
    require_approval_for_accepts: bool = Field(
        default=False,
        description="Require manual approval before accepting RSVPs"
    )

    # LLM preferences
    llm_model: str = Field(
        default="gpt-4o-mini",
        description="LLM model to use for draft generation"
    )
    max_draft_tokens: int = Field(
        default=300,
        description="Maximum tokens for LLM-generated drafts"
    )

    @validator('tone')
    def validate_tone(cls, v):
        """Validate tone is one of allowed values."""
        allowed = ['professional', 'friendly', 'concise']
        if v not in allowed:
            raise ValueError(f"Tone must be one of: {', '.join(allowed)}")
        return v

    @validator('default_rsvp_status')
    def validate_rsvp_status(cls, v):
        """Validate RSVP status is one of allowed values."""
        allowed = ['accept', 'decline', 'tentative']
        if v not in allowed:
            raise ValueError(f"RSVP status must be one of: {', '.join(allowed)}")
        return v

    @validator('working_hours')
    def validate_working_hours(cls, v):
        """Validate working hours are reasonable."""
        start, end = v
        if not (0 <= start < 24 and 0 <= end <= 24):
            raise ValueError("Working hours must be between 0 and 24")
        if start >= end:
            raise ValueError("Start hour must be before end hour")
        return v


class UserPreferencesManager:
    """
    Manages loading and saving user preferences.

    Single-user deployment uses JSON file storage.
    Multi-user deployment migrates to Supabase.
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize preferences manager.

        Args:
            config_path: Path to preferences JSON file
                        (default: config/user_preferences.json)
        """
        if config_path is None:
            # Default to config/user_preferences.json
            self.config_path = Path(__file__).parent.parent.parent / 'config' / 'user_preferences.json'
        else:
            self.config_path = Path(config_path)

    def load(self) -> UserPreferences:
        """
        Load user preferences from JSON file.

        Returns:
            UserPreferences instance

        Raises:
            FileNotFoundError: If preferences file doesn't exist
            ValueError: If preferences are invalid
        """
        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Preferences file not found: {self.config_path}\n"
                f"Create one using save() or copy from config/user_preferences.example.json"
            )

        with open(self.config_path, 'r') as f:
            data = json.load(f)

        return UserPreferences(**data)

    def save(self, preferences: UserPreferences):
        """
        Save user preferences to JSON file.

        Args:
            preferences: UserPreferences instance to save
        """
        # Ensure config directory exists
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # Write to JSON with nice formatting
        with open(self.config_path, 'w') as f:
            json.dump(
                preferences.dict(),
                f,
                indent=2,
                default=str  # Handle tuples
            )

    def load_or_create_default(self, user_email: str) -> UserPreferences:
        """
        Load preferences or create default if file doesn't exist.

        Args:
            user_email: User's email address

        Returns:
            UserPreferences instance
        """
        try:
            return self.load()
        except FileNotFoundError:
            # Create default preferences
            default_prefs = UserPreferences(user_email=user_email)
            self.save(default_prefs)
            print(f"Created default preferences at: {self.config_path}")
            return default_prefs


# Helper function for quick loading
def load_user_preferences(config_path: Optional[Path] = None) -> UserPreferences:
    """
    Quick helper to load user preferences.

    Args:
        config_path: Optional path to preferences file

    Returns:
        UserPreferences instance
    """
    manager = UserPreferencesManager(config_path)
    return manager.load_or_create_default(user_email="user@executive-ai.com")
