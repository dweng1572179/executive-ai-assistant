#!/usr/bin/env python3
"""Clean up all test events from Google Calendar"""
import sys
import os
sys.path.insert(0, 'src')

import requests
from dotenv import load_dotenv
from adapters.calendar_adapter import GoogleCalendarAdapter

# Load environment variables
load_dotenv('config/.env')

BASE_URL = "http://localhost:5002"

# Get auth token and fetch events via API
print("Fetching calendar events...")
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])
print(f"Total events: {len(events)}\n")

# Identify test events
test_patterns = [
    "g5 verification",
    "drop table",
    "script",
    "xss",
    "&#",
    "&lt;",
    "&amp;",
    "&quot;",
]

test_events = []
for evt in events:
    title = evt.get("title", "")
    event_id = evt.get("id", "")

    # Check patterns
    is_test = any(p.lower() in title.lower() for p in test_patterns)

    # Check emoji spam (50+ emojis)
    emoji_count = sum(1 for c in title if ord(c) > 0x1F300)
    if emoji_count > 50:
        is_test = True

    if is_test:
        test_events.append({"id": event_id, "title": title[:80]})

print(f"Found {len(test_events)} test events to delete\n")

if not test_events:
    print("✅ No test events found! Calendar is clean.")
    sys.exit(0)

# Delete using calendar adapter with credentials
print(f"⚠️  Deleting {len(test_events)} test events...\n")
try:
    # Get credentials from environment
    client_id = os.getenv('GOOGLE_CALENDAR_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET')
    refresh_token = os.getenv('GMAIL_REFRESH_TOKEN')

    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("Missing calendar credentials in environment")

    gcal = GoogleCalendarAdapter(
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token
    )
    deleted = 0

    for evt in test_events:
        try:
            gcal.delete_event(evt["id"])
            print(f"  ✓ Deleted: {evt['title'][:60]}")
            deleted += 1
        except Exception as e:
            print(f"  ✗ Failed: {evt['title'][:60]} - {e}")

    print(f"\n✅ Successfully deleted {deleted}/{len(test_events)} test events")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
