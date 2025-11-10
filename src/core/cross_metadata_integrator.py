"""
Cross-Metadata Integrator

World-class metadata integration across all sources.

Combines:
- Email history and thread context
- Calendar events and meeting history
- Person relationship data
- Project/topic tracking
- Temporal patterns

Outputs rich context for executive-quality drafts.

FIX-ID: FIX-20251110-world-class-metadata
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from zoneinfo import ZoneInfo


class CrossMetadataIntegrator:
    """
    Integrates metadata from multiple sources for world-class context.

    Sources integrated:
    1. Email cache (conversation history)
    2. Calendar (meeting history, availability)
    3. Person data (relationship context)
    4. Temporal patterns (when do we usually meet?)

    Output: Rich metadata bundle for draft generation
    """

    def __init__(
        self,
        calendar_intelligence=None,
        email_cache_service=None,
        user_timezone: str = "America/Los_Angeles"
    ):
        """
        Initialize cross-metadata integrator.

        Args:
            calendar_intelligence: CalendarIntelligenceService instance
            email_cache_service: EmailCacheService instance
            user_timezone: User's timezone
        """
        self.calendar_intel = calendar_intelligence
        self.email_cache = email_cache_service
        self.user_timezone = user_timezone

    def gather_comprehensive_context(
        self,
        recipient_email: str,
        draft_content_hint: Optional[str] = None,
        thread_emails: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Gather comprehensive cross-source metadata for drafting.

        WORLD-CLASS FEATURE: Pulls from ALL sources, not just email.

        Args:
            recipient_email: Email of person we're drafting to
            draft_content_hint: Optional hint about draft content (e.g., "meeting for coffee")
            thread_emails: Optional email thread history

        Returns:
            Rich metadata bundle:
            {
                'person_context': {
                    'name': 'John Smith',
                    'email': 'john@company.com',
                    'last_email_date': '2025-11-05',
                    'days_since_last_email': 5,
                    'total_emails': 12
                },
                'meeting_context': {
                    'last_meeting_title': 'Q4 Planning',
                    'last_meeting_date': '2025-10-15',
                    'days_since_last_meeting': 26,
                    'total_meetings': 5,
                    'typical_meeting_duration': 30,
                    'enrichment_text': 'Following up from our meeting on October 15...'
                },
                'relationship_strength': 'frequent',  # frequent | occasional | new
                'suggested_tone': 'professional-familiar',  # professional-familiar | professional-formal | casual
                'topics_discussed': ['Q4 planning', 'Budget review', 'Team expansion'],
                'scheduling_context': {
                    'needs_scheduling': True,  # Detected from draft_content_hint
                    'optimal_times': [...],  # From calendar intelligence
                    'preferred_duration': 30
                }
            }
        """
        context = {
            'person_context': {},
            'meeting_context': {},
            'relationship_strength': 'new',
            'suggested_tone': 'professional-formal',
            'topics_discussed': [],
            'scheduling_context': {}
        }

        # Gather person context from emails
        if thread_emails:
            context['person_context'] = self._analyze_email_relationship(
                recipient_email,
                thread_emails
            )
            context['topics_discussed'] = self._extract_discussion_topics(thread_emails)

        # Gather meeting context from calendar
        if self.calendar_intel:
            context['meeting_context'] = self._analyze_meeting_relationship(recipient_email)

        # Determine relationship strength
        context['relationship_strength'] = self._calculate_relationship_strength(
            context['person_context'],
            context['meeting_context']
        )

        # Suggest appropriate tone
        context['suggested_tone'] = self._suggest_tone(
            context['relationship_strength'],
            context['person_context'],
            context['meeting_context']
        )

        # Detect scheduling needs and gather availability
        if draft_content_hint:
            context['scheduling_context'] = self._analyze_scheduling_needs(
                draft_content_hint,
                recipient_email
            )

        return context

    def _analyze_email_relationship(
        self,
        recipient_email: str,
        thread_emails: List[Dict]
    ) -> Dict:
        """Analyze email relationship with person."""
        if not thread_emails:
            return {}

        # Get most recent email
        sorted_emails = sorted(
            thread_emails,
            key=lambda e: e.get('date', ''),
            reverse=True
        )
        most_recent = sorted_emails[0] if sorted_emails else {}

        # Extract name from email
        sender_name = most_recent.get('from', recipient_email)
        if '<' in sender_name:
            sender_name = sender_name.split('<')[0].strip()

        # Calculate days since last email
        try:
            last_email_date = datetime.fromisoformat(
                most_recent.get('date', '').replace('Z', '+00:00')
            )
            days_since = (datetime.now(ZoneInfo(self.user_timezone)) - last_email_date).days
        except:
            days_since = None

        return {
            'name': sender_name,
            'email': recipient_email,
            'last_email_date': most_recent.get('date'),
            'last_email_subject': most_recent.get('subject'),
            'days_since_last_email': days_since,
            'total_emails': len(thread_emails)
        }

    def _analyze_meeting_relationship(self, recipient_email: str) -> Dict:
        """Analyze meeting history with person."""
        meeting_history = self.calendar_intel.get_meeting_history_with_person(
            recipient_email,
            days_back=90
        )

        if not meeting_history:
            return {}

        most_recent = meeting_history[0]

        # Calculate typical meeting duration
        durations = []
        for meeting in meeting_history:
            try:
                start = datetime.fromisoformat(meeting['date'].replace('Z', '+00:00'))
                # Assume 30 min default if no end time
                durations.append(30)
            except:
                pass

        typical_duration = sum(durations) // len(durations) if durations else 30

        # Generate enrichment text
        days_ago = most_recent['days_ago']
        if days_ago <= 7:
            time_ref = "our meeting last week"
        elif days_ago <= 30:
            time_ref = f"our meeting on {most_recent['formatted_date']}"
        else:
            time_ref = f"our last meeting in {datetime.fromisoformat(most_recent['date'].replace('Z', '+00:00')).strftime('%B')}"

        enrichment = f"Following up from {time_ref} about {most_recent['title']}"

        return {
            'last_meeting_title': most_recent['title'],
            'last_meeting_date': most_recent['date'],
            'formatted_last_meeting': most_recent['formatted_date'],
            'days_since_last_meeting': days_ago,
            'total_meetings': len(meeting_history),
            'typical_meeting_duration': typical_duration,
            'enrichment_text': enrichment
        }

    def _extract_discussion_topics(self, thread_emails: List[Dict]) -> List[str]:
        """Extract key topics from email thread."""
        topics = set()

        for email in thread_emails[:5]:  # Last 5 emails
            subject = email.get('subject', '')

            # Remove Re: Fwd: etc
            subject = subject.replace('Re:', '').replace('Fwd:', '').replace('FW:', '').strip()

            if subject and len(subject) > 5:
                topics.add(subject)

        return list(topics)[:3]  # Top 3 topics

    def _calculate_relationship_strength(
        self,
        person_context: Dict,
        meeting_context: Dict
    ) -> str:
        """Calculate relationship strength: frequent | occasional | new."""
        email_count = person_context.get('total_emails', 0)
        meeting_count = meeting_context.get('total_meetings', 0)
        days_since_last_email = person_context.get('days_since_last_email', 9999)

        # Frequent: Many emails/meetings, recent contact
        if (email_count >= 5 or meeting_count >= 3) and days_since_last_email <= 14:
            return 'frequent'

        # Occasional: Some history, not super recent
        elif email_count >= 2 or meeting_count >= 1:
            return 'occasional'

        # New: Little to no history
        else:
            return 'new'

    def _suggest_tone(
        self,
        relationship_strength: str,
        person_context: Dict,
        meeting_context: Dict
    ) -> str:
        """Suggest appropriate email tone."""
        # Frequent relationship → professional-familiar
        if relationship_strength == 'frequent':
            return 'professional-familiar'

        # Has meeting history → professional-friendly
        elif meeting_context.get('total_meetings', 0) > 0:
            return 'professional-friendly'

        # New or occasional → professional-formal
        else:
            return 'professional-formal'

    def _analyze_scheduling_needs(
        self,
        draft_content_hint: str,
        recipient_email: str
    ) -> Dict:
        """Analyze if scheduling is needed and gather availability."""
        # Detect scheduling keywords
        scheduling_keywords = [
            'meet', 'meeting', 'schedule', 'call', 'coffee', 'lunch',
            'catch up', 'sync', 'discuss', 'chat', 'time', 'available'
        ]

        needs_scheduling = any(
            keyword in draft_content_hint.lower()
            for keyword in scheduling_keywords
        )

        if not needs_scheduling or not self.calendar_intel:
            return {'needs_scheduling': False}

        # Detect duration hints
        duration = 30  # Default
        if 'quick' in draft_content_hint.lower() or 'brief' in draft_content_hint.lower():
            duration = 15
        elif 'hour' in draft_content_hint.lower():
            duration = 60

        # Get optimal meeting times
        optimal_times = self.calendar_intel.find_optimal_meeting_times(
            duration_minutes=duration,
            days_ahead=7,
            num_options=3,
            attendee_email=recipient_email
        )

        return {
            'needs_scheduling': True,
            'optimal_times': optimal_times,
            'preferred_duration': duration,
            'scheduling_reason': self._extract_scheduling_reason(draft_content_hint)
        }

    def _extract_scheduling_reason(self, draft_content_hint: str) -> str:
        """Extract reason for meeting from draft hint."""
        # Simple extraction - look for context
        lower = draft_content_hint.lower()

        if 'coffee' in lower:
            return 'coffee'
        elif 'lunch' in lower:
            return 'lunch'
        elif 'discuss' in lower or 'talk about' in lower:
            return 'discussion'
        elif 'sync' in lower or 'catch up' in lower:
            return 'sync'
        else:
            return 'meeting'
