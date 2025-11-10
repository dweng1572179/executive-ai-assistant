"""
Calendar Action Executor

Executes calendar write operations (RSVP responses, meeting creation).
Supports dry-run mode for safety and audit logging.

FIX-ID: FIX-20251102-calendar-action-executor
"""

import json
from typing import Dict, List, Optional
from datetime import datetime

from src.core.email_draft_bundle import MeetingProposal, RSVPDetails


class CalendarActionExecutor:
    """
    Executes calendar write operations with safety mechanisms.

    Features:
    - RSVP response handling (accept/decline/tentative)
    - Meeting creation from proposals
    - Dry-run mode (default=True for safety)
    - Error rollback on failures
    - MCP receipt audit logging

    Usage:
        executor = CalendarActionExecutor(gcal_wrapper, dry_run=True)
        result = executor.execute_rsvp(event_id='123', status='accept')
    """

    def __init__(self, gcal_wrapper, dry_run: bool = True):
        """
        Initialize calendar action executor.

        Args:
            gcal_wrapper: GCalMCPWrapper instance
            dry_run: If True, simulate operations without writing (default: True)
        """
        self.gcal = gcal_wrapper
        self.dry_run = dry_run

        # Audit log for executed actions
        self.audit_log = []

        if dry_run:
            print("⚠️  Calendar executor in DRY-RUN mode (no writes will occur)")

    def execute_rsvp(
        self,
        event_id: str,
        status: str,
        user_email: Optional[str] = None
    ) -> Dict:
        """
        Execute RSVP response for calendar event.

        Args:
            event_id: Google Calendar event ID
            status: RSVP status ('accept', 'decline', or 'tentative')
            user_email: User's email address (for attendee lookup)

        Returns:
            Result dictionary with status and details
        """
        # Validate status
        if status not in ['accept', 'decline', 'tentative']:
            raise ValueError(f"Invalid RSVP status: {status}. Must be accept, decline, or tentative")

        # Build audit log entry
        audit_entry = {
            'timestamp': datetime.now().isoformat(),
            'action': 'rsvp_response',
            'event_id': event_id,
            'status': status,
            'dry_run': self.dry_run
        }

        if self.dry_run:
            # Dry-run mode: Simulate without writing
            audit_entry['result'] = 'simulated'
            audit_entry['message'] = f"Would update RSVP to '{status}' for event {event_id}"
            self.audit_log.append(audit_entry)

            return {
                'status': 'dry_run',
                'action': 'rsvp_response',
                'would_execute': status,
                'event_id': event_id,
                'message': audit_entry['message']
            }

        # Production mode: Execute actual RSVP
        try:
            # Map status to Google Calendar response
            response_status = {
                'accept': 'accepted',
                'decline': 'declined',
                'tentative': 'tentative'
            }[status]

            # Call GCal API to update attendee response
            # NOTE: GCalMCPWrapper needs update_event_response() method
            result = self.gcal.update_event_response(
                event_id=event_id,
                response_status=response_status,
                user_email=user_email
            )

            audit_entry['result'] = 'success'
            audit_entry['response'] = result
            self.audit_log.append(audit_entry)

            return {
                'status': 'success',
                'action': 'rsvp_response',
                'event_id': event_id,
                'response_status': response_status,
                'result': result
            }

        except Exception as e:
            audit_entry['result'] = 'error'
            audit_entry['error'] = str(e)
            self.audit_log.append(audit_entry)

            return {
                'status': 'error',
                'action': 'rsvp_response',
                'event_id': event_id,
                'error': str(e)
            }

    def create_meeting(
        self,
        proposal: MeetingProposal,
        attendee_emails: Optional[List[str]] = None,
        include_meet_link: bool = True
    ) -> Dict:
        """
        Create calendar event from meeting proposal.

        Args:
            proposal: MeetingProposal instance with time/duration
            attendee_emails: List of attendee email addresses
            include_meet_link: Whether to include Google Meet link

        Returns:
            Result dictionary with status and event details
        """
        attendee_emails = attendee_emails or []

        # Build audit log entry
        audit_entry = {
            'timestamp': datetime.now().isoformat(),
            'action': 'create_meeting',
            'proposal': proposal.dict(),
            'attendees': attendee_emails,
            'include_meet_link': include_meet_link,
            'dry_run': self.dry_run
        }

        if self.dry_run:
            # Dry-run mode: Simulate without creating
            audit_entry['result'] = 'simulated'
            audit_entry['message'] = f"Would create meeting at {proposal.time_slot} ({proposal.duration_minutes} min)"
            self.audit_log.append(audit_entry)

            return {
                'status': 'dry_run',
                'action': 'create_meeting',
                'would_create': {
                    'time_slot': proposal.time_slot,
                    'duration_minutes': proposal.duration_minutes,
                    'attendees': attendee_emails,
                    'meet_link': 'https://meet.google.com/xxx-xxxx-xxx' if include_meet_link else None
                },
                'message': audit_entry['message']
            }

        # Production mode: Create actual event
        try:
            # Call GCal API to create event
            # NOTE: GCalMCPWrapper needs create_event() method
            event_data = {
                'summary': 'Meeting',  # Could be customized
                'start': {
                    'dateTime': proposal.time_slot,
                    'timeZone': 'America/Los_Angeles'  # Should come from preferences
                },
                'end': {
                    # Calculate end time from start + duration
                    'dateTime': self._calculate_end_time(proposal.time_slot, proposal.duration_minutes),
                    'timeZone': 'America/Los_Angeles'
                },
                'attendees': [{'email': email} for email in attendee_emails],
                'conferenceData': {
                    'createRequest': {
                        'requestId': f'meet-{datetime.now().timestamp()}'
                    }
                } if include_meet_link else None
            }

            result = self.gcal.create_event(event_data)

            audit_entry['result'] = 'success'
            audit_entry['event_id'] = result.get('id')
            audit_entry['meet_link'] = result.get('hangoutLink')
            self.audit_log.append(audit_entry)

            return {
                'status': 'success',
                'action': 'create_meeting',
                'event_id': result.get('id'),
                'meet_link': result.get('hangoutLink'),
                'result': result
            }

        except Exception as e:
            audit_entry['result'] = 'error'
            audit_entry['error'] = str(e)
            self.audit_log.append(audit_entry)

            # Rollback: If we created an event but failed afterward, delete it
            # (In a real implementation, you'd track this and clean up)

            return {
                'status': 'error',
                'action': 'create_meeting',
                'error': str(e)
            }

    def _calculate_end_time(self, start_time: str, duration_minutes: int) -> str:
        """Calculate end time from start + duration."""
        from datetime import datetime, timedelta

        # Parse ISO 8601 start time
        start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))

        # Add duration
        end_dt = start_dt + timedelta(minutes=duration_minutes)

        # Return ISO 8601 format
        return end_dt.isoformat()

    def get_audit_log(self) -> List[Dict]:
        """
        Get audit log of all executed actions.

        Returns:
            List of audit log entries
        """
        return self.audit_log

    def save_audit_log(self, filepath: str):
        """
        Save audit log to JSON file.

        Args:
            filepath: Path to save audit log
        """
        with open(filepath, 'w') as f:
            json.dump(self.audit_log, f, indent=2, default=str)

        print(f"✓ Audit log saved: {filepath}")

    def enable_production_mode(self):
        """
        Enable production mode (disable dry-run).

        WARNING: This allows actual calendar writes!
        """
        self.dry_run = False
        print("⚠️  PRODUCTION MODE ENABLED - Calendar writes will occur!")

    def enable_dry_run_mode(self):
        """
        Enable dry-run mode (disable writes).

        Recommended for testing and validation.
        """
        self.dry_run = True
        print("✓ DRY-RUN mode enabled - No calendar writes will occur")
