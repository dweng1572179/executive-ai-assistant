#!/usr/bin/env python3
import requests
import json

BASE_URL = "http://localhost:5002"
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])

print(f"Total events: {len(events)}\n")
print("First event structure:")
if events:
    print(json.dumps(events[0], indent=2, default=str))
