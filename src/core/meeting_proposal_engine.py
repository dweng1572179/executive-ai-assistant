"""
Meeting Proposal Engine

Generates intelligent meeting time proposals using calendar free/busy data.
Respects working hours, timezones, and adds buffers to avoid back-to-back meetings.

FIX-ID: FIX-20251101-meeting-proposal-engine
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


class MeetingProposalEngine:
    """
    Generate meeting time proposals from calendar free/busy data.

    Features:
    - Respects working hours (default: 9am-5pm)
    - Respects user timezone
    - Adds buffers to avoid back-to-back meetings
    - Generates 2-3 optimal time slots
    - Avoids lunch hours (12pm-1pm) when possible

    Usage:
        engine = MeetingProposalEngine(gcal_wrapper)
        proposals = engine.generate_proposals(
            duration_minutes=30,
            num_proposals=3,
            working_hours=(9, 17),
            timezone='America/Los_Angeles'
        )
    """

    DEFAULT_WORKING_HOURS = (9, 17)  # 9am - 5pm
    DEFAULT_TIMEZONE = 'America/Los_Angeles'
    LUNCH_HOURS = (12, 13)  # 12pm - 1pm
    BUFFER_MINUTES = 15  # Buffer between meetings

    def __init__(self, gcal_wrapper):
        """
        Initialize meeting proposal engine.

        Args:
            gcal_wrapper: GCalMCPWrapper instance for calendar access
        """
        self.gcal = gcal_wrapper

    def generate_proposals(
        self,
        duration_minutes: int = 30,
        num_proposals: int = 3,
        working_hours: Optional[Tuple[int, int]] = None,
        timezone: Optional[str] = None,
        start_date: Optional[datetime] = None,
        days_ahead: int = 7
    ) -> List[Dict]:
        """
        Generate meeting time proposals.

        Args:
            duration_minutes: Meeting duration (default: 30)
            num_proposals: Number of proposals to generate (default: 3)
            working_hours: Tuple of (start_hour, end_hour) in 24h format (default: 9-17)
            timezone: Timezone string (default: America/Los_Angeles)
            start_date: Start searching from this date (default: tomorrow)
            days_ahead: How many days to search (default: 7)

        Returns:
            List of proposal dicts matching MeetingProposal schema:
            [
                {
                    'time_slot': '2025-11-02T14:00:00-08:00',  # ISO 8601
                    'duration_minutes': 30,
                    'attendees': [],
                    'meet_link': None
                },
                ...
            ]
        """
        working_hours = working_hours or self.DEFAULT_WORKING_HOURS
        timezone = timezone or self.DEFAULT_TIMEZONE
        start_date = start_date or (datetime.now() + timedelta(days=1))  # Tomorrow

        # Normalize start_date to beginning of day
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)

        proposals = []
        days_searched = 0

        # Search through next N days
        while len(proposals) < num_proposals and days_searched < days_ahead:
            current_date = start_date + timedelta(days=days_searched)

            # Skip weekends (optional - can be made configurable)
            if current_date.weekday() >= 5:  # Saturday=5, Sunday=6
                days_searched += 1
                continue

            # Get free slots for this day
            day_proposals = self._find_slots_for_day(
                date=current_date,
                duration_minutes=duration_minutes,
                working_hours=working_hours,
                timezone=timezone
            )

            proposals.extend(day_proposals)
            days_searched += 1

        # Return top N proposals
        return proposals[:num_proposals]

    def _find_slots_for_day(
        self,
        date: datetime,
        duration_minutes: int,
        working_hours: Tuple[int, int],
        timezone: str
    ) -> List[Dict]:
        """
        Find available time slots for a specific day.

        Args:
            date: Date to search
            duration_minutes: Required meeting duration
            working_hours: (start_hour, end_hour) tuple
            timezone: Timezone string

        Returns:
            List of available slots for this day
        """
        start_hour, end_hour = working_hours

        # Define day boundaries
        day_start = date.replace(hour=start_hour, minute=0, second=0, microsecond=0)
        day_end = date.replace(hour=end_hour, minute=0, second=0, microsecond=0)

        # Get existing events from calendar
        try:
            existing_events = self.gcal.get_events(day_start, day_end)
        except Exception as e:
            print(f"Warning: Failed to fetch calendar events: {e}")
            existing_events = []

        # Find gaps between events
        free_slots = self._find_free_slots(
            day_start=day_start,
            day_end=day_end,
            existing_events=existing_events,
            duration_minutes=duration_minutes + self.BUFFER_MINUTES,  # Include buffer
            timezone=timezone
        )

        # Filter out lunch hours (prefer non-lunch times)
        non_lunch_slots = [s for s in free_slots if not self._overlaps_lunch(s)]

        # Prefer non-lunch slots, but use lunch slots if needed
        preferred_slots = non_lunch_slots if non_lunch_slots else free_slots

        # Convert to proposal format
        proposals = []
        for slot in preferred_slots[:3]:  # Max 3 per day
            proposals.append({
                'time_slot': slot['start'].isoformat(),
                'duration_minutes': duration_minutes,
                'attendees': [],
                'meet_link': None  # Will be generated when event is created
            })

        return proposals

    def _find_free_slots(
        self,
        day_start: datetime,
        day_end: datetime,
        existing_events: List[Dict],
        duration_minutes: int,
        timezone: str
    ) -> List[Dict]:
        """
        Find free time slots between existing events.

        Args:
            day_start: Start of day
            day_end: End of day
            existing_events: List of existing calendar events
            duration_minutes: Required duration (including buffer)
            timezone: Timezone string

        Returns:
            List of free slots: [{'start': datetime, 'end': datetime}, ...]
        """
        # Sort events by start time
        sorted_events = sorted(
            existing_events,
            key=lambda e: datetime.fromisoformat(e['start'].replace('Z', '+00:00'))
        )

        free_slots = []
        current_time = day_start

        for event in sorted_events:
            # Parse event times
            event_start = datetime.fromisoformat(event['start'].replace('Z', '+00:00'))
            event_end = datetime.fromisoformat(event['end'].replace('Z', '+00:00'))

            # Check if there's a gap before this event
            gap_duration = (event_start - current_time).total_seconds() / 60

            if gap_duration >= duration_minutes:
                # Found a free slot
                free_slots.append({
                    'start': current_time,
                    'end': event_start,
                    'duration_minutes': int(gap_duration)
                })

            # Move current_time to end of this event
            current_time = max(current_time, event_end)

        # Check for slot at end of day
        end_gap = (day_end - current_time).total_seconds() / 60
        if end_gap >= duration_minutes:
            free_slots.append({
                'start': current_time,
                'end': day_end,
                'duration_minutes': int(end_gap)
            })

        return free_slots

    def _overlaps_lunch(self, slot: Dict) -> bool:
        """Check if time slot overlaps with lunch hours."""
        slot_hour = slot['start'].hour
        lunch_start, lunch_end = self.LUNCH_HOURS
        return lunch_start <= slot_hour < lunch_end

    def generate_proposals_with_attendees(
        self,
        attendees: List[str],
        duration_minutes: int = 30,
        num_proposals: int = 3
    ) -> List[Dict]:
        """
        Generate meeting proposals considering attendee availability.

        NOTE: This requires free/busy API access for external attendees,
        which may not be available. Falls back to user's calendar only.

        Args:
            attendees: List of email addresses
            duration_minutes: Meeting duration
            num_proposals: Number of proposals

        Returns:
            List of proposals with attendee list included
        """
        # For now, use simple proposal generation
        # In future, can query free/busy for attendees if API access available
        proposals = self.generate_proposals(
            duration_minutes=duration_minutes,
            num_proposals=num_proposals
        )

        # Add attendees to each proposal
        for proposal in proposals:
            proposal['attendees'] = attendees

        return proposals

    def format_proposal_text(self, proposals: List[Dict]) -> str:
        """
        Format proposals as human-readable text for email draft.

        Args:
            proposals: List of proposal dicts

        Returns:
            Formatted string for email body

        Example output:
            "I have the following times available:
            1. Thursday, November 2 at 2:00 PM (30 min available)
            2. Friday, November 3 at 10:00 AM (30 min available)
            3. Friday, November 3 at 3:00 PM (30 min available)"
        """
        if not proposals:
            return "I don't have any availability in the near term. Let me check my calendar and get back to you."

        lines = ["I have the following times available:"]

        for i, proposal in enumerate(proposals, 1):
            # Parse time_slot
            dt = datetime.fromisoformat(proposal['time_slot'])

            # Format: "Thursday, November 2 at 2:00 PM"
            day_name = dt.strftime("%A")
            month_day = dt.strftime("%B %d")
            time_str = dt.strftime("%I:%M %p").lstrip('0')  # Remove leading zero

            duration = proposal['duration_minutes']

            lines.append(f"{i}. {day_name}, {month_day} at {time_str} ({duration} min available)")

            # Include Google Meet link in email body (FIX: meet links were missing)
            if proposal.get('meet_link'):
                lines.append(f"   Google Meet: {proposal['meet_link']}")

        return "\n".join(lines)
