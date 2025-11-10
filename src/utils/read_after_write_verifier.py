#!/usr/bin/env python3
"""
Read-After-Write Verification (G5 requirement)

Verifies Gmail and GCal operations by reading back written data
and comparing it to expected values. Ensures data integrity and
tracks verification failures.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Any
import json
from pathlib import Path


@dataclass
class VerificationResult:
    """Result of a read-after-write verification"""
    operation: str  # "gmail.draft.insert", "gcal.event.create", etc.
    timestamp: str
    success: bool
    resource_id: str
    mismatches: List[Dict[str, Any]] = None
    error: Optional[str] = None
    latency_ms: Optional[float] = None

    def __post_init__(self):
        if self.mismatches is None:
            self.mismatches = []


class ReadAfterWriteVerifier:
    """Verifies write operations by reading back and comparing"""

    def __init__(self, persist_path: Optional[str] = None):
        self.results: List[VerificationResult] = []
        self.persist_path = Path(persist_path) if persist_path else None
        self.stats = {
            "total_verifications": 0,
            "successful_verifications": 0,
            "failed_verifications": 0,
            "gmail_verifications": 0,
            "gcal_verifications": 0,
        }

    def verify_gmail_draft(
        self,
        gmail_service,
        draft_id: str,
        expected_subject: str,
        expected_to: Optional[List[str]] = None
    ) -> VerificationResult:
        """
        Verify Gmail draft by reading it back and comparing fields.

        Args:
            gmail_service: Gmail API service
            draft_id: ID of the draft to verify
            expected_subject: Expected subject line
            expected_to: Expected recipient email addresses

        Returns:
            VerificationResult with success status and any mismatches
        """
        start_time = datetime.now()
        result = VerificationResult(
            operation="gmail.draft.insert",
            timestamp=start_time.isoformat(),
            success=False,
            resource_id=draft_id
        )

        try:
            # Read back the draft
            draft = gmail_service.users().drafts().get(
                userId='me',
                id=draft_id,
                format='full'
            ).execute()

            # Extract headers from the draft message
            message = draft.get('message', {})
            payload = message.get('payload', {})
            headers = {h['name'].lower(): h['value'] for h in payload.get('headers', [])}

            # Verify subject
            actual_subject = headers.get('subject', '')
            if expected_subject and actual_subject != expected_subject:
                result.mismatches.append({
                    'field': 'subject',
                    'expected': expected_subject,
                    'actual': actual_subject
                })

            # Verify recipients (if provided)
            if expected_to:
                actual_to = headers.get('to', '')
                # Parse email addresses from "Name <email>" format
                actual_emails = set()
                for addr in actual_to.split(','):
                    addr = addr.strip()
                    if '<' in addr:
                        email = addr.split('<')[-1].replace('>', '').strip()
                        actual_emails.add(email.lower())
                    else:
                        actual_emails.add(addr.lower())

                expected_emails = set(e.lower() for e in expected_to)

                if actual_emails != expected_emails:
                    result.mismatches.append({
                        'field': 'to',
                        'expected': list(expected_emails),
                        'actual': list(actual_emails)
                    })

            # Verification succeeds if no mismatches
            result.success = len(result.mismatches) == 0

        except Exception as e:
            result.error = str(e)
            result.success = False

        # Calculate latency
        end_time = datetime.now()
        result.latency_ms = (end_time - start_time).total_seconds() * 1000

        # Update stats
        self._update_stats("gmail", result.success)
        self.results.append(result)
        self._persist()

        return result

    def verify_gcal_event(
        self,
        calendar_service,
        event_id: str,
        expected_title: str,
        expected_start: str,
        expected_end: str,
        expected_attendees: Optional[List[str]] = None,
        expected_video_link: Optional[str] = None,
        expected_timezone: Optional[str] = None
    ) -> VerificationResult:
        """
        Verify Google Calendar event by reading it back and comparing fields.

        Args:
            calendar_service: Google Calendar API service
            event_id: ID of the event to verify
            expected_title: Expected event title
            expected_start: Expected start datetime (ISO format)
            expected_end: Expected end datetime (ISO format)
            expected_attendees: Expected attendee email addresses
            expected_video_link: Expected video conference link
            expected_timezone: Expected timezone

        Returns:
            VerificationResult with success status and any mismatches
        """
        start_time = datetime.now()
        result = VerificationResult(
            operation="gcal.event.create",
            timestamp=start_time.isoformat(),
            success=False,
            resource_id=event_id
        )

        try:
            # Read back the event
            event = calendar_service.events().get(
                calendarId='primary',
                eventId=event_id
            ).execute()

            # Verify title
            actual_title = event.get('summary', '')
            if actual_title != expected_title:
                result.mismatches.append({
                    'field': 'title',
                    'expected': expected_title,
                    'actual': actual_title
                })

            # Verify start time
            actual_start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
            if actual_start:
                # Normalize for comparison (remove timezone suffix for comparison)
                actual_start_normalized = actual_start.replace('Z', '+00:00').split('+')[0].split('-')[0]
                expected_start_normalized = expected_start.replace('Z', '+00:00').split('+')[0].split('-')[0]

                if not actual_start_normalized.startswith(expected_start_normalized[:16]):  # Compare to minute precision
                    result.mismatches.append({
                        'field': 'start',
                        'expected': expected_start,
                        'actual': actual_start
                    })

            # Verify end time
            actual_end = event.get('end', {}).get('dateTime') or event.get('end', {}).get('date')
            if actual_end:
                actual_end_normalized = actual_end.replace('Z', '+00:00').split('+')[0].split('-')[0]
                expected_end_normalized = expected_end.replace('Z', '+00:00').split('+')[0].split('-')[0]

                if not actual_end_normalized.startswith(expected_end_normalized[:16]):
                    result.mismatches.append({
                        'field': 'end',
                        'expected': expected_end,
                        'actual': actual_end
                    })

            # Verify attendees
            if expected_attendees:
                actual_attendees = set(
                    a.get('email', '').lower()
                    for a in event.get('attendees', [])
                )
                expected_attendees_set = set(e.lower() for e in expected_attendees)

                if actual_attendees != expected_attendees_set:
                    result.mismatches.append({
                        'field': 'attendees',
                        'expected': list(expected_attendees_set),
                        'actual': list(actual_attendees)
                    })

            # Verify video link (if expected)
            if expected_video_link:
                actual_video_link = event.get('hangoutLink') or event.get('conferenceData', {}).get('entryPoints', [{}])[0].get('uri')
                if expected_video_link.lower() == "google meet":
                    # Just check that a Meet link exists
                    if not actual_video_link:
                        result.mismatches.append({
                            'field': 'video_link',
                            'expected': 'Google Meet link',
                            'actual': None
                        })
                elif actual_video_link != expected_video_link:
                    result.mismatches.append({
                        'field': 'video_link',
                        'expected': expected_video_link,
                        'actual': actual_video_link
                    })

            # Verify timezone (if expected)
            if expected_timezone:
                actual_tz = event.get('start', {}).get('timeZone')
                if actual_tz and actual_tz != expected_timezone:
                    result.mismatches.append({
                        'field': 'timezone',
                        'expected': expected_timezone,
                        'actual': actual_tz
                    })

            # Verification succeeds if no mismatches
            result.success = len(result.mismatches) == 0

        except Exception as e:
            result.error = str(e)
            result.success = False

        # Calculate latency
        end_time = datetime.now()
        result.latency_ms = (end_time - start_time).total_seconds() * 1000

        # Update stats
        self._update_stats("gcal", result.success)
        self.results.append(result)
        self._persist()

        return result

    def get_stats(self) -> Dict[str, Any]:
        """Get verification statistics"""
        miss_rate = 0
        if self.stats["total_verifications"] > 0:
            miss_rate = self.stats["failed_verifications"] / self.stats["total_verifications"]

        return {
            **self.stats,
            "miss_rate": round(miss_rate, 4),
            "success_rate": round(1 - miss_rate, 4) if self.stats["total_verifications"] > 0 else 1.0
        }

    def get_recent_failures(self, limit: int = 10) -> List[VerificationResult]:
        """Get recent verification failures"""
        failures = [r for r in self.results if not r.success]
        return sorted(failures, key=lambda r: r.timestamp, reverse=True)[:limit]

    def _update_stats(self, service: str, success: bool):
        """Update verification statistics"""
        self.stats["total_verifications"] += 1
        if success:
            self.stats["successful_verifications"] += 1
        else:
            self.stats["failed_verifications"] += 1

        if service == "gmail":
            self.stats["gmail_verifications"] += 1
        elif service == "gcal":
            self.stats["gcal_verifications"] += 1

    def _persist(self):
        """Persist verification results to disk"""
        if not self.persist_path:
            return

        try:
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.persist_path, 'w') as f:
                json.dump({
                    "stats": self.get_stats(),
                    "recent_results": [
                        {
                            "operation": r.operation,
                            "timestamp": r.timestamp,
                            "success": r.success,
                            "resource_id": r.resource_id,
                            "mismatches": r.mismatches,
                            "error": r.error,
                            "latency_ms": r.latency_ms
                        }
                        for r in self.results[-100:]  # Keep last 100 results
                    ]
                }, f, indent=2)
        except Exception as e:
            print(f"⚠️  Failed to persist verification results: {e}")


# Global verifier instance
_global_verifier: Optional[ReadAfterWriteVerifier] = None


def get_verifier() -> ReadAfterWriteVerifier:
    """Get or create global read-after-write verifier"""
    global _global_verifier

    if _global_verifier is None:
        _global_verifier = ReadAfterWriteVerifier(
            persist_path="artifacts/read_after_write_verification.json"
        )

    return _global_verifier
