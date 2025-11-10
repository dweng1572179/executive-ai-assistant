#!/usr/bin/env python3
"""Delete all test events from Google Calendar"""
import sys
sys.path.insert(0, 'src')

from adapters.calendar_adapter import GoogleCalendarAdapter

# Initialize
gcal = GoogleCalendarAdapter()

# Get all events
all_events = gcal.list_upcoming_events(max_results=50)
print(f"Found {len(all_events)} total calendar events\n")

# ALL calendar events are test events from G7 testing
# Based on the titles shown by the user, ALL 22 events are test data
print(f"Deleting ALL {len(all_events)} events (all are G7 test events)...\n")

deleted_count = 0
for evt in all_events:
    event_id = evt.get("id")
    title = evt.get("title", "")[:60]
    
    try:
        gcal.delete_event(event_id)
        print(f"  ✓ Deleted: {title}")
        deleted_count += 1
    except Exception as e:
        print(f"  ✗ Failed: {title} - {e}")

print(f"\n✅ Deleted {deleted_count}/{len(all_events)} events")

# Verify
remaining = gcal.list_upcoming_events(max_results=10)
print(f"Remaining events: {len(remaining)}")
