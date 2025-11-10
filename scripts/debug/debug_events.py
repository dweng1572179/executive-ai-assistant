#!/usr/bin/env python3
import requests

BASE_URL = "http://localhost:5002"

# Get auth token
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Get events
events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])

print(f"Total events: {len(events)}\n")
print("First 5 event titles:\n")
for i, evt in enumerate(events[:5], 1):
    title = evt.get("summary", "")
    print(f"{i}. {repr(title)}")
    print(f"   Contains 'DROP': {('DROP' in title.upper())}")
    print(f"   Contains 'script': {('script' in title.lower())}")
    print(f"   Contains 'G5': {('G5' in title.upper())}")
    print()
