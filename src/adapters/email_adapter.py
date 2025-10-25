"""
Email Adapter - Abstract interface for email providers

Supports Gmail/Google Workspace and Office 365.
Implements: read, send, delete, archive, label, categorize
"""

from typing import List, Dict, Optional
from abc import ABC, abstractmethod


class EmailAdapter(ABC):
    """Abstract base class for email adapters."""

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the email service."""
        pass

    @abstractmethod
    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Fetch unread emails."""
        pass

    @abstractmethod
    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None) -> bool:
        """Send an email."""
        pass

    @abstractmethod
    def delete_email(self, email_id: str) -> bool:
        """Delete an email."""
        pass

    @abstractmethod
    def archive_email(self, email_id: str) -> bool:
        """Archive an email."""
        pass

    @abstractmethod
    def label_email(self, email_id: str, label: str) -> bool:
        """Apply a label to an email."""
        pass


class MockEmailAdapter(EmailAdapter):
    """Mock email adapter for testing."""

    def __init__(self):
        self.connected = False
        self.emails = []

    def connect(self) -> bool:
        """Mock connection."""
        print("📧 MockEmailAdapter: Connected")
        self.connected = True
        return True

    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Return mock emails."""
        return [
            {
                "id": "mock-1",
                "from": "ceo@company.com",
                "subject": "Urgent: Board meeting moved to 4:30 PM",
                "body": "Can we reschedule our 4:00 PM meeting to 4:30 PM today?",
                "timestamp": "2025-10-25T15:35:00Z",
                "priority": "high"
            },
            {
                "id": "mock-2",
                "from": "newsletter@marketing.com",
                "subject": "Weekly digest",
                "body": "Here's what happened this week...",
                "timestamp": "2025-10-25T09:00:00Z",
                "priority": "low"
            }
        ]

    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None) -> bool:
        """Mock send email."""
        print(f"📤 MockEmailAdapter: Sent email to {to}")
        return True

    def delete_email(self, email_id: str) -> bool:
        """Mock delete email."""
        print(f"🗑️  MockEmailAdapter: Deleted email {email_id}")
        return True

    def archive_email(self, email_id: str) -> bool:
        """Mock archive email."""
        print(f"📁 MockEmailAdapter: Archived email {email_id}")
        return True

    def label_email(self, email_id: str, label: str) -> bool:
        """Mock label email."""
        print(f"🏷️  MockEmailAdapter: Labeled email {email_id} as '{label}'")
        return True


# TODO: Implement GmailAdapter and Office365Adapter
