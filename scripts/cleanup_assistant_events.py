#!/usr/bin/env python3
"""
Cleanup Script: Remove ALL Assistant-Created Calendar Events

This script finds and deletes all calendar events created by the Executive AI Assistant
(identified by description containing "Meeting proposed via Executive AI Assistant").

Usage:
    python scripts/cleanup_assistant_events.py [--dry-run] [--days-ahead 60]

FIX-ID: FIX-20251102-cleanup-assistant-events
"""

import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.adapters.calendar_adapter import GoogleCalendarAdapter


def find_assistant_events(events: List[Dict]) -> List[Dict]:
    """
    Find all events created by the Executive AI Assistant.

    Returns:
        List of assistant-created events
    """
    assistant_events = []

    for event in events:
        description = event.get('description', '')
        title = event.get('title') or event.get('summary', '')

        # Check if event was created by assistant (via description or title pattern)
        is_assistant_event = (
            'Meeting proposed via Executive AI Assistant' in description or
            'Executive AI Assistant' in description or
            title.startswith('Meeting:') or
            title.startswith('Meeting -') or
            title.startswith('Meeting with')
        )

        if is_assistant_event:
            assistant_events.append(event)

    return assistant_events


def cleanup_assistant_events(
    calendar: GoogleCalendarAdapter,
    days_ahead: int = 60,
    dry_run: bool = True
) -> tuple[int, int]:
    """
    Find and delete all assistant-created calendar events.

    Args:
        calendar: Connected calendar adapter
        days_ahead: How many days ahead to search (default: 60)
        dry_run: If True, only show what would be deleted (default: True)

    Returns:
        Tuple of (total_assistant_events_found, events_deleted)
    """
    # Get events for next N days
    start_date = datetime.now()
    end_date = start_date + timedelta(days=days_ahead)

    print(f"🔍 Fetching events from {start_date.date()} to {end_date.date()}...")
    events = calendar.get_events(start_date, end_date)
    print(f"📅 Found {len(events)} total events")

    # Find assistant-created events
    assistant_events = find_assistant_events(events)

    if not assistant_events:
        print("✅ No assistant-created events found!")
        return 0, 0

    print(f"\n⚠️  Found {len(assistant_events)} assistant-created events")

    # Show events
    events_deleted = 0
    for idx, event in enumerate(assistant_events, 1):
        title = event.get('title') or event.get('summary', 'Untitled')
        start = event.get('start', 'Unknown time')
        event_id = event.get('id')
        description = event.get('description', '')[:100]  # First 100 chars

        print(f"\n📌 Event {idx}/{len(assistant_events)}: '{title}'")
        print(f"   Time: {start}")
        print(f"   Description: {description}...")
        print(f"   ID: {event_id}")

        if dry_run:
            print(f"   [DRY RUN] Would delete this event")
        else:
            print(f"   🗑️  Deleting...")
            success = calendar.delete_event(event_id)
            if success:
                events_deleted += 1
                print(f"      ✅ Deleted successfully")
            else:
                print(f"      ❌ Failed to delete")

    return len(assistant_events), events_deleted


def main():
    import argparse
    from dotenv import load_dotenv

    # Load environment variables from config/.env
    env_path = Path(__file__).parent.parent / 'config' / '.env'
    load_dotenv(dotenv_path=env_path)

    parser = argparse.ArgumentParser(description='Clean up ALL assistant-created calendar events')
    parser.add_argument('--dry-run', action='store_true', default=True,
                        help='Only show what would be deleted (default: True)')
    parser.add_argument('--execute', action='store_true',
                        help='Actually delete events (overrides --dry-run)')
    parser.add_argument('--yes', '-y', action='store_true',
                        help='Skip confirmation prompt')
    parser.add_argument('--days-ahead', type=int, default=60,
                        help='How many days ahead to search (default: 60)')

    args = parser.parse_args()

    # If --execute is specified, override dry_run
    dry_run = not args.execute

    # Get calendar credentials from environment
    client_id = os.getenv("GOOGLE_CALENDAR_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET")
    refresh_token = os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN")

    if not all([client_id, client_secret, refresh_token]):
        print("❌ Missing Google Calendar credentials in environment variables")
        print("   Required: GOOGLE_CALENDAR_CLIENT_ID, GOOGLE_CALENDAR_CLIENT_SECRET, GOOGLE_CALENDAR_REFRESH_TOKEN")
        sys.exit(1)

    # Connect to calendar
    print("🔌 Connecting to Google Calendar...")
    calendar = GoogleCalendarAdapter(
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token
    )

    if not calendar.connect():
        print("❌ Failed to connect to Google Calendar")
        print("   Make sure you have credentials set up (token.json)")
        sys.exit(1)

    print("✅ Connected to Google Calendar\n")

    # Show mode
    if dry_run:
        print("🔍 DRY RUN MODE - No events will be deleted")
        print("   Use --execute to actually delete events\n")
    else:
        print("⚠️  EXECUTE MODE - Events will be PERMANENTLY deleted!")
        if not args.yes:
            response = input("   Are you sure? Type 'yes' to continue: ")
            if response.lower() != 'yes':
                print("❌ Cancelled")
                sys.exit(0)
        else:
            print("   Confirmation skipped (--yes flag provided)")
        print()

    # Run cleanup
    try:
        total_events, events_deleted = cleanup_assistant_events(
            calendar=calendar,
            days_ahead=args.days_ahead,
            dry_run=dry_run
        )

        # Summary
        print("\n" + "="*60)
        print("📊 SUMMARY")
        print("="*60)
        print(f"Total assistant-created events found: {total_events}")

        if dry_run:
            print(f"Events that would be deleted: {total_events}")
            print("\nTo actually delete these events, run with --execute")
        else:
            print(f"Events deleted: {events_deleted}")
            print(f"Events failed to delete: {total_events - events_deleted}")

        print("="*60)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
