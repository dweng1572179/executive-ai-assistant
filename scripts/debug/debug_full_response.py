#!/usr/bin/env python3
import requests
import json

BASE_URL = "http://localhost:5002"

# Get auth token
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Get events
events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
data = events_resp.json()

print("Response keys:", list(data.keys()))
print(f"Event count: {data.get('count')}")
print("\nFirst event (full):")
if data.get("events"):
    print(json.dumps(data["events"][0], indent=2, default=str))
