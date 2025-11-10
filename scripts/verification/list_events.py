#!/usr/bin/env python3
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:5002"
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
events = events_resp.json().get("events", [])

print(f"Total events: {len(events)}\n")
for i, evt in enumerate(events[:15], 1):
    start = evt.get("start", {}).get("dateTime") or evt.get("start", {}).get("date", "N/A")
    print(f"{i}. {evt.get('summary', 'No title')} - {start[:10]}")
