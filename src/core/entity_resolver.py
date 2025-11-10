#!/usr/bin/env python3
"""
Entity Resolution for Chat Console v2 (G6 requirement)

Implements person name resolution with:
- Sources priority: current thread participants, recent correspondents (30d), contacts
- Algorithm: exact email match, normalized name match, fuzzy threshold ≥ 0.88
- Disambiguation UI data when multiple matches
- Graceful handling of no matches
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import re
from difflib import SequenceMatcher


@dataclass
class PersonMatch:
    """A matched person entity"""
    email: str
    display_name: str
    source: str  # 'thread_participant', 'recent_correspondent', 'contact'
    confidence: float  # 0.0 to 1.0
    last_contact: Optional[str] = None  # ISO timestamp
    organization: Optional[str] = None


@dataclass
class EntityResolutionResult:
    """Result of entity resolution"""
    query: str
    exact_match: Optional[PersonMatch] = None
    candidates: List[PersonMatch] = None
    needs_disambiguation: bool = False
    no_match_found: bool = False

    def __post_init__(self):
        if self.candidates is None:
            self.candidates = []


class EntityResolver:
    """Resolves person names to email addresses with disambiguation support"""

    FUZZY_THRESHOLD = 0.88
    RECENT_DAYS = 30

    def __init__(self, gmail_service=None, calendar_service=None):
        self.gmail = gmail_service
        self.calendar = calendar_service

    def normalize_name(self, name: str) -> str:
        """
        Normalize name for comparison.
        - Lowercase
        - Remove accents
        - Strip extra whitespace
        """
        import unicodedata

        # Remove accents
        name = ''.join(
            c for c in unicodedata.normalize('NFD', name)
            if unicodedata.category(c) != 'Mn'
        )

        # Lowercase and strip
        name = name.lower().strip()

        # Normalize whitespace
        name = re.sub(r'\s+', ' ', name)

        return name

    def extract_email_from_header(self, header: str) -> Tuple[str, str]:
        """
        Extract email and display name from email header.
        Examples:
            "Ben Fan <ben@example.com>" -> ("ben@example.com", "Ben Fan")
            "ben@example.com" -> ("ben@example.com", "")
        """
        if '<' in header and '>' in header:
            email = header.split('<')[-1].replace('>', '').strip()
            display_name = header.split('<')[0].strip().strip('"')
            return (email, display_name)
        else:
            return (header.strip(), "")

    def fuzzy_match_score(self, query: str, target: str) -> float:
        """
        Calculate fuzzy match score using SequenceMatcher.
        Returns similarity ratio 0.0 to 1.0.
        """
        query_norm = self.normalize_name(query)
        target_norm = self.normalize_name(target)

        # Exact match after normalization
        if query_norm == target_norm:
            return 1.0

        # Token-based matching (handles "Ben Fan" vs "Fan, Ben")
        query_tokens = set(query_norm.split())
        target_tokens = set(target_norm.split())

        if query_tokens and target_tokens:
            token_overlap = len(query_tokens & target_tokens) / max(len(query_tokens), len(target_tokens))
            if token_overlap >= self.FUZZY_THRESHOLD:
                return token_overlap

        # Sequence matching
        return SequenceMatcher(None, query_norm, target_norm).ratio()

    def get_thread_participants(self, thread_id: str) -> List[PersonMatch]:
        """Extract participants from a specific thread"""
        participants = []

        if not self.gmail:
            return participants

        try:
            thread = self.gmail.users().threads().get(
                userId='me',
                id=thread_id,
                format='metadata',
                metadataHeaders=['From', 'To', 'Cc', 'Date']
            ).execute()

            seen_emails = set()

            for message in thread.get('messages', []):
                headers = {h['name'].lower(): h['value'] for h in message.get('payload', {}).get('headers', [])}

                for header_name in ['from', 'to', 'cc']:
                    if header_name in headers:
                        # Parse multiple addresses
                        addresses = headers[header_name].split(',')
                        for addr in addresses:
                            email, display_name = self.extract_email_from_header(addr)
                            if email and email not in seen_emails:
                                seen_emails.add(email)
                                participants.append(PersonMatch(
                                    email=email,
                                    display_name=display_name or email,
                                    source='thread_participant',
                                    confidence=1.0,
                                    last_contact=headers.get('date')
                                ))

        except Exception as e:
            print(f"Error fetching thread participants: {e}")

        return participants

    def get_recent_correspondents(self, days: int = RECENT_DAYS, max_results: int = 100) -> List[PersonMatch]:
        """Get recent email correspondents from the last N days"""
        correspondents = []

        if not self.gmail:
            return correspondents

        try:
            # Search for emails from last N days
            after_date = (datetime.now() - timedelta(days=days)).strftime('%Y/%m/%d')
            query = f'after:{after_date}'

            results = self.gmail.users().messages().list(
                userId='me',
                maxResults=max_results,
                q=query,
                fields='messages(id,threadId)'
            ).execute()

            messages = results.get('messages', [])
            seen_emails = set()

            for msg in messages[:max_results]:  # Limit processing
                try:
                    full_msg = self.gmail.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='metadata',
                        metadataHeaders=['From', 'To', 'Date']
                    ).execute()

                    headers = {h['name'].lower(): h['value'] for h in full_msg.get('payload', {}).get('headers', [])}

                    for header_name in ['from', 'to']:
                        if header_name in headers:
                            email, display_name = self.extract_email_from_header(headers[header_name])
                            if email and email not in seen_emails:
                                seen_emails.add(email)
                                correspondents.append(PersonMatch(
                                    email=email,
                                    display_name=display_name or email,
                                    source='recent_correspondent',
                                    confidence=0.9,
                                    last_contact=headers.get('date')
                                ))

                except Exception as e:
                    continue

        except Exception as e:
            print(f"Error fetching recent correspondents: {e}")

        return correspondents

    def resolve_person(
        self,
        query: str,
        context_thread_id: Optional[str] = None,
        max_candidates: int = 3
    ) -> EntityResolutionResult:
        """
        Resolve a person name query to email address(es).

        Args:
            query: Person name or email to resolve (e.g., "Ben Fan", "ben@example.com")
            context_thread_id: Optional thread ID for context-aware resolution
            max_candidates: Maximum candidates to return for disambiguation

        Returns:
            EntityResolutionResult with exact match, candidates, or no match
        """
        result = EntityResolutionResult(query=query)

        # Step 1: Check if query is already an email
        if '@' in query and '.' in query:
            result.exact_match = PersonMatch(
                email=query,
                display_name=query,
                source='direct_email',
                confidence=1.0
            )
            return result

        # Step 2: Gather candidates from sources (priority order)
        all_candidates = []

        # Priority 1: Current thread participants
        if context_thread_id:
            thread_participants = self.get_thread_participants(context_thread_id)
            all_candidates.extend(thread_participants)

        # Priority 2: Recent correspondents
        recent = self.get_recent_correspondents()
        all_candidates.extend(recent)

        # Priority 3: Contacts (if available - would need Google Contacts API)
        # TODO: Integrate Google Contacts API for additional candidates

        # Step 3: Match candidates using algorithm
        matches = []

        for candidate in all_candidates:
            # Exact email match
            if query.lower() == candidate.email.lower():
                result.exact_match = candidate
                result.exact_match.confidence = 1.0
                return result

            # Normalized name match
            if self.normalize_name(query) == self.normalize_name(candidate.display_name):
                matches.append(candidate)
                candidate.confidence = 1.0
                continue

            # Fuzzy match with threshold
            score = self.fuzzy_match_score(query, candidate.display_name)
            if score >= self.FUZZY_THRESHOLD:
                matches.append(candidate)
                candidate.confidence = score

        # Step 4: Determine result type
        if not matches:
            result.no_match_found = True
            return result

        # PRIORITY 2 FIX: Be conservative with short/ambiguous names
        # Only auto-pick if query is specific enough
        def is_specific_query(query: str, match: PersonMatch) -> bool:
            """
            Determine if query is specific enough to auto-pick.

            Auto-pick only if:
            1. Query is a full name (≥2 words, not just "ben")
            2. Match has perfect normalized name match (confidence = 1.0)
            3. Query is reasonably long (≥6 characters) AND perfect match

            Short ambiguous names like "ben" should always disambiguate.
            """
            query_words = query.strip().split()

            # Full names (2+ words) with perfect match → OK to auto-pick
            if len(query_words) >= 2 and match.confidence == 1.0:
                return True

            # Short names (1 word, < 6 chars) → Always disambiguate
            if len(query_words) == 1 and len(query.strip()) < 6:
                return False

            # Medium-length single names with perfect match → OK if normalized match
            if len(query_words) == 1 and match.confidence == 1.0:
                return True

            # Fuzzy matches (confidence < 1.0) → Always disambiguate
            return False

        if len(matches) == 1:
            # Check if query is specific enough to auto-pick
            if is_specific_query(query, matches[0]):
                result.exact_match = matches[0]
                return result
            else:
                # Query is too ambiguous - require disambiguation even with 1 match
                result.needs_disambiguation = True
                result.candidates = matches
                return result

        # Multiple matches - need disambiguation
        result.needs_disambiguation = True
        # Sort by confidence (desc) and source priority
        source_priority = {'thread_participant': 0, 'recent_correspondent': 1, 'contact': 2}
        matches.sort(
            key=lambda m: (-m.confidence, source_priority.get(m.source, 99), m.display_name)
        )
        result.candidates = matches[:max_candidates]

        return result

    def format_disambiguation_ui(self, result: EntityResolutionResult) -> Dict:
        """
        Format disambiguation result for UI display.

        Returns:
            Dict with structure for frontend to show disambiguation UI
        """
        if not result.needs_disambiguation:
            return {}

        return {
            'type': 'entity_disambiguation',
            'query': result.query,
            'message': f"I found multiple people matching '{result.query}'. Please select one:",
            'candidates': [
                {
                    'email': c.email,
                    'display_name': c.display_name,
                    'organization': c.organization,
                    'source': c.source,
                    'last_contact': c.last_contact,
                    'confidence': round(c.confidence, 2)
                }
                for c in result.candidates
            ]
        }

    def format_no_match_response(self, result: EntityResolutionResult) -> Dict:
        """
        Format no match result for UI display.

        Returns:
            Dict with structure to offer creating new email
        """
        if not result.no_match_found:
            return {}

        return {
            'type': 'entity_no_match',
            'query': result.query,
            'message': f"I couldn't find anyone matching '{result.query}' in your recent emails or contacts.",
            'action': {
                'type': 'compose_new_email',
                'to': result.query,
                'label': f"Start a new email to '{result.query}'"
            }
        }
