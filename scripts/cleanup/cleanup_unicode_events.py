#!/usr/bin/env python3
"""Clean up remaining Unicode test events"""
import os
import requests
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

load_dotenv('config/.env')

BASE_URL = "http://localhost:5002"

# Fetch remaining events
print("Fetching calendar events...")
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])
print(f"Total events: {len(events)}\n")

# Identify Unicode test events
# Pattern: "会议 📅 Meeting 🎉 Réunion" (Chinese + emoji + English + emoji + French)
test_events = []
for evt in events:
    title = evt.get("title", "")
    event_id = evt.get("id", "")

    # This is a specific Unicode test pattern
    if "会议" in title and "Meeting" in title and "Réunion" in title:
        test_events.append({"id": event_id, "title": title[:80]})

print(f"Found {len(test_events)} Unicode test events:\n")
for evt in test_events:
    print(f"  - {evt['title']}")

if not test_events:
    print("\n✅ No Unicode test events found! Calendar is clean.")
    exit(0)

# Delete
print(f"\n⚠️  Deleting {len(test_events)} Unicode test events...\n")
try:
    client_id = os.getenv('GOOGLE_CALENDAR_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET')
    refresh_token = os.getenv('GMAIL_REFRESH_TOKEN')

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret
    )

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
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
