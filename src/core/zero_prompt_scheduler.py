#!/usr/bin/env python3
"""
Zero-Prompt Scheduling for Chat Console v2 (G6 requirement)

Parses natural language scheduling requests like:
- "Set up with Ben tomorrow afternoon"
- "Schedule a meeting with Sarah next Tuesday at 2pm"
- "Meet with the team Friday morning"

Infers: attendees, time window, duration, timezone, video conferencing
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import re
from zoneinfo import ZoneInfo


@dataclass
class SchedulingIntent:
    """Parsed scheduling intent from natural language"""
    raw_text: str
    attendee_names: List[str]  # Names to resolve via EntityResolver
    date_reference: Optional[str] = None  # "tomorrow", "next Tuesday", "Friday"
    time_reference: Optional[str] = None  # "afternoon", "2pm", "morning"
    duration_minutes: int = 60  # Default 1 hour
    timezone: str = "America/Los_Angeles"  # Default, should come from user profile
    include_video: bool = True  # Default Google Meet
    meeting_title: Optional[str] = None


@dataclass
class ParsedSchedule:
    """Structured schedule ready for calendar creation"""
    title: str
    attendees: List[str]  # Email addresses (resolved)
    start_datetime: datetime
    end_datetime: datetime
    timezone: str
    video_conference_link: Optional[str] = None
    description: Optional[str] = None


class ZeroPromptScheduler:
    """Parse natural language scheduling requests"""

    # Common time patterns
    TIME_PATTERNS = {
        'morning': (9, 0),    # 9:00 AM
        'afternoon': (14, 0),  # 2:00 PM
        'evening': (18, 0),    # 6:00 PM
        'noon': (12, 0),       # 12:00 PM
    }

    # Day patterns
    DAY_PATTERNS = {
        'today': 0,
        'tomorrow': 1,
        'next week': 7,
    }

    WEEKDAYS = {
        'monday': 0,
        'tuesday': 1,
        'wednesday': 2,
        'thursday': 3,
        'friday': 4,
        'saturday': 5,
        'sunday': 6,
    }

    def __init__(self, default_timezone: str = "America/Los_Angeles"):
        self.default_timezone = default_timezone

    def parse_scheduling_intent(self, text: str) -> Optional[SchedulingIntent]:
        """
        Parse natural language text into structured scheduling intent.

        Examples:
            "Set up with Ben tomorrow afternoon"
            "Schedule a meeting with Sarah next Tuesday at 2pm"
            "Meet with the team Friday morning for 30 minutes"
        """
        text_lower = text.lower()

        # Check if this is a scheduling request
        scheduling_triggers = [
            'set up', 'schedule', 'meet', 'meeting', 'call',
            'sync', 'catch up', 'connect', 'chat with'
        ]

        if not any(trigger in text_lower for trigger in scheduling_triggers):
            return None

        intent = SchedulingIntent(raw_text=text, attendee_names=[])

        # Extract attendee names
        # Pattern: "with [name]" or "with [name] and [name]"
        with_pattern = r'with\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?(?:\s+and\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)*)'
        with_match = re.search(with_pattern, text)

        if with_match:
            names_str = with_match.group(1)
            # Split on "and"
            names = re.split(r'\s+and\s+', names_str)
            intent.attendee_names = [name.strip() for name in names]

        # Extract date reference
        for day_ref, offset in self.DAY_PATTERNS.items():
            if day_ref in text_lower:
                intent.date_reference = day_ref
                break

        # Check for specific weekdays
        for weekday, day_num in self.WEEKDAYS.items():
            if weekday in text_lower:
                # Check if it's "next [weekday]" or just "[weekday]"
                if 'next' in text_lower:
                    intent.date_reference = f'next {weekday}'
                else:
                    intent.date_reference = weekday
                break

        # Extract time reference
        # Specific time: "at 2pm", "at 14:00", "at 3:30pm"
        time_match = re.search(r'at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', text_lower)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2)) if time_match.group(2) else 0
            meridiem = time_match.group(3)

            if meridiem == 'pm' and hour < 12:
                hour += 12
            elif meridiem == 'am' and hour == 12:
                hour = 0

            intent.time_reference = f'{hour:02d}:{minute:02d}'
        else:
            # Check for general time references
            for time_ref in self.TIME_PATTERNS.keys():
                if time_ref in text_lower:
                    intent.time_reference = time_ref
                    break

        # Extract duration
        duration_match = re.search(r'for\s+(\d+)\s*(min|minute|minutes|hour|hours)', text_lower)
        if duration_match:
            value = int(duration_match.group(1))
            unit = duration_match.group(2)
            if 'hour' in unit:
                intent.duration_minutes = value * 60
            else:
                intent.duration_minutes = value

        # Extract meeting title (optional)
        # Pattern: "schedule [title] with [name]"
        title_match = re.search(r'schedule\s+(?:a\s+)?([^w]+?)\s+with', text_lower)
        if title_match:
            title = title_match.group(1).strip()
            if title and title not in ['meeting', 'call', 'sync']:
                intent.meeting_title = title.title()

        return intent

    def resolve_datetime(
        self,
        date_ref: Optional[str],
        time_ref: Optional[str],
        timezone: str
    ) -> Tuple[datetime, datetime]:
        """
        Convert date and time references to actual datetime objects.

        Returns:
            Tuple of (start_datetime, end_datetime)
        """
        tz = ZoneInfo(timezone)
        now = datetime.now(tz)

        # Determine target date
        if not date_ref:
            # Default to tomorrow
            target_date = now.date() + timedelta(days=1)
        elif date_ref == 'today':
            target_date = now.date()
        elif date_ref == 'tomorrow':
            target_date = now.date() + timedelta(days=1)
        elif date_ref == 'next week':
            target_date = now.date() + timedelta(days=7)
        elif date_ref in self.WEEKDAYS:
            # This week's weekday or next week if already passed
            target_weekday = self.WEEKDAYS[date_ref]
            days_ahead = target_weekday - now.weekday()
            if days_ahead <= 0:  # Already passed this week
                days_ahead += 7
            target_date = now.date() + timedelta(days=days_ahead)
        elif date_ref and date_ref.startswith('next '):
            # Next specific weekday
            weekday_name = date_ref.replace('next ', '')
            if weekday_name in self.WEEKDAYS:
                target_weekday = self.WEEKDAYS[weekday_name]
                days_ahead = target_weekday - now.weekday()
                if days_ahead <= 0:
                    days_ahead += 7
                days_ahead += 7  # "next" means following week
                target_date = now.date() + timedelta(days=days_ahead)
            else:
                target_date = now.date() + timedelta(days=1)
        else:
            target_date = now.date() + timedelta(days=1)

        # Determine time
        if not time_ref:
            # Default to afternoon
            hour, minute = self.TIME_PATTERNS['afternoon']
        elif time_ref in self.TIME_PATTERNS:
            hour, minute = self.TIME_PATTERNS[time_ref]
        elif ':' in time_ref:
            # Specific time like "14:30"
            hour, minute = map(int, time_ref.split(':'))
        else:
            hour, minute = self.TIME_PATTERNS['afternoon']

        start_dt = datetime.combine(target_date, datetime.min.time()).replace(
            hour=hour, minute=minute, tzinfo=tz
        )

        return start_dt

    def create_schedule(
        self,
        intent: SchedulingIntent,
        resolved_attendees: List[str]
    ) -> ParsedSchedule:
        """
        Create a structured schedule from intent and resolved attendees.

        Args:
            intent: Parsed scheduling intent
            resolved_attendees: Email addresses (already resolved via EntityResolver)

        Returns:
            ParsedSchedule ready for calendar creation
        """
        start_dt = self.resolve_datetime(
            intent.date_reference,
            intent.time_reference,
            intent.timezone
        )

        end_dt = start_dt + timedelta(minutes=intent.duration_minutes)

        # Generate title
        if intent.meeting_title:
            title = intent.meeting_title
        elif len(resolved_attendees) == 1:
            # Extract name from email
            name = resolved_attendees[0].split('@')[0].replace('.', ' ').title()
            title = f"Meeting with {name}"
        elif len(resolved_attendees) > 1:
            title = f"Meeting with {len(resolved_attendees)} attendees"
        else:
            title = "Meeting"

        return ParsedSchedule(
            title=title,
            attendees=resolved_attendees,
            start_datetime=start_dt,
            end_datetime=end_dt,
            timezone=intent.timezone,
            video_conference_link="Google Meet" if intent.include_video else None,
            description=f"Scheduled via chat: {intent.raw_text}"
        )

    def format_confirmation(self, schedule: ParsedSchedule) -> Dict:
        """
        Format schedule for confirmation UI.

        Returns:
            Dict with user-friendly confirmation details
        """
        return {
            'type': 'schedule_confirmation',
            'title': schedule.title,
            'attendees': schedule.attendees,
            'start': schedule.start_datetime.isoformat(),
            'end': schedule.end_datetime.isoformat(),
            'timezone': schedule.timezone,
            'duration_minutes': int((schedule.end_datetime - schedule.start_datetime).total_seconds() / 60),
            'video_conference': schedule.video_conference_link,
            'formatted': {
                'date': schedule.start_datetime.strftime('%A, %B %d, %Y'),
                'time': f"{schedule.start_datetime.strftime('%I:%M %p')} - {schedule.end_datetime.strftime('%I:%M %p')} {schedule.timezone}",
                'attendees_list': ', '.join(schedule.attendees)
            }
        }
