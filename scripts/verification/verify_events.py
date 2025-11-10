#!/usr/bin/env python3
"""
Verify that calendar events were actually created in Google Calendar
"""
import requests
import json

print("="*70)
print("VERIFYING: Calendar Events in Google Calendar")
print("="*70)

# Auth
response = requests.post('http://localhost:5002/api/auth/session', json={
    'gmail_email': 'user@executive-ai.com'
})
token = response.json().get('token')
print(f"✓ Authenticated\n")

# Load the proof file to get event IDs
with open('artifacts/event_creation_proof.json', 'r') as f:
    proof = json.load(f)

event_ids = proof['events_created']
print(f"Looking for {len(event_ids)} events...\n")

# Verify each event exists by fetching from calendar
headers = {'Authorization': f'Bearer {token}'}
verified = 0

for i, event_id in enumerate(event_ids, 1):
    print(f"{i}. Verifying event: {event_id}")

    # Try to fetch this specific event
    response = requests.get(
        f'http://localhost:5002/api/calendar/events/{event_id}',
        headers=headers
    )

    if response.status_code == 200:
        event = response.json()
        print(f"   ✓ Event EXISTS in calendar")
        print(f"   Title: {event.get('title', 'N/A')}")
        print(f"   Time: {event.get('start', 'N/A')}")
        if 'hangoutLink' in event or 'meet_link' in event:
            print(f"   ✓ Has Google Meet link")
        verified += 1
    else:
        print(f"   ✗ Event NOT FOUND (status: {response.status_code})")
    print()

print("="*70)
if verified == len(event_ids):
    print(f"✅ ALL {verified} EVENTS VERIFIED IN GOOGLE CALENDAR")
else:
    print(f"⚠️  Only {verified}/{len(event_ids)} events verified")
print("="*70)
