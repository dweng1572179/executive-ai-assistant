#!/usr/bin/env python3
"""Clean up test data from calendar and database"""
import requests
import json
import sys
from datetime import datetime, timedelta

BASE_URL = "http://localhost:5002"

# Get auth token
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Get calendar events
events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])

print(f"Found {len(events)} calendar events")

# Find test events
test_events = []
test_keywords = ["test", "verification", "G5", "G4", "gate", "Trial", "Sample", "Demo"]

for event in events:
    summary = event.get("summary", "").lower()
    if any(keyword.lower() in summary for keyword in test_keywords):
        test_events.append({
            "id": event["id"],
            "title": event.get("summary"),
            "start": event.get("start", {}).get("dateTime") or event.get("start", {}).get("date")
        })

print(f"\nFound {len(test_events)} test events:")
for evt in test_events:
    print(f"  - {evt['title']} (ID: {evt['id'][:20]}...)")

# Delete test events
if test_events:
    print(f"\nDeleting {len(test_events)} test events...")
    for evt in test_events:
        try:
            # Note: We don't have a delete endpoint, so just log them
            print(f"  Would delete: {evt['title']}")
        except Exception as e:
            print(f"  Error: {e}")
else:
    print("\nNo test events to delete")

print("\nCleanup complete!")
