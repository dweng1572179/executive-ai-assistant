"""
Rules Engine - Categorizes and prioritizes emails/notifications

Implements the business logic for determining what's urgent, what to notify,
and how to categorize incoming items.
"""

from typing import Dict, List
from datetime import datetime, timedelta


class RulesEngine:
    """Rules engine for email triage and categorization."""

    CATEGORIES = {
        "urgent": "Urgent",
        "time_sensitive": "Time-Sensitive",
        "approval": "Approval Needed",
        "fyi": "FYI",
        "later": "Later",
        "spam": "Spam/Trash"
    }

    def __init__(self, config: Dict):
        """Initialize the rules engine with user preferences."""
        self.config = config
        self.urgent_threshold = config.get("urgent_deadline_threshold", 60)  # minutes
        self.high_priority_domains = config.get("high_priority_domains", [])
        self.trusted_contacts = config.get("trusted_contacts", [])

    def categorize_email(self, email: Dict) -> str:
        """
        Categorize an email based on rules.

        Returns: category key from CATEGORIES
        """
        # Check for spam indicators
        if self._is_spam(email):
            return "spam"

        # Check for time-sensitivity (higher priority than general urgency)
        if self._is_time_sensitive(email):
            return "time_sensitive"

        # Check for approval requests
        if self._needs_approval(email):
            return "approval"

        # Check if it's just FYI
        if self._is_fyi(email):
            return "fyi"

        # Check for urgency (keywords-based or high-priority sender)
        if self._is_urgent(email):
            return "urgent"

        # Default to "later"
        return "later"

    def _is_urgent(self, email: Dict) -> bool:
        """Determine if email is urgent."""
        subject = email.get("subject", "").lower()

        # Urgent keywords in subject (highest priority)
        urgent_keywords = ["urgent", "asap", "emergency", "critical", "immediately"]
        if any(keyword in subject for keyword in urgent_keywords):
            return True

        # High priority sender only if no other specific category matched
        # This is now last in priority chain
        sender = email.get("from", "")
        sender_domain = sender.split("@")[-1] if "@" in sender else ""

        # Only mark as urgent from high-priority domain if subject suggests importance
        if any(domain in sender for domain in self.high_priority_domains):
            # Check if subject has priority indicators
            priority_indicators = ["important", "action required", "response needed"]
            if any(indicator in subject for indicator in priority_indicators):
                return True

        return False

    def _is_time_sensitive(self, email: Dict) -> bool:
        """Determine if email is time-sensitive."""
        body = email.get("body", "").lower()
        subject = email.get("subject", "").lower()

        # Meeting reschedule requests
        if "reschedule" in body or "move" in body or "change" in subject:
            return True

        # Deadlines mentioned
        deadline_keywords = ["deadline", "due", "by end of", "today", "tomorrow"]
        if any(keyword in body for keyword in deadline_keywords):
            return True

        return False

    def _needs_approval(self, email: Dict) -> bool:
        """Determine if email needs approval."""
        body = email.get("body", "").lower()
        subject = email.get("subject", "").lower()

        approval_keywords = ["approval", "approve", "review", "sign off", "confirm"]
        return any(keyword in subject or keyword in body for keyword in approval_keywords)

    def _is_fyi(self, email: Dict) -> bool:
        """Determine if email is FYI only."""
        subject = email.get("subject", "").lower()

        fyi_indicators = ["fyi", "for your information", "update:", "digest"]
        return any(indicator in subject for indicator in fyi_indicators)

    def _is_spam(self, email: Dict) -> bool:
        """Determine if email is spam."""
        subject = email.get("subject", "").lower()
        sender = email.get("from", "").lower()

        # Check for common spam indicators
        spam_keywords = ["unsubscribe", "buy now", "limited offer", "click here"]
        if any(keyword in subject for keyword in spam_keywords):
            return True

        # Newsletter pattern (if not from trusted source)
        if "newsletter" in sender or "marketing" in sender:
            if not any(domain in sender for domain in self.high_priority_domains):
                return True

        return False

    def should_notify(self, email: Dict, category: str) -> bool:
        """Determine if user should be notified about this email."""
        notify_for = self.config.get("notify_for", ["urgent", "time_sensitive", "approval"])

        # Always notify for urgent or blocking items
        if category in ["urgent", "time_sensitive", "approval"]:
            return True

        # Otherwise, follow user preferences
        return category in notify_for


# Example usage and testing
if __name__ == "__main__":
    config = {
        "urgent_deadline_threshold": 60,
        "high_priority_domains": ["company.com"],
        "trusted_contacts": ["ceo@company.com"],
        "notify_for": ["urgent", "time_sensitive", "approval"]
    }

    engine = RulesEngine(config)

    # Test with mock email
    test_email = {
        "from": "ceo@company.com",
        "subject": "Urgent: Board meeting moved",
        "body": "Can we reschedule our 4:00 PM meeting to 4:30 PM today?"
    }

    category = engine.categorize_email(test_email)
    should_notify = engine.should_notify(test_email, category)

    print(f"Category: {RulesEngine.CATEGORIES[category]}")
    print(f"Should notify: {should_notify}")
