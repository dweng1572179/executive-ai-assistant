#!/usr/bin/env python3
"""Delete test events from Google Calendar"""
import requests
import json
import sys

BASE_URL = "http://localhost:5002"

# Get auth token
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Get all calendar events
events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
if events_resp.status_code != 200:
    print(f"Error fetching events: {events_resp.text}")
    sys.exit(1)

events = events_resp.json().get("events", [])
print(f"Found {len(events)} total calendar events\n")

# Identify test events by title patterns
test_patterns = [
    "g5 verification",
    "drop table",
    "<script>",
    "xss",
    "sql injection",
    "'; drop",
    "🎉🎉🎉",  # Long emoji string
    "会议 📅",  # Unicode test
]

test_events = []
for event in events:
    summary = event.get("summary", "").lower()
    if any(pattern.lower() in summary for pattern in test_patterns):
        test_events.append(event)

print(f"Found {len(test_events)} test events to delete:\n")
for evt in test_events:
    title = evt.get("summary", "No title")
    event_id = evt.get("id", "unknown")
    print(f"  - {title[:80]}")
    print(f"    ID: {event_id}")

if not test_events:
    print("No test events found!")
    sys.exit(0)

# Delete using GCal adapter directly
print(f"\nDeleting {len(test_events)} test events...")
sys.path.insert(0, 'src')
from adapters.gcal_adapter import GCalAdapter

try:
    gcal = GCalAdapter()
    deleted_count = 0
    
    for evt in test_events:
        event_id = evt.get("id")
        title = evt.get("summary", "")[:60]
        
        try:
            gcal.delete_event(event_id)
            print(f"  ✓ Deleted: {title}")
            deleted_count += 1
        except Exception as e:
            print(f"  ✗ Failed to delete {title}: {e}")
    
    print(f"\n✅ Deleted {deleted_count}/{len(test_events)} test events")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
