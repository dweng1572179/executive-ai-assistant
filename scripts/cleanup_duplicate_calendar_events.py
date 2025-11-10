#!/usr/bin/env python3
"""
Cleanup Script: Remove Duplicate Calendar Events

This script finds and deletes duplicate calendar events (same title and start time).
Useful for cleaning up test events created during development.

Usage:
    python scripts/cleanup_duplicate_calendar_events.py [--dry-run] [--title-filter "Meeting"]

FIX-ID: FIX-20251102-calendar-cleanup
"""

import sys
import os
from datetime import datetime, timedelta
from collections import defaultdict
from typing import List, Dict

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.adapters.calendar_adapter import GoogleCalendarAdapter


def find_duplicates(events: List[Dict]) -> Dict[str, List[Dict]]:
    """
    Find duplicate events based on title and start time.

    Returns:
        Dict mapping (title, start_time) to list of duplicate events
    """
    event_groups = defaultdict(list)

    for event in events:
        # Get event title and start time
        # Note: CalendarAdapter returns formatted events with 'title' and 'start' as direct strings
        title = event.get('title') or event.get('summary', 'Untitled')
        start = event.get('start')  # Already formatted as string by adapter

        if start:
            # Group by (title, start_time)
            key = (title, start)
            event_groups[key].append(event)

    # Filter to only groups with duplicates
    duplicates = {k: v for k, v in event_groups.items() if len(v) > 1}

    return duplicates


def cleanup_duplicates(
    calendar: GoogleCalendarAdapter,
    days_ahead: int = 30,
    title_filter: str = None,
    dry_run: bool = True
) -> tuple[int, int]:
    """
    Find and delete duplicate calendar events.

    Args:
        calendar: Connected calendar adapter
        days_ahead: How many days ahead to search (default: 30)
        title_filter: Only consider events with this substring in title (optional)
        dry_run: If True, only show what would be deleted (default: True)

    Returns:
        Tuple of (total_duplicates_found, events_deleted)
    """
    # Get events for next N days
    start_date = datetime.now()
    end_date = start_date + timedelta(days=days_ahead)

    print(f"🔍 Fetching events from {start_date.date()} to {end_date.date()}...")
    events = calendar.get_events(start_date, end_date)
    print(f"📅 Found {len(events)} total events")

    # Filter by title if specified
    if title_filter:
        events = [e for e in events if title_filter.lower() in e.get('summary', '').lower()]
        print(f"🔍 Filtered to {len(events)} events matching '{title_filter}'")

    # Find duplicates
    duplicates = find_duplicates(events)

    if not duplicates:
        print("✅ No duplicates found!")
        return 0, 0

    total_duplicates = sum(len(events) for events in duplicates.values())
    print(f"\n⚠️  Found {len(duplicates)} groups with duplicates ({total_duplicates} total duplicate events)")

    # Show duplicates
    events_deleted = 0
    for (title, start_time), event_group in duplicates.items():
        print(f"\n📌 Duplicate group: '{title}' at {start_time}")
        print(f"   Found {len(event_group)} copies")

        # Keep first event, delete the rest
        events_to_delete = event_group[1:]

        for idx, event in enumerate(events_to_delete, 1):
            event_id = event.get('id')

            if dry_run:
                print(f"   [DRY RUN] Would delete event {idx}/{len(events_to_delete)}: {event_id}")
            else:
                print(f"   🗑️  Deleting event {idx}/{len(events_to_delete)}: {event_id}")
                success = calendar.delete_event(event_id)
                if success:
                    events_deleted += 1
                    print(f"      ✅ Deleted successfully")
                else:
                    print(f"      ❌ Failed to delete")

    return total_duplicates, events_deleted


def main():
    import argparse
    from dotenv import load_dotenv
    from pathlib import Path

    # Load environment variables from config/.env
    env_path = Path(__file__).parent.parent / 'config' / '.env'
    load_dotenv(dotenv_path=env_path)

    parser = argparse.ArgumentParser(description='Clean up duplicate calendar events')
    parser.add_argument('--dry-run', action='store_true', default=True,
                        help='Only show what would be deleted (default: True)')
    parser.add_argument('--execute', action='store_true',
                        help='Actually delete events (overrides --dry-run)')
    parser.add_argument('--yes', '-y', action='store_true',
                        help='Skip confirmation prompt')
    parser.add_argument('--title-filter', type=str,
                        help='Only consider events with this substring in title')
    parser.add_argument('--days-ahead', type=int, default=30,
                        help='How many days ahead to search (default: 30)')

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
        total_duplicates, events_deleted = cleanup_duplicates(
            calendar=calendar,
            days_ahead=args.days_ahead,
            title_filter=args.title_filter,
            dry_run=dry_run
        )

        # Summary
        print("\n" + "="*60)
        print("📊 SUMMARY")
        print("="*60)
        print(f"Total duplicate events found: {total_duplicates}")

        if dry_run:
            # Calculate how many would be kept (one per group) vs deleted (rest of group)
            num_groups = len(find_duplicates(calendar.get_events(datetime.now(), datetime.now() + timedelta(days=args.days_ahead))))
            events_to_delete = total_duplicates - num_groups  # Keep one per group, delete the rest
            print(f"Events that would be deleted: {events_to_delete}")
            print(f"Events that would be kept: {num_groups}")
            print("\nTo actually delete these events, run with --execute")
        else:
            print(f"Events deleted: {events_deleted}")
            print(f"Events failed to delete: {total_duplicates - events_deleted}")

        print("="*60)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
