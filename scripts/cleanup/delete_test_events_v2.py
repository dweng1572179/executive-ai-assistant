#!/usr/bin/env python3
"""Delete test events from Google Calendar"""
import sys
import os
sys.path.insert(0, 'src')

from adapters.calendar_adapter import CalendarAdapter

# Initialize calendar adapter
calendar = CalendarAdapter()

# Get all events
all_events = calendar.list_upcoming_events(max_results=50)
print(f"Found {len(all_events)} total calendar events\n")

# Filter test events
test_patterns = [
    "g5 verification",
    "verification test",
    "drop table",
    "<script>",
    "xss",
    "'; drop",
    "🎉🎉🎉🎉🎉",
    "会议 📅",
    "&lt;script&gt;",
    "&#x27;",
]

test_events = []
for event in all_events:
    title = event.get("title", "").lower()
    description = event.get("description", "").lower()
    
    if any(pattern.lower() in title for pattern in test_patterns):
        test_events.append(event)
    elif "verification" in description and "test" in description:
        test_events.append(event)

print(f"Found {len(test_events)} test events to delete:\n")
for evt in test_events[:5]:  # Show first 5
    title = evt.get("title", "No title")
    event_id = evt.get("id", "unknown")
    print(f"  - {title[:60]}")

if len(test_events) > 5:
    print(f"  ... and {len(test_events) - 5} more")

if not test_events:
    print("No test events found!")
    sys.exit(0)

# Delete events
print(f"\nDeleting {len(test_events)} test events...")
deleted_count = 0

for evt in test_events:
    event_id = evt.get("id")
    title = evt.get("title", "")[:50]
    
    try:
        calendar.delete_event(event_id)
        print(f"  ✓ Deleted: {title}")
        deleted_count += 1
    except Exception as e:
        print(f"  ✗ Failed to delete {title}: {e}")

print(f"\n✅ Successfully deleted {deleted_count}/{len(test_events)} test events")

# Verify
remaining = calendar.list_upcoming_events(max_results=50)
print(f"\nRemaining events: {len(remaining)} (was {len(all_events)})")
