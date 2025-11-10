"""
Calendar Adapter - Abstract interface for calendar providers

Supports Google Calendar and Office 365 Calendar.
Implements: read availability, create events, modify events, check conflicts
"""

import sys
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import retry logic (#P1-9)
from src.utils.retry import retry_with_backoff


# Define calendar_retry as alias to retry_with_backoff for backward compatibility
def calendar_retry(max_retries: int = 3):
    """Wrapper for retry logic on calendar operations (#P1-9)."""
    return retry_with_backoff(max_retries=max_retries, base_delay=2.0, max_delay=30.0, exceptions=(Exception,))


class CalendarAdapter(ABC):
    """Abstract base class for calendar adapters."""

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the calendar service."""

    @abstractmethod
    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get calendar events in a date range."""

    @abstractmethod
    def create_event(self, title: str, start: datetime, end: datetime, attendees: Optional[List[str]] = None) -> Dict:
        """Create a calendar event."""

    @abstractmethod
    def update_event(self, event_id: str, updates: Dict) -> bool:
        """Update an existing event."""

    @abstractmethod
    def check_conflicts(self, start: datetime, end: datetime) -> List[Dict]:
        """Check for scheduling conflicts."""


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
                "attendees": ["ceo@company.com", "cfo@company.com"],
            }
        ]

    def create_event(self, title: str, start: datetime, end: datetime, attendees: Optional[List[str]] = None) -> Dict:
        """Mock create event."""
        event = {
            "id": f"event-{len(self.events) + 1}",
            "title": title,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "attendees": attendees or [],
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
        from ..config.constants import CacheConfig

        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.service = None
        self.connected = False
        self.creds = None  # Store credentials for token refresh (#P0-4)

        # Event query cache (#16) - format: (time_min, time_max, cache_key) -> events
        self._events_cache = {}
        self._cache_max_size = CacheConfig.CALENDAR_CACHE_SIZE

    def _invalidate_cache(self) -> None:
        """Invalidate all calendar event caches after CRUD operations (#P1-10)."""
        self._events_cache.clear()
        print("🔄 GoogleCalendarAdapter: Cache invalidated after CRUD operation")

    def _refresh_token_if_needed(self) -> bool:
        """
        Refresh OAuth token if expired (#P0-4).

        Returns:
            bool: True if token is valid (refreshed if needed), False on error
        """
        try:
            from google.auth.transport.requests import Request

            # Check if credentials are expired or invalid
            if not self.creds or not self.creds.valid:
                if self.creds and self.creds.expired and self.creds.refresh_token:
                    # Token expired but refresh_token available - refresh it
                    print("🔄 GoogleCalendarAdapter: Refreshing expired OAuth token...")
                    self.creds.refresh(Request())
                    print("✅ GoogleCalendarAdapter: Token refreshed successfully")
                    return True
                else:
                    # No valid credentials at all
                    print("❌ GoogleCalendarAdapter: No valid credentials to refresh")
                    return False
            return True

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Token refresh failed - {e}")
            return False

    def connect(self) -> bool:
        """Connect to Google Calendar API with automatic token refresh (#P0-4)."""
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            # Create credentials object
            self.creds = Credentials(
                token=None,  # Will be populated on first refresh
                refresh_token=self.refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=self.client_id,
                client_secret=self.client_secret,
                scopes=[
                    "https://www.googleapis.com/auth/calendar",
                    "https://www.googleapis.com/auth/calendar.events",
                ],
            )

            # Refresh token immediately to get valid access token (#P0-4)
            print("🔄 GoogleCalendarAdapter: Obtaining access token...")
            self.creds.refresh(Request())
            print("✅ GoogleCalendarAdapter: Access token obtained")

            # Build Calendar service with refreshed credentials
            self.service = build("calendar", "v3", credentials=self.creds)
            self.connected = True
            print("📅 GoogleCalendarAdapter: Connected to Google Calendar API")
            return True

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to connect - {e}")
            import traceback

            traceback.print_exc()
            return False

    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get calendar events in a date range with automatic token refresh (#P0-4)."""
        from datetime import datetime as dt

        from ..utils.retries import calendar_retry

        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected. Call connect() first.")
            return []

        # Refresh token if needed before API call (#P0-4)
        if not self._refresh_token_if_needed():
            print("❌ GoogleCalendarAdapter: Token refresh failed, cannot fetch events")
            return []

        # Check cache first (#16) - use current hour as cache key for hourly refresh
        cache_key = dt.now().strftime("%Y%m%d%H")
        time_min = start_date.isoformat() + "Z"
        time_max = end_date.isoformat() + "Z"
        cache_lookup = (time_min, time_max, cache_key)

        if cache_lookup in self._events_cache:
            print(f"📅 GoogleCalendarAdapter: Cache hit for {start_date.date()} to {end_date.date()}")
            return self._events_cache[cache_lookup]

        # Apply retry decorator inline for API call (#5)
        @calendar_retry(max_retries=3)
        def _fetch_events():
            # Fetch events from primary calendar
            return (
                self.service.events()
                .list(calendarId="primary", timeMin=time_min, timeMax=time_max, singleEvents=True, orderBy="startTime")
                .execute()
            )

        try:
            # Fetch events with retry logic (#5)
            events_result = _fetch_events()
            events = events_result.get("items", [])

            # Parse and format events
            formatted_events = []
            for event in events:
                # Parse attendees with RSVP status
                attendees_list = []
                attendees_emails = []
                for attendee in event.get("attendees", []):
                    attendee_info = {
                        "email": attendee.get("email", ""),
                        "name": attendee.get("displayName", ""),
                        "responseStatus": attendee.get(
                            "responseStatus", "needsAction"
                        ),  # accepted, declined, tentative, needsAction
                        "optional": attendee.get("optional", False),
                        "organizer": attendee.get("organizer", False),
                    }
                    attendees_list.append(attendee_info)
                    attendees_emails.append(attendee.get("email", ""))

                formatted_event = {
                    "id": event["id"],
                    "title": event.get("summary", "(No title)"),
                    "start": event["start"].get("dateTime", event["start"].get("date")),
                    "end": event["end"].get("dateTime", event["end"].get("date")),
                    # Enhanced attendee info with RSVP status!
                    "attendees": attendees_emails,  # Keep for backward compatibility
                    "attendees_detailed": attendees_list,  # New: full attendee info with RSVP
                    "location": event.get("location", ""),
                    "description": event.get("description", ""),
                    "status": event.get("status", "confirmed"),
                    "html_link": event.get("htmlLink", ""),
                    # Additional useful metadata
                    "organizer": event.get("organizer", {}).get("email", ""),
                    "organizer_name": event.get("organizer", {}).get("displayName", ""),
                    "created": event.get("created", ""),
                    "updated": event.get("updated", ""),
                }
                formatted_events.append(formatted_event)

            # Cache the result (#16)
            self._events_cache[cache_lookup] = formatted_events

            # Enforce cache size limit (LRU eviction)
            if len(self._events_cache) > self._cache_max_size:
                # Remove oldest entry (first key)
                oldest_key = next(iter(self._events_cache))
                del self._events_cache[oldest_key]

            print(f"📅 GoogleCalendarAdapter: Fetched {len(formatted_events)} events (cached)")
            return formatted_events

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Error fetching events - {e}")
            return []

    def create_event(
        self,
        title: str,
        start: datetime,
        end: datetime,
        attendees: Optional[List[str]] = None,
        description: str = "",
        location: str = "",
        add_meet_link: bool = False,
    ) -> Dict:
        """Create a calendar event with optional Google Meet link and automatic token refresh (#P0-4)."""
        from ..config.constants import CalendarConfig
        from ..utils.retries import calendar_retry

        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return {}

        # Refresh token if needed before API call (#P0-4)
        if not self._refresh_token_if_needed():
            print("❌ GoogleCalendarAdapter: Token refresh failed, cannot create event")
            return {}

        try:
            # Build event object
            event = {
                "summary": title,
                "start": {
                    "dateTime": start.isoformat(),
                    "timeZone": CalendarConfig.DEFAULT_TIMEZONE,  # Configurable (#31)
                },
                "end": {
                    "dateTime": end.isoformat(),
                    "timeZone": CalendarConfig.DEFAULT_TIMEZONE,
                },
            }

            if description:
                event["description"] = description

            if location:
                event["location"] = location

            if attendees:
                event["attendees"] = [{"email": email} for email in attendees]

            # Add Google Meet conference if requested
            if add_meet_link:
                event["conferenceData"] = {
                    "createRequest": {
                        "requestId": f"{title}-{int(start.timestamp())}",
                        "conferenceSolutionKey": {"type": "hangoutsMeet"},
                    }
                }

            # Create the event with retry logic (#5)
            @calendar_retry(max_retries=3)
            def _create_event():
                return (
                    self.service.events()
                    .insert(calendarId="primary", body=event, conferenceDataVersion=1 if add_meet_link else 0)
                    .execute()
                )

            created_event = _create_event()

            print(f"📅 GoogleCalendarAdapter: Created event '{title}'" + (" with Google Meet" if add_meet_link else ""))

            # Invalidate cache after create operation (#P1-10)
            self._invalidate_cache()

            result = {
                "id": created_event["id"],
                "title": created_event.get("summary"),
                "start": created_event["start"].get("dateTime"),
                "end": created_event["end"].get("dateTime"),
                "htmlLink": created_event.get("htmlLink"),
            }

            # Include Google Meet link if available
            if add_meet_link and "conferenceData" in created_event:
                conference_data = created_event["conferenceData"]
                if "entryPoints" in conference_data:
                    for entry in conference_data["entryPoints"]:
                        if entry["entryPointType"] == "video":
                            result["hangoutLink"] = entry["uri"]
                            break

            return result

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to create event - {e}")
            return {}

    def update_event(self, event_id: str, updates: Dict) -> bool:
        """Update an existing event with automatic token refresh (#P0-4)."""
        from ..config.constants import CalendarConfig

        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return False

        # Refresh token if needed before API call (#P0-4)
        if not self._refresh_token_if_needed():
            print("❌ GoogleCalendarAdapter: Token refresh failed, cannot update event")
            return False

        try:
            # Get existing event
            event = self.service.events().get(calendarId="primary", eventId=event_id).execute()

            # Apply updates
            if "title" in updates:
                event["summary"] = updates["title"]

            if "start" in updates:
                event["start"] = {
                    "dateTime": updates["start"].isoformat(),
                    "timeZone": CalendarConfig.DEFAULT_TIMEZONE,
                }

            if "end" in updates:
                event["end"] = {
                    "dateTime": updates["end"].isoformat(),
                    "timeZone": CalendarConfig.DEFAULT_TIMEZONE,
                }

            if "attendees" in updates:
                event["attendees"] = [{"email": email} for email in updates["attendees"]]

            if "description" in updates:
                event["description"] = updates["description"]

            if "location" in updates:
                event["location"] = updates["location"]

            # Update the event
            updated_event = self.service.events().update(calendarId="primary", eventId=event_id, body=event).execute()

            print(f"📅 GoogleCalendarAdapter: Updated event {event_id}")

            # Invalidate cache after update operation (#P1-10)
            self._invalidate_cache()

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
            self.service.events().delete(calendarId="primary", eventId=event_id).execute()

            print(f"📅 GoogleCalendarAdapter: Deleted event {event_id}")

            # Invalidate cache after delete operation (#P1-10)
            self._invalidate_cache()

            return True

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to delete event - {e}")
            return False

    def get_event_by_id(self, event_id: str) -> Optional[Dict]:
        """
        Get a specific calendar event by ID with automatic token refresh.

        Args:
            event_id: Google Calendar event ID

        Returns:
            Dict with event details or None if not found

        CRITICAL: Used for RSVP workflow to fetch meeting details before responding
        """
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return None

        # Refresh token if needed before API call
        if not self._refresh_token_if_needed():
            print("❌ GoogleCalendarAdapter: Token refresh failed, cannot get event")
            return None

        try:
            event = self.service.events().get(calendarId="primary", eventId=event_id).execute()

            # Parse event details
            parsed_event = {
                'id': event.get('id'),
                'title': event.get('summary', 'Untitled Event'),
                'start': event.get('start', {}).get('dateTime'),
                'end': event.get('end', {}).get('dateTime'),
                'location': event.get('location', ''),
                'description': event.get('description', ''),
                'attendees': event.get('attendees', []),
                'organizer': event.get('organizer', {}),
                'hangoutLink': event.get('hangoutLink', ''),
                'htmlLink': event.get('htmlLink', ''),
                'status': event.get('status', ''),
            }

            print(f"📅 GoogleCalendarAdapter: Fetched event {event_id} - {parsed_event['title']}")
            return parsed_event

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Failed to get event {event_id} - {e}")
            return None

    def update_rsvp(self, event_id: str, response_status: str, user_email: Optional[str] = None) -> Dict:
        """
        Update RSVP status for a calendar event.

        Args:
            event_id: Google Calendar event ID
            response_status: 'accepted', 'declined', or 'tentative'
            user_email: Optional email of user (defaults to connected account)

        Returns:
            Dict with success status and message

        CRITICAL: This enables full RSVP workflow for meeting invitations
        """
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return {'success': False, 'error': 'Not connected to calendar'}

        # Validate response status
        valid_statuses = ['accepted', 'declined', 'tentative', 'needsAction']
        if response_status not in valid_statuses:
            return {'success': False, 'error': f'Invalid status: {response_status}. Must be one of {valid_statuses}'}

        # Refresh token if needed before API call
        if not self._refresh_token_if_needed():
            print("❌ GoogleCalendarAdapter: Token refresh failed, cannot update RSVP")
            return {'success': False, 'error': 'Token refresh failed'}

        try:
            # Get the event
            event = self.service.events().get(calendarId="primary", eventId=event_id).execute()

            # Get user's email (use connected account if not provided)
            if not user_email:
                # Get user's primary email from calendar service
                about = self.service.calendars().get(calendarId='primary').execute()
                user_email = about.get('id', '')

            # Find user in attendees list and update their responseStatus
            attendees = event.get('attendees', [])
            user_found = False

            for attendee in attendees:
                if attendee.get('email', '').lower() == user_email.lower():
                    attendee['responseStatus'] = response_status
                    user_found = True
                    break

            if not user_found:
                # User not in attendees list - they might be the organizer or not invited
                organizer_email = event.get('organizer', {}).get('email', '')
                if organizer_email.lower() == user_email.lower():
                    print(f"ℹ️  User {user_email} is the organizer - no RSVP needed")
                    return {
                        'success': True,
                        'message': 'You are the organizer - no RSVP needed',
                        'event_id': event_id,
                        'is_organizer': True,
                    }
                else:
                    print(f"⚠️  User {user_email} not found in attendees list")
                    return {
                        'success': False,
                        'error': f'User {user_email} not invited to this event',
                        'event_id': event_id,
                    }

            # Update the event
            updated_event = self.service.events().update(
                calendarId="primary",
                eventId=event_id,
                body=event,
                sendUpdates='all'  # Send updates to all attendees
            ).execute()

            event_title = updated_event.get('summary', 'Event')
            print(f"✅ GoogleCalendarAdapter: Updated RSVP to '{response_status}' for {event_title}")

            # Invalidate cache after update
            self._invalidate_cache()

            return {
                'success': True,
                'message': f'RSVP updated to {response_status}',
                'event_id': event_id,
                'event_title': event_title,
                'response_status': response_status,
                'html_link': updated_event.get('htmlLink', ''),
            }

        except Exception as e:
            error_msg = f"Failed to update RSVP: {str(e)}"
            print(f"❌ GoogleCalendarAdapter: {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'event_id': event_id,
            }

    def check_conflicts(self, start: datetime, end: datetime) -> List[Dict]:
        """Check for scheduling conflicts in a time range with automatic token refresh (#P0-4)."""
        if not self.connected or not self.service:
            print("❌ GoogleCalendarAdapter: Not connected")
            return []

        # Note: get_events() already handles token refresh, no need to duplicate here

        try:
            # Get events in the time range (token refresh handled by get_events)
            events = self.get_events(start, end)

            # Any event in this time range is a conflict
            conflicts = []
            for event in events:
                # Skip cancelled events
                if event.get("status") == "cancelled":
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

    def create_meeting_link(self, title: str = "Meeting", duration_minutes: int = 30) -> Optional[str]:
        """
        Create a simple Google Meet link (without creating a calendar event).

        Returns the Google Meet link URL.
        For now, returns the generic Google Meet link since we don't need to schedule an actual event.
        """
        # Generic Google Meet link that anyone can use to create an instant meeting
        return "https://meet.google.com/new"

    def get_free_slots(self, date: datetime, duration_minutes: int = 60, working_hours: tuple = (9, 17)) -> List[Dict]:
        """
        Find free time slots on a given date with automatic token refresh (#P0-4).

        Args:
            date: The date to check
            duration_minutes: Minimum slot duration
            working_hours: Tuple of (start_hour, end_hour) in 24h format

        Returns:
            List of free time slots
        """
        if not self.connected or not self.service:
            return []

        # Note: This method calls get_events() which already handles token refresh

        try:
            pass

            # Set up time range for the day
            start_of_day = date.replace(hour=working_hours[0], minute=0, second=0, microsecond=0)
            end_of_day = date.replace(hour=working_hours[1], minute=0, second=0, microsecond=0)

            # Get all events for the day
            events = self.get_events(start_of_day, end_of_day)

            # Sort events by start time
            events.sort(key=lambda e: e["start"])

            free_slots = []
            current_time = start_of_day

            for event in events:
                # Parse event start time
                event_start = datetime.fromisoformat(event["start"].replace("Z", "+00:00"))

                # If there's a gap, it's a free slot
                if (event_start - current_time).total_seconds() >= duration_minutes * 60:
                    free_slots.append(
                        {
                            "start": current_time,
                            "end": event_start,
                            "duration_minutes": int((event_start - current_time).total_seconds() / 60),
                        }
                    )

                # Move current time to end of this event
                event_end = datetime.fromisoformat(event["end"].replace("Z", "+00:00"))
                current_time = max(current_time, event_end)

            # Check if there's time at end of day
            if (end_of_day - current_time).total_seconds() >= duration_minutes * 60:
                free_slots.append(
                    {
                        "start": current_time,
                        "end": end_of_day,
                        "duration_minutes": int((end_of_day - current_time).total_seconds() / 60),
                    }
                )

            print(f"📅 GoogleCalendarAdapter: Found {len(free_slots)} free slots")
            return free_slots

        except Exception as e:
            print(f"❌ GoogleCalendarAdapter: Error finding free slots - {e}")
            return []


# TODO: Implement Office365CalendarAdapter
