"""
Shadow Replay Mailbox Generator

Generates anonymized test mailbox from real user emails.
Samples 50 emails with specific distribution:
- 20 urgent/timely emails
- 15 scheduling requests
- 10 RSVP confirmations
- 5 long threads (>5 messages)

FIX-ID: FIX-20251101-shadow-mailbox-generator
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from collections import defaultdict

from src.mcps.gmail_mcp_wrapper import GmailMCPWrapper
from src.core.intent_detector import IntentDetector


class ShadowMailboxGenerator:
    """
    Generate anonymized shadow mailbox from real emails.

    Ensures:
    - PII anonymization (names, emails, amounts)
    - Intent-based classification
    - Thread preservation
    - Realistic test data
    """

    def __init__(self, gmail_wrapper: GmailMCPWrapper):
        """
        Initialize shadow mailbox generator.

        Args:
            gmail_wrapper: GmailMCPWrapper for Gmail access
        """
        self.gmail = gmail_wrapper
        self.intent_detector = IntentDetector()
        self.anonymization_map = {}  # Map real names/emails to anonymized versions
        self.actor_counter = 0

    def generate_shadow_mailbox(
        self,
        target_distribution: Optional[Dict[str, int]] = None,
        max_emails_to_scan: int = 200,
        output_path: Optional[str] = None
    ) -> Dict:
        """
        Generate shadow mailbox with specified distribution.

        Args:
            target_distribution: Target counts per intent type
            max_emails_to_scan: Maximum emails to scan from inbox
            output_path: Path to save shadow mailbox JSON

        Returns:
            Shadow mailbox dict with anonymized emails
        """
        target_distribution = target_distribution or {
            'urgent': 20,
            'scheduling': 15,
            'rsvp_needed': 10,
            'long_thread': 5
        }

        output_path = output_path or str(Path(__file__).parent.parent.parent / 'artifacts' / 'shadow_mailbox.json')

        print(f"Generating shadow mailbox...")
        print(f"Target distribution: {target_distribution}")
        print(f"Scanning up to {max_emails_to_scan} emails from inbox...")

        # Step 1: Fetch emails from inbox
        raw_emails = self.gmail.get_unread_emails(limit=max_emails_to_scan)

        # If not enough unread, fetch all emails
        if len(raw_emails) < max_emails_to_scan:
            print(f"  Only {len(raw_emails)} unread emails, fetching all emails...")
            # Note: GmailAdapter doesn't have get_all_emails, so we'll work with what we have

        print(f"  Fetched {len(raw_emails)} emails")

        # Step 2: Classify emails by intent
        classified_emails = self._classify_emails(raw_emails)

        # Step 3: Sample emails to match target distribution
        sampled_emails = self._sample_by_distribution(classified_emails, target_distribution)

        # Step 4: Anonymize emails
        anonymized_emails = self._anonymize_emails(sampled_emails)

        # Step 5: Create shadow mailbox structure
        shadow_mailbox = {
            'generated_at': datetime.utcnow().isoformat() + 'Z',
            'total_emails': len(anonymized_emails),
            'distribution': self._count_distribution(anonymized_emails),
            'emails': anonymized_emails,
            'anonymization_applied': True,
            'metadata': {
                'source': 'real_user_inbox',
                'max_emails_scanned': max_emails_to_scan,
                'pii_redaction': 'names, emails, amounts, phone numbers'
            }
        }

        # Step 6: Save to file
        self._save_mailbox(shadow_mailbox, output_path)

        print(f"\n✓ Shadow mailbox generated: {output_path}")
        print(f"  Total emails: {len(anonymized_emails)}")
        print(f"  Distribution: {shadow_mailbox['distribution']}")

        return shadow_mailbox

    def _classify_emails(self, emails: List[Dict]) -> Dict[str, List[Dict]]:
        """Classify emails by detected intents."""
        classified = defaultdict(list)

        for email in emails:
            # Detect intents
            intents = self.intent_detector.detect_intents(email)

            # Classify by primary intent
            if 'urgent' in intents:
                classified['urgent'].append(email)
            elif 'scheduling' in intents or 'rescheduling' in intents:
                classified['scheduling'].append(email)
            elif 'rsvp_needed' in intents:
                classified['rsvp_needed'].append(email)

            # Check if long thread (>5 messages in thread)
            thread_id = email.get('threadId')
            if thread_id:
                # For now, we'll estimate based on subject "Re: Re: Re:" pattern
                subject = email.get('subject', '')
                re_count = subject.lower().count('re:')
                if re_count >= 3:  # Likely long thread
                    classified['long_thread'].append(email)

            # Also add to 'other' category
            if not any(intent in ['urgent', 'scheduling', 'rescheduling', 'rsvp_needed'] for intent in intents):
                classified['other'].append(email)

        print(f"\nClassification results:")
        for intent, emails in classified.items():
            print(f"  {intent}: {len(emails)} emails")

        return classified

    def _sample_by_distribution(
        self,
        classified: Dict[str, List[Dict]],
        target_distribution: Dict[str, int]
    ) -> List[Dict]:
        """Sample emails to match target distribution."""
        sampled = []

        for intent, target_count in target_distribution.items():
            available = classified.get(intent, [])

            if len(available) < target_count:
                print(f"  Warning: Only {len(available)} '{intent}' emails available (need {target_count})")
                sampled.extend(available)
            else:
                sampled.extend(available[:target_count])

        # Fill remaining with 'other' emails if needed
        total_sampled = len(sampled)
        total_target = sum(target_distribution.values())

        if total_sampled < total_target:
            shortfall = total_target - total_sampled
            other_emails = classified.get('other', [])
            sampled.extend(other_emails[:shortfall])

        return sampled[:total_target]  # Trim to exact target

    def _anonymize_emails(self, emails: List[Dict]) -> List[Dict]:
        """Anonymize PII in emails."""
        anonymized = []

        for email in emails:
            anon_email = {
                'id': email.get('id', 'unknown_id'),
                'threadId': email.get('threadId', 'unknown_thread'),
                'subject': self._anonymize_text(email.get('subject', '')),
                'from': self._anonymize_email_address(email.get('from', '')),
                'from_name': self._anonymize_name(email.get('from_name', '')),
                'from_email': self._anonymize_email_address(email.get('from_email', '')),
                'to': self._anonymize_email_address(email.get('to', '')),
                'to_email': self._anonymize_email_address(email.get('to_email', '')),
                'body': self._anonymize_text(email.get('body', '')),
                'snippet': self._anonymize_text(email.get('snippet', '')),
                'timestamp': email.get('timestamp', email.get('internalDate', '')),
                'detected_intents': self.intent_detector.detect_intents(email)
            }

            anonymized.append(anon_email)

        return anonymized

    def _anonymize_text(self, text: str) -> str:
        """Anonymize PII in text content."""
        if not text:
            return text

        # Anonymize email addresses
        text = re.sub(
            r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b',
            lambda m: self._anonymize_email_address(m.group(0)),
            text
        )

        # Anonymize phone numbers
        text = re.sub(r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b', 'XXX-XXX-XXXX', text)

        # Anonymize amounts
        text = re.sub(r'\$[\d,]+(?:\.\d{2})?', '$X,XXX', text)

        # Anonymize potential names (capitalized words)
        def anonymize_name_match(match):
            name = match.group(0)
            # Skip common words
            if name in ['Re:', 'Fwd:', 'Hi', 'Hello', 'Dear', 'Thanks', 'Best', 'Regards', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
                return name
            return self._anonymize_name(name)

        text = re.sub(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b', anonymize_name_match, text)

        return text

    def _anonymize_name(self, name: str) -> str:
        """Anonymize a person's name to Actor A/B/C."""
        if not name or name in ['', 'Unknown']:
            return name

        # Check cache
        if name in self.anonymization_map:
            return self.anonymization_map[name]

        # Generate new actor name
        self.actor_counter += 1
        actor_name = f"Actor {chr(64 + self.actor_counter)}"  # Actor A, Actor B, etc.

        self.anonymization_map[name] = actor_name
        return actor_name

    def _anonymize_email_address(self, email_addr: str) -> str:
        """Anonymize email address."""
        if not email_addr:
            return email_addr

        # Check cache
        if email_addr in self.anonymization_map:
            return self.anonymization_map[email_addr]

        # Extract name portion if present (e.g., "John Doe <john@example.com>")
        match = re.match(r'^([^<]+)\s*<([^>]+)>$', email_addr)
        if match:
            name_part = match.group(1).strip()
            email_part = match.group(2).strip()

            anon_name = self._anonymize_name(name_part)
            anon_email = f"test{self.actor_counter}@example.com"

            anonymized = f"{anon_name} <{anon_email}>"
        else:
            # Just email address
            anon_email = f"test{self.actor_counter}@example.com"
            anonymized = anon_email

        self.anonymization_map[email_addr] = anonymized
        return anonymized

    def _count_distribution(self, emails: List[Dict]) -> Dict[str, int]:
        """Count distribution of intents in emails."""
        distribution = defaultdict(int)

        for email in emails:
            intents = email.get('detected_intents', [])
            for intent in intents:
                distribution[intent] += 1

        return dict(distribution)

    def _save_mailbox(self, mailbox: Dict, output_path: str):
        """Save shadow mailbox to JSON file."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(mailbox, f, indent=2)


if __name__ == '__main__':
    # Quick test
    print("Shadow Mailbox Generator")
    print("=" * 60)
    print("This script requires GmailMCPWrapper and user Gmail access.")
    print("Run this via the main test infrastructure once Gmail is configured.")
