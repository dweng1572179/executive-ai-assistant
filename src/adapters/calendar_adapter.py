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


# TODO: Implement GoogleCalendarAdapter and Office365CalendarAdapter
