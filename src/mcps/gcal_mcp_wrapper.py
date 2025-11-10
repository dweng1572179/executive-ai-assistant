"""
Google Calendar MCP Wrapper

Wraps GoogleCalendarAdapter to log all operations to MCP_receipts.json.
Drop-in replacement for GoogleCalendarAdapter with automatic receipt logging.

FIX-ID: FIX-20251101-gcal-mcp-wrapper
"""

from datetime import datetime
from functools import wraps
from typing import Any, Callable, Dict, List, Optional

from ..adapters.calendar_adapter import GoogleCalendarAdapter
from .mcp_logger import MCPLogger


def log_mcp_call(method_name: str):
    """
    Decorator to log MCP calls.

    Wraps methods to automatically log to MCP_receipts.json.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            logger = MCPLogger.get_instance()

            # Prepare redacted args
            args_dict = {}
            if args:
                args_dict['args'] = str(args)[:100]
            if kwargs:
                args_dict.update(kwargs)

            try:
                # Call original method
                result = func(self, *args, **kwargs)

                # Log success with summary
                response_summary = self._summarize_response(method_name, result)
                logger.log_call(
                    mcp_server='gcal_mcp',
                    method=method_name,
                    args=args_dict,
                    response_summary=response_summary,
                    success=True
                )

                return result

            except Exception as e:
                # Log failure
                logger.log_call(
                    mcp_server='gcal_mcp',
                    method=method_name,
                    args=args_dict,
                    success=False,
                    error=str(e)
                )
                raise

        return wrapper
    return decorator


class GCalMCPWrapper(GoogleCalendarAdapter):
    """
    Google Calendar MCP Wrapper - logs all operations to MCP_receipts.json.

    Drop-in replacement for GoogleCalendarAdapter with automatic MCP receipt logging.

    Usage:
        gcal = GCalMCPWrapper(client_id, client_secret, refresh_token)
        gcal.connect()
        events = gcal.get_events(start_date, end_date)
        # -> Automatically logged to artifacts/MCP_receipts.json
    """

    def __init__(self, client_id: str, client_secret: str, refresh_token: str):
        """Initialize GCal MCP wrapper."""
        super().__init__(client_id, client_secret, refresh_token)
        self.logger = MCPLogger.get_instance()

    def _summarize_response(self, method: str, result: Any) -> Dict:
        """
        Summarize response for logging (no full event details).

        Returns summary dict with counts, ids, success flags.
        """
        if result is None:
            return {}

        if isinstance(result, bool):
            return {'success': result}

        if isinstance(result, list):
            # Event list or conflicts
            return {
                'count': len(result),
                'sample_ids': [item.get('id', '') for item in result[:3]] if result else []
            }

        if isinstance(result, dict):
            # Single event or response
            summary = {'id': result.get('id', '')}
            if 'title' in result:
                summary['title'] = result['title'][:50]  # Truncate
            if 'success' in result:
                summary['success'] = result['success']
            if 'event_id' in result:
                summary['event_id'] = result['event_id']
            return summary

        if isinstance(result, str):
            # String result (meeting link, etc.)
            return {'value': result[:100]}

        return {'type': str(type(result))}

    @log_mcp_call('connect')
    def connect(self) -> bool:
        """Connect to Google Calendar API (logged)."""
        return super().connect()

    @log_mcp_call('get_events')
    def get_events(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get calendar events (logged)."""
        return super().get_events(start_date, end_date)

    @log_mcp_call('create_event')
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
        """Create calendar event (logged)."""
        return super().create_event(
            title, start, end, attendees, description, location, add_meet_link
        )

    @log_mcp_call('update_event')
    def update_event(self, event_id: str, updates: Dict) -> bool:
        """Update calendar event (logged)."""
        return super().update_event(event_id, updates)

    @log_mcp_call('delete_event')
    def delete_event(self, event_id: str) -> bool:
        """Delete calendar event (logged)."""
        return super().delete_event(event_id)

    @log_mcp_call('get_event_by_id')
    def get_event_by_id(self, event_id: str) -> Optional[Dict]:
        """Get event by ID (logged)."""
        return super().get_event_by_id(event_id)

    @log_mcp_call('update_rsvp')
    def update_rsvp(self, event_id: str, response_status: str, user_email: Optional[str] = None) -> Dict:
        """
        Update RSVP status (logged).

        CRITICAL: Used for G3 gate RSVP workflow testing.
        """
        return super().update_rsvp(event_id, response_status, user_email)

    @log_mcp_call('check_conflicts')
    def check_conflicts(self, start: datetime, end: datetime) -> List[Dict]:
        """Check for scheduling conflicts (logged)."""
        return super().check_conflicts(start, end)

    @log_mcp_call('create_meeting_link')
    def create_meeting_link(self, title: str = "Meeting", duration_minutes: int = 30) -> Optional[str]:
        """Create Google Meet link (logged)."""
        return super().create_meeting_link(title, duration_minutes)

    @log_mcp_call('get_free_slots')
    def get_free_slots(
        self,
        date: datetime,
        duration_minutes: int = 60,
        working_hours: tuple = (9, 17)
    ) -> List[Dict]:
        """
        Find free time slots (logged).

        CRITICAL: Used for G3 gate meeting proposal testing.
        """
        return super().get_free_slots(date, duration_minutes, working_hours)
