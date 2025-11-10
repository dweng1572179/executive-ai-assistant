#!/usr/bin/env python3
import requests

BASE_URL = "http://localhost:5002"

# Get fresh token
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Get calendar events
events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
data = events_resp.json()

count = data.get("count", 0)
events = data.get("events", [])

print(f"Calendar Status:")
print(f"  API count: {count}")
print(f"  Events returned: {len(events)}")
print()

if events:
    print("❌ Calendar still has events:")
    for evt in events:
        title = evt.get("title", "No title")[:80]
        print(f"  - {title}")
else:
    print("✅ Calendar is clean! No test data remaining.")
