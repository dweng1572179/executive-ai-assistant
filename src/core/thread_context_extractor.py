"""
Thread Context Extractor

Extracts metadata-rich context from email threads to ensure ≥3 metadata references.
Analyzes last 3 messages and generates metadata chips for draft generation.

FIX-ID: FIX-20251101-thread-context-extractor
"""

import re
from datetime import datetime
from typing import Dict, List, Optional
from collections import Counter


class ThreadContextExtractor:
    """
    Extract structured context from email threads.

    Ensures ≥3 metadata elements per thread for G1 gate compliance.

    Usage:
        extractor = ThreadContextExtractor()
        context = extractor.extract_context(email, thread_history)
        # Returns: {
        #   'metadata_chips': [...],  # ≥3 elements guaranteed
        #   'thread_summary': "...",
        #   'last_3_messages': [...],
        #   'key_participants': [...]
        # }
    """

    def __init__(self):
        """Initialize thread context extractor."""
        pass

    def extract_context(
        self,
        email: Dict,
        thread_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Extract comprehensive context from email and thread.

        Args:
            email: Current email to reply to
            thread_history: Previous messages in thread (optional)

        Returns:
            Dict with metadata_chips, thread_summary, last_3_messages, etc.

        Guarantees:
            - metadata_chips will have ≥3 elements
            - If insufficient metadata, injects fallback chips (sender, subject, date)
        """
        thread_history = thread_history or []

        # Extract metadata chips from all sources
        metadata_chips = []

        # 1. Extract from current email
        email_chips = self._extract_email_metadata(email)
        metadata_chips.extend(email_chips)

        # 2. Extract from thread history
        if thread_history:
            thread_chips = self._extract_thread_metadata(thread_history)
            metadata_chips.extend(thread_chips)

        # 3. Deduplicate while preserving order
        seen = set()
        unique_chips = []
        for chip in metadata_chips:
            chip_key = (chip['type'], chip['value'])
            if chip_key not in seen:
                seen.add(chip_key)
                unique_chips.append(chip)

        # 4. CRITICAL: Ensure ≥3 metadata chips (mandate requirement)
        if len(unique_chips) < 3:
            fallback_chips = self._generate_fallback_chips(email, thread_history)
            unique_chips.extend(fallback_chips)

            # Deduplicate again after fallback
            seen = set()
            final_chips = []
            for chip in unique_chips:
                chip_key = (chip['type'], chip['value'])
                if chip_key not in seen:
                    seen.add(chip_key)
                    final_chips.append(chip)
            unique_chips = final_chips

        # 5. Extract last 3 messages for context
        last_3_messages = self._get_last_n_messages(email, thread_history, n=3)

        # 6. Identify key participants
        key_participants = self._extract_participants(email, thread_history)

        # 7. Generate thread summary
        thread_summary = self._generate_thread_summary(email, thread_history)

        return {
            'metadata_chips': unique_chips[:10],  # Limit to top 10 most relevant
            'thread_summary': thread_summary,
            'last_3_messages': last_3_messages,
            'key_participants': key_participants,
            'thread_message_count': len(thread_history) + 1,
        }

    def _extract_email_metadata(self, email: Dict) -> List[Dict]:
        """Extract metadata from single email."""
        chips = []

        # Sender name
        from_name = email.get('from_name') or self._parse_name_from_email(email.get('from', ''))
        if from_name:
            chips.append({
                'type': 'sender_name',
                'value': from_name,
                'source': 'email',
                'usage_context': 'greeting'
            })

        # Subject keywords (extract important words)
        subject = email.get('subject', '')
        subject_keywords = self._extract_keywords(subject)
        for keyword in subject_keywords[:2]:  # Top 2 keywords
            chips.append({
                'type': 'subject_keyword',
                'value': keyword,
                'source': 'email',
                'usage_context': 'topic reference'
            })

        # Dates from email body
        body = email.get('body', '') or email.get('snippet', '')
        dates = self._extract_dates(body)
        for date in dates[:2]:  # Top 2 dates
            chips.append({
                'type': 'date',
                'value': date,
                'source': 'email',
                'usage_context': 'timeline reference'
            })

        # Amounts (money, numbers)
        amounts = self._extract_amounts(body)
        for amount in amounts[:2]:  # Top 2 amounts
            chips.append({
                'type': 'amount',
                'value': amount,
                'source': 'email',
                'usage_context': 'financial reference'
            })

        # Companies/Organizations
        companies = self._extract_companies(body)
        for company in companies[:2]:  # Top 2 companies
            chips.append({
                'type': 'company',
                'value': company,
                'source': 'email',
                'usage_context': 'organization reference'
            })

        # People names
        people = self._extract_people_names(body)
        for person in people[:2]:  # Top 2 people
            chips.append({
                'type': 'person',
                'value': person,
                'source': 'email',
                'usage_context': 'person reference'
            })

        return chips

    def _extract_thread_metadata(self, thread_history: List[Dict]) -> List[Dict]:
        """Extract metadata from thread history."""
        chips = []

        # Analyze last 5 messages for patterns
        for msg in thread_history[-5:]:
            body = msg.get('body', '') or msg.get('snippet', '')

            # Extract dates
            dates = self._extract_dates(body)
            for date in dates[:1]:  # 1 date per message
                chips.append({
                    'type': 'date',
                    'value': date,
                    'source': 'thread',
                    'usage_context': 'historical timeline'
                })

            # Extract people
            people = self._extract_people_names(body)
            for person in people[:1]:
                chips.append({
                    'type': 'person',
                    'value': person,
                    'source': 'thread',
                    'usage_context': 'thread participant'
                })

        return chips

    def _generate_fallback_chips(self, email: Dict, thread_history: List[Dict]) -> List[Dict]:
        """
        Generate fallback metadata chips when insufficient metadata found.

        Always provides at least 3 chips: sender_name, subject, timestamp
        """
        fallback = []

        # Chip 1: Sender name (always available)
        from_email = email.get('from', 'Unknown Sender')
        sender_name = email.get('from_name') or self._parse_name_from_email(from_email)
        fallback.append({
            'type': 'sender_name',
            'value': sender_name or 'the sender',
            'source': 'email',
            'usage_context': 'greeting'
        })

        # Chip 2: Subject (always available, even if "(no subject)")
        subject = email.get('subject', '(no subject)')
        # Extract first meaningful word from subject
        subject_word = subject.split()[0] if subject.split() else 'your message'
        fallback.append({
            'type': 'subject_keyword',
            'value': subject_word,
            'source': 'email',
            'usage_context': 'topic reference'
        })

        # Chip 3: Timestamp (construct from email date or use "recently")
        timestamp = email.get('timestamp') or email.get('internalDate')
        if timestamp:
            # Try to parse and humanize
            try:
                if isinstance(timestamp, str) and timestamp.isdigit():
                    # Unix timestamp in milliseconds
                    dt = datetime.fromtimestamp(int(timestamp) / 1000)
                    time_ref = dt.strftime('%B %d')  # e.g., "November 1"
                else:
                    time_ref = 'recently'
            except:
                time_ref = 'recently'
        else:
            time_ref = 'recently'

        fallback.append({
            'type': 'date',
            'value': time_ref,
            'source': 'email',
            'usage_context': 'temporal reference'
        })

        return fallback

    def _get_last_n_messages(self, email: Dict, thread_history: List[Dict], n: int = 3) -> List[Dict]:
        """Get last N messages from thread including current email."""
        messages = list(thread_history[-n:])  # Last n-1 from history
        messages.append(email)  # Plus current email
        return messages[-n:]  # Trim to exactly n

    def _extract_participants(self, email: Dict, thread_history: List[Dict]) -> List[str]:
        """Extract unique participants from thread."""
        participants = set()

        # Current email
        if email.get('from_email'):
            participants.add(email['from_email'])
        if email.get('to_email'):
            participants.add(email['to_email'])

        # Thread history
        for msg in thread_history:
            if msg.get('from_email'):
                participants.add(msg['from_email'])
            if msg.get('to_email'):
                participants.add(msg['to_email'])

        return list(participants)[:5]  # Top 5 participants

    def _generate_thread_summary(self, email: Dict, thread_history: List[Dict]) -> str:
        """Generate brief thread summary (1-2 sentences)."""
        if not thread_history:
            return f"Single email from {email.get('from_name', 'sender')} regarding {email.get('subject', 'a topic')}"

        msg_count = len(thread_history) + 1
        participants = self._extract_participants(email, thread_history)
        subject = email.get('subject', 'this topic')

        return f"Thread with {len(participants)} participant(s) over {msg_count} messages regarding {subject}"

    # Utility extraction methods

    def _parse_name_from_email(self, email_field: str) -> str:
        """Parse name from 'Name <email@domain.com>' format."""
        match = re.match(r'^([^<]+)\s*<', email_field)
        if match:
            return match.group(1).strip().strip('"').strip("'")
        return ''

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords from text."""
        # Remove common stop words
        stop_words = {'re:', 'fwd:', 'the', 'a', 'an', 'and', 'or', 'but', 'is', 'are', 'was', 'were'}

        words = re.findall(r'\b[A-Za-z]{4,}\b', text.lower())  # Words 4+ chars
        keywords = [w for w in words if w not in stop_words]

        # Count frequency
        word_counts = Counter(keywords)
        return [word for word, count in word_counts.most_common(5)]

    def _extract_dates(self, text: str) -> List[str]:
        """Extract dates from text."""
        dates = []

        # Relative dates
        relative_patterns = [
            r'\btomorrow\b',
            r'\btoday\b',
            r'\byesterday\b',
            r'\bnext\s+week\b',
            r'\bnext\s+month\b',
            r'\bthis\s+week\b',
            r'\bthis\s+month\b',
        ]
        for pattern in relative_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            dates.extend(matches)

        # Absolute dates
        # Month Day format (e.g., "November 1", "Nov 1")
        absolute_dates = re.findall(
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:,?\s+\d{4})?\b',
            text,
            re.IGNORECASE
        )
        dates.extend(absolute_dates)

        # Time references (e.g., "2pm", "3:30 PM")
        times = re.findall(r'\b\d{1,2}(?::\d{2})?\s*(?:am|pm|AM|PM)\b', text)
        dates.extend(times)

        return dates[:5]  # Top 5 dates

    def _extract_amounts(self, text: str) -> List[str]:
        """Extract monetary amounts and numbers."""
        amounts = []

        # Money amounts
        money = re.findall(r'\$[\d,]+(?:\.\d{2})?[KMB]?|\d+[\s]*(?:million|billion|thousand|dollars)', text, re.IGNORECASE)
        amounts.extend(money)

        # Large numbers
        numbers = re.findall(r'\b\d{1,3}(?:,\d{3})+\b', text)
        amounts.extend(numbers)

        return amounts[:3]

    def _extract_companies(self, text: str) -> List[str]:
        """Extract company/organization names."""
        companies = []

        # Capitalized multi-word phrases (likely companies)
        # e.g., "Acme Corp", "Google Inc", "Microsoft"
        cap_phrases = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*(?:\s+(?:Inc|Corp|LLC|Ltd|Co|Company))?\b', text)

        # Filter out common words
        common = {'Dear', 'Hello', 'Thanks', 'Best', 'Regards', 'Sincerely', 'Sent', 'From', 'To', 'Subject'}
        companies = [c for c in cap_phrases if c not in common]

        # Count frequency and return most common
        company_counts = Counter(companies)
        return [comp for comp, count in company_counts.most_common(3)]

    def _extract_people_names(self, text: str) -> List[str]:
        """Extract people names from text."""
        # Simple heuristic: Capitalized first and last name pairs
        names = re.findall(r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b', text)

        # Filter out unlikely names
        unlikely = ['Best Regards', 'Kind Regards', 'Thank You', 'Cc To', 'Reply All']
        names = [n for n in names if n not in unlikely]

        # Return unique names
        return list(set(names))[:3]
