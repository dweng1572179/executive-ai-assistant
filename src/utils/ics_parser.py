"""
ICS Parser - Extract meeting details from calendar invites

Parses .ics (iCalendar) attachments to extract:
- Event ID
- Title/Summary
- Start/End times
- Attendees
- Organizer
- Location
- Description
- RSVP status
"""

from datetime import datetime
from typing import Dict, List, Optional
import base64


class ICSParser:
    """Parse ICS calendar invite files."""

    def __init__(self):
        """Initialize ICS parser."""
        self.icalendar_available = False
        try:
            import icalendar
            self.icalendar_available = True
            print("📅 ICSParser: Initialized with icalendar support")
        except ImportError:
            print("⚠️  ICSParser: icalendar not installed - ICS parsing disabled")
            print("   Install with: pip install icalendar")

    def parse_ics_attachment(self, attachment_data: str, filename: str = "") -> Optional[Dict]:
        """
        Parse an ICS attachment and extract meeting details.

        Args:
            attachment_data: Base64-encoded or raw ICS data
            filename: Original filename (for logging)

        Returns:
            Dict with meeting details or None if parsing fails

            Structure:
            {
                'event_id': str,           # Unique event identifier
                'title': str,              # Meeting title/summary
                'start': datetime,         # Start time
                'end': datetime,           # End time
                'duration_minutes': int,   # Duration in minutes
                'attendees': List[str],    # Email addresses of attendees
                'organizer': str,          # Organizer email
                'location': str,           # Meeting location
                'description': str,        # Meeting description
                'url': str,                # Meeting URL (Zoom, Meet, etc.)
                'rsvp_required': bool,     # Whether RSVP is needed
                'status': str,             # Event status (confirmed, tentative, cancelled)
            }
        """
        if not self.icalendar_available:
            print(f"❌ ICSParser: Cannot parse {filename} - icalendar not installed")
            return None

        try:
            import icalendar

            # Decode if base64
            try:
                if isinstance(attachment_data, str):
                    # Try base64 decode
                    ics_bytes = base64.b64decode(attachment_data)
                else:
                    ics_bytes = attachment_data
            except Exception:
                # Already decoded or raw string
                if isinstance(attachment_data, str):
                    ics_bytes = attachment_data.encode('utf-8')
                else:
                    ics_bytes = attachment_data

            # Parse ICS
            cal = icalendar.Calendar.from_ical(ics_bytes)

            # Extract first VEVENT (most ICS files have one event)
            for component in cal.walk():
                if component.name == "VEVENT":
                    event = self._extract_event_details(component)
                    if event:
                        print(f"✅ ICSParser: Parsed {filename} - {event.get('title', 'Untitled')}")
                        return event

            print(f"⚠️  ICSParser: No VEVENT found in {filename}")
            return None

        except Exception as e:
            print(f"❌ ICSParser: Failed to parse {filename} - {e}")
            return None

    def _extract_event_details(self, component) -> Dict:
        """
        Extract details from a VEVENT component.

        Args:
            component: icalendar VEVENT component

        Returns:
            Dict with event details
        """
        try:
            # Extract basic fields
            event_id = str(component.get('UID', ''))
            title = str(component.get('SUMMARY', 'Untitled Event'))
            description = str(component.get('DESCRIPTION', ''))
            location = str(component.get('LOCATION', ''))
            status = str(component.get('STATUS', 'CONFIRMED')).lower()

            # Extract times (handle both datetime and date objects)
            start = component.get('DTSTART')
            end = component.get('DTEND')

            if hasattr(start, 'dt'):
                start_dt = start.dt
            else:
                start_dt = start

            if hasattr(end, 'dt'):
                end_dt = end.dt
            else:
                end_dt = end

            # Convert to datetime if date only
            if not isinstance(start_dt, datetime):
                from datetime import time
                start_dt = datetime.combine(start_dt, time(0, 0))
            if not isinstance(end_dt, datetime):
                from datetime import time
                end_dt = datetime.combine(end_dt, time(0, 0))

            # Calculate duration
            duration = end_dt - start_dt
            duration_minutes = int(duration.total_seconds() / 60)

            # Extract organizer
            organizer = component.get('ORGANIZER')
            organizer_email = ''
            if organizer:
                # ORGANIZER format: mailto:email@example.com
                org_str = str(organizer)
                if 'mailto:' in org_str.lower():
                    organizer_email = org_str.lower().split('mailto:')[-1].strip()
                else:
                    organizer_email = org_str

            # Extract attendees
            attendees = []
            attendees_components = component.get('ATTENDEE')
            if attendees_components:
                # Handle single or multiple attendees
                if not isinstance(attendees_components, list):
                    attendees_components = [attendees_components]

                for attendee in attendees_components:
                    att_str = str(attendee)
                    if 'mailto:' in att_str.lower():
                        email = att_str.lower().split('mailto:')[-1].strip()
                        attendees.append(email)
                    else:
                        attendees.append(att_str)

            # Extract URL (meeting link)
            url = str(component.get('URL', ''))
            # Also check description for common meeting links
            if not url and description:
                import re
                # Look for Zoom, Meet, Teams links in description
                link_patterns = [
                    r'https?://[^\s]*zoom\.us/[^\s]*',
                    r'https?://meet\.google\.com/[^\s]*',
                    r'https?://teams\.microsoft\.com/[^\s]*',
                    r'https?://[^\s]*webex\.com/[^\s]*',
                ]
                for pattern in link_patterns:
                    match = re.search(pattern, description)
                    if match:
                        url = match.group(0)
                        break

            # Check if RSVP required
            rsvp_required = False
            if attendees:
                rsvp_required = True  # If attendees exist, RSVP is likely needed

            event = {
                'event_id': event_id,
                'title': title,
                'start': start_dt,
                'end': end_dt,
                'duration_minutes': duration_minutes,
                'attendees': attendees,
                'organizer': organizer_email,
                'location': location,
                'description': description,
                'url': url,
                'rsvp_required': rsvp_required,
                'status': status,
            }

            return event

        except Exception as e:
            print(f"❌ ICSParser: Failed to extract event details - {e}")
            return {}

    def parse_ics_from_email(self, email: Dict) -> Optional[Dict]:
        """
        Extract and parse ICS attachment from email.

        Args:
            email: Email dict with 'attachments' field

        Returns:
            Parsed event details or None
        """
        attachments = email.get('attachments', [])

        for attachment in attachments:
            filename = attachment.get('filename', '').lower()

            # Check if ICS file
            if filename.endswith('.ics') or 'calendar' in filename:
                data = attachment.get('data', '')
                if data:
                    event = self.parse_ics_attachment(data, filename)
                    if event:
                        return event

        return None

    def extract_meeting_context_from_body(self, email_body: str) -> Dict:
        """
        Extract meeting details from email body text (fallback for non-ICS).

        Looks for patterns like:
        - Time: Monday, Dec 5 at 2:00 PM
        - Location: Zoom link
        - Join URL: https://...

        Args:
            email_body: Email body text

        Returns:
            Dict with extracted details (may be incomplete)
        """
        import re
        from dateutil import parser

        context = {
            'has_time': False,
            'has_location': False,
            'has_url': False,
            'time_str': None,
            'location': None,
            'url': None,
        }

        # Extract meeting URLs
        url_patterns = [
            r'https?://[^\s]*zoom\.us/[^\s]*',
            r'https?://meet\.google\.com/[^\s]*',
            r'https?://teams\.microsoft\.com/[^\s]*',
            r'https?://[^\s]*webex\.com/[^\s]*',
        ]

        for pattern in url_patterns:
            match = re.search(pattern, email_body)
            if match:
                context['url'] = match.group(0)
                context['has_url'] = True
                break

        # Extract time mentions (very basic - full NLP would be better)
        time_patterns = [
            r'(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)[,\s]+\w+\s+\d+\s+at\s+\d+:\d+\s*(?:am|pm)',
            r'\d{1,2}/\d{1,2}/\d{2,4}\s+at\s+\d+:\d+\s*(?:am|pm)',
        ]

        for pattern in time_patterns:
            match = re.search(pattern, email_body, re.IGNORECASE)
            if match:
                context['time_str'] = match.group(0)
                context['has_time'] = True
                break

        return context
