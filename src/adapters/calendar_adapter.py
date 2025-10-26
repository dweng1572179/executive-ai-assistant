"""
Calendar Adapter - Abstract interface for calendar providers

Supports Google Calendar and Office 365 Calendar.
Implements: read availability, create events, modify events, check conflicts
"""

from typing import List, Dict, Optional
from abc import ABC, abstractmethod
from datetime import datetime


class CalendarAdapter(ABC):
    """Abstract base class for calendar adapters."""

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the calendar service."""
        pass

    @abstractmethod
    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get calendar events in a date range."""
        pass

    @abstractmethod
    def create_event(self, title: str, start: datetime, end: datetime,
                    attendees: Optional[List[str]] = None) -> Dict:
        """Create a calendar event."""
        pass

    @abstractmethod
    def update_event(self, event_id: str, updates: Dict) -> bool:
        """Update an existing event."""
        pass

    @abstractmethod
    def check_conflicts(self, start: datetime, end: datetime) -> List[Dict]:
        """Check for scheduling conflicts."""
        pass


class MockCalendarAdapter(CalendarAdapter):
    """Mock calendar adapter for testing."""

    def __init__(self):
        self.connected = False
        self.events = []

    def connect(self) -> bool:
        """Mock connection."""
        print("📅 MockCalendarAdapter: Connected")
        self.connected = True
        return True

    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Return mock events."""
        return [
            {
                "id": "event-1",
                "title": "Board meeting",
                "start": "2025-10-25T16:00:00Z",
                "end": "2025-10-25T17:00:00Z",
                "attendees": ["ceo@company.com", "cfo@company.com"]
            }
        ]

    def create_event(self, title: str, start: datetime, end: datetime,
                    attendees: Optional[List[str]] = None) -> Dict:
        """Mock create event."""
        event = {
            "id": f"event-{len(self.events) + 1}",
            "title": title,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "attendees": attendees or []
        }
        self.events.append(event)
        print(f"📅 MockCalendarAdapter: Created event '{title}'")
        return event

    def update_event(self, event_id: str, updates: Dict) -> bool:
        """Mock update event."""
        print(f"📅 MockCalendarAdapter: Updated event {event_id}")
        return True

    def check_conflicts(self, start: datetime, end: datetime) -> List[Dict]:
        """Mock conflict check."""
        # Return no conflicts for demo
        return []


class GoogleCalendarAdapter(CalendarAdapter):
    """Google Calendar adapter for managing calendar events."""

    def __init__(self, client_id: str, client_secret: str, refresh_token: str):
        """Initialize Google Calendar adapter with OAuth credentials."""
        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.service = None
        self.connected = False

    def connect(self) -> bool:
        """Connect to Google Calendar API."""
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            # Create credentials object
            creds = Credentials(
                token=None,
                refresh_token=self.refresh_token,
                token_uri='https://oauth2.googleapis.com/token',
                client_id=self.client_id,
                client_secret=self.client_secret,
                scopes=[
                    'https://www.googleapis.com/auth/calendar',
                    'https://www.googleapis.com/auth/calendar.events',
                ]
            )

            # Build Calendar service
            self.service = build('calendar', 'v3', credentials=creds)
            self.connected = True
            print("📅 GoogleCalendarAdapter: Connected to Google Calendar API")
            return True

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to connect - {e}")
            return False

    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get calendar events in a date range."""
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected. Call connect() first.")
            return []

        try:
            # Convert datetime to RFC3339 format
            time_min = start_date.isoformat() + 'Z'
            time_max = end_date.isoformat() + 'Z'

            # Fetch events from primary calendar
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])

            # Parse and format events
            formatted_events = []
            for event in events:
                formatted_event = {
                    'id': event['id'],
                    'title': event.get('summary', '(No title)'),
                    'start': event['start'].get('dateTime', event['start'].get('date')),
                    'end': event['end'].get('dateTime', event['end'].get('date')),
                    'attendees': [
                        attendee.get('email')
                        for attendee in event.get('attendees', [])
                    ],
                    'location': event.get('location', ''),
                    'description': event.get('description', ''),
                    'status': event.get('status', 'confirmed'),
                    'html_link': event.get('htmlLink', '')
                }
                formatted_events.append(formatted_event)

            print(f"📅 GoogleCalendarAdapter: Fetched {len(formatted_events)} events")
            return formatted_events

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Error fetching events - {e}")
            return []

    def create_event(self, title: str, start: datetime, end: datetime,
                    attendees: Optional[List[str]] = None, description: str = "",
                    location: str = "") -> Dict:
        """Create a calendar event."""
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return {}

        try:
            # Build event object
            event = {
                'summary': title,
                'start': {
                    'dateTime': start.isoformat(),
                    'timeZone': 'America/Los_Angeles',  # TODO: Make configurable
                },
                'end': {
                    'dateTime': end.isoformat(),
                    'timeZone': 'America/Los_Angeles',
                },
            }

            if description:
                event['description'] = description

            if location:
                event['location'] = location

            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]

            # Create the event
            created_event = self.service.events().insert(
                calendarId='primary',
                body=event
            ).execute()

            print(f"📅 GoogleCalendarAdapter: Created event '{title}'")

            return {
                'id': created_event['id'],
                'title': created_event.get('summary'),
                'start': created_event['start'].get('dateTime'),
                'end': created_event['end'].get('dateTime'),
                'html_link': created_event.get('htmlLink')
            }

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to create event - {e}")
            return {}

    def update_event(self, event_id: str, updates: Dict) -> bool:
        """Update an existing event."""
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return False

        try:
            # Get existing event
            event = self.service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()

            # Apply updates
            if 'title' in updates:
                event['summary'] = updates['title']

            if 'start' in updates:
                event['start'] = {
                    'dateTime': updates['start'].isoformat(),
                    'timeZone': 'America/Los_Angeles',
                }

            if 'end' in updates:
                event['end'] = {
                    'dateTime': updates['end'].isoformat(),
                    'timeZone': 'America/Los_Angeles',
                }

            if 'attendees' in updates:
                event['attendees'] = [{'email': email} for email in updates['attendees']]

            if 'description' in updates:
                event['description'] = updates['description']

            if 'location' in updates:
                event['location'] = updates['location']

            # Update the event
            updated_event = self.service.events().update(
                calendarId='primary',
                eventId=event_id,
                body=event
            ).execute()

            print(f"📅 GoogleCalendarAdapter: Updated event {event_id}")
            return True

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to update event - {e}")
            return False

    def delete_event(self, event_id: str) -> bool:
        """Delete a calendar event."""
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return False

        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()

            print(f"📅 GoogleCalendarAdapter: Deleted event {event_id}")
            return True

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to delete event - {e}")
            return False

    def check_conflicts(self, start: datetime, end: datetime) -> List[Dict]:
        """Check for scheduling conflicts in a time range."""
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return []

        try:
            # Get events in the time range
            events = self.get_events(start, end)

            # Any event in this time range is a conflict
            conflicts = []
            for event in events:
                # Skip cancelled events
                if event.get('status') == 'cancelled':
                    continue

                conflicts.append(event)

            if conflicts:
                print(f"⚠️  GoogleCalendarAdapter: Found {len(conflicts)} conflicts")
            else:
                print(f"✓ GoogleCalendarAdapter: No conflicts found")

            return conflicts

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Error checking conflicts - {e}")
            return []

    def get_free_slots(self, date: datetime, duration_minutes: int = 60,
                      working_hours: tuple = (9, 17)) -> List[Dict]:
        """
        Find free time slots on a given date.

        Args:
            date: The date to check
            duration_minutes: Minimum slot duration
            working_hours: Tuple of (start_hour, end_hour) in 24h format

        Returns:
            List of free time slots
        """
        if not self.connected or not self.service:
            return []

        try:
            from datetime import timedelta

            # Set up time range for the day
            start_of_day = date.replace(hour=working_hours[0], minute=0, second=0, microsecond=0)
            end_of_day = date.replace(hour=working_hours[1], minute=0, second=0, microsecond=0)

            # Get all events for the day
            events = self.get_events(start_of_day, end_of_day)

            # Sort events by start time
            events.sort(key=lambda e: e['start'])

            free_slots = []
            current_time = start_of_day

            for event in events:
                # Parse event start time
                event_start = datetime.fromisoformat(event['start'].replace('Z', '+00:00'))

                # If there's a gap, it's a free slot
                if (event_start - current_time).total_seconds() >= duration_minutes * 60:
                    free_slots.append({
                        'start': current_time,
                        'end': event_start,
                        'duration_minutes': int((event_start - current_time).total_seconds() / 60)
                    })

                # Move current time to end of this event
                event_end = datetime.fromisoformat(event['end'].replace('Z', '+00:00'))
                current_time = max(current_time, event_end)

            # Check if there's time at end of day
            if (end_of_day - current_time).total_seconds() >= duration_minutes * 60:
                free_slots.append({
                    'start': current_time,
                    'end': end_of_day,
                    'duration_minutes': int((end_of_day - current_time).total_seconds() / 60)
                })

            print(f"📅 GoogleCalendarAdapter: Found {len(free_slots)} free slots")
            return free_slots

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Error finding free slots - {e}")
            return []


# TODO: Implement Office365CalendarAdapter
