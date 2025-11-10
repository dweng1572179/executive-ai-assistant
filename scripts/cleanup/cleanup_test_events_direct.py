#!/usr/bin/env python3
"""Clean up all test events from Google Calendar using direct API"""
import os
import requests
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Load environment variables
load_dotenv('config/.env')

BASE_URL = "http://localhost:5002"

# Step 1: Fetch events via API to identify test events
print("Fetching calendar events...")
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])
print(f"Total events: {len(events)}\n")

# Step 2: Identify test events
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
    exit(0)

# Step 3: Delete using Google Calendar API directly
print(f"⚠️  Deleting {len(test_events)} test events...\n")
try:
    # Build credentials
    client_id = os.getenv('GOOGLE_CALENDAR_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET')
    refresh_token = os.getenv('GMAIL_REFRESH_TOKEN')

    if not all([client_id, client_secret, refresh_token]):
        raise ValueError("Missing calendar credentials in environment")

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )

    # Build Calendar API service
    service = build('calendar', 'v3', credentials=creds)
    deleted = 0

    for evt in test_events:
        try:
            service.events().delete(
                calendarId='primary',
                eventId=evt["id"]
            ).execute()
            print(f"  ✓ Deleted: {evt['title'][:60]}")
            deleted += 1
        except Exception as e:
            print(f"  ✗ Failed: {evt['title'][:60]} - {e}")

    print(f"\n✅ Successfully deleted {deleted}/{len(test_events)} test events")
    print("\nRefresh the dashboard to see the updated calendar.")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
