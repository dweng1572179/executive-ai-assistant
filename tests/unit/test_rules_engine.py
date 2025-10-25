"""
Unit tests for Rules Engine
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.rules_engine import RulesEngine


class TestRulesEngine:
    """Test suite for RulesEngine."""

    def setup_method(self):
        """Setup test fixtures."""
        self.config = {
            "urgent_deadline_threshold": 60,
            "high_priority_domains": ["company.com", "vip.com"],
            "trusted_contacts": ["ceo@company.com"],
            "notify_for": ["urgent", "time_sensitive", "approval"]
        }
        self.engine = RulesEngine(self.config)

    def test_categorize_urgent_email_high_priority_sender(self):
        """Test urgent categorization for high-priority sender with urgent subject."""
        email = {
            "from": "ceo@company.com",
            "subject": "Important: Action required",
            "body": "Need your input on this decision."
        }
        category = self.engine.categorize_email(email)
        assert category == "urgent"

    def test_categorize_urgent_email_urgent_keyword(self):
        """Test urgent categorization based on keywords."""
        email = {
            "from": "someone@external.com",
            "subject": "URGENT: Need immediate response",
            "body": "This is critical."
        }
        category = self.engine.categorize_email(email)
        assert category == "urgent"

    def test_categorize_time_sensitive_reschedule(self):
        """Test time-sensitive categorization for meeting reschedule."""
        email = {
            "from": "colleague@company.com",
            "subject": "Can we reschedule?",
            "body": "Can we move our 3pm meeting to 4pm today?"
        }
        category = self.engine.categorize_email(email)
        assert category == "time_sensitive"

    def test_categorize_approval_needed(self):
        """Test approval categorization."""
        email = {
            "from": "manager@company.com",
            "subject": "Need your approval",
            "body": "Please approve the budget for Q4."
        }
        category = self.engine.categorize_email(email)
        assert category == "approval"

    def test_categorize_fyi(self):
        """Test FYI categorization."""
        email = {
            "from": "newsletter@company.com",
            "subject": "FYI: Weekly update",
            "body": "Here's what happened this week..."
        }
        category = self.engine.categorize_email(email)
        assert category == "fyi"

    def test_categorize_spam(self):
        """Test spam categorization."""
        email = {
            "from": "marketing@spam.com",
            "subject": "Buy now! Limited offer!",
            "body": "Click here to unsubscribe and buy our product!"
        }
        category = self.engine.categorize_email(email)
        assert category == "spam"

    def test_categorize_later_default(self):
        """Test default 'later' categorization."""
        email = {
            "from": "someone@external.com",
            "subject": "Regular email",
            "body": "Just wanted to share some thoughts."
        }
        category = self.engine.categorize_email(email)
        assert category == "later"

    def test_should_notify_urgent(self):
        """Test notification for urgent emails."""
        email = {
            "from": "ceo@company.com",
            "subject": "Urgent",
            "body": "Need this ASAP"
        }
        category = self.engine.categorize_email(email)
        should_notify = self.engine.should_notify(email, category)
        assert should_notify is True

    def test_should_not_notify_later(self):
        """Test no notification for 'later' emails."""
        email = {
            "from": "someone@external.com",
            "subject": "Regular email",
            "body": "No rush"
        }
        category = self.engine.categorize_email(email)
        should_notify = self.engine.should_notify(email, category)
        assert should_notify is False

    def test_should_not_notify_spam(self):
        """Test no notification for spam."""
        email = {
            "from": "spam@marketing.com",
            "subject": "Buy now!",
            "body": "Unsubscribe here"
        }
        category = self.engine.categorize_email(email)
        should_notify = self.engine.should_notify(email, category)
        assert should_notify is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
