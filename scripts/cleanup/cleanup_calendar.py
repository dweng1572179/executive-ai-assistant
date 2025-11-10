#!/usr/bin/env python3
"""Cleanup calendar test events using Google Calendar API directly"""
import sys
import os
import json
from pathlib import Path

# Import Google Calendar library
try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
except ImportError:
    print("Installing google-api-python-client...")
    os.system("pip install -q google-api-python-client google-auth")
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

# Load credentials
config_dir = Path("config")
token_file = config_dir / "calendar_token.json"

if not token_file.exists():
    print(f"Error: {token_file} not found")
    sys.exit(1)

with open(token_file) as f:
    token_data = json.load(f)

creds = Credentials(
    token=token_data.get("token"),
    refresh_token=token_data.get("refresh_token"),
    token_uri="https://oauth2.googleapis.com/token",
    client_id=token_data.get("client_id"),
    client_secret=token_data.get("client_secret")
)

# Build calendar service
service = build('calendar', 'v3', credentials=creds)

# List all events
print("Fetching events...")
events_result = service.events().list(
    calendarId='primary',
    maxResults=50,
    singleEvents=True,
    orderBy='startTime'
).execute()

events = events_result.get('items', [])
print(f"Found {len(events)} events\n")

# Delete all events (they're all test events from G7)
print(f"Deleting all {len(events)} test events...\n")
deleted = 0

for event in events:
    event_id = event['id']
    title = event.get('summary', 'No title')
    
    try:
        service.events().delete(calendarId='primary', eventId=event_id).execute()
        print(f"  ✓ Deleted: {title[:60]}")
        deleted += 1
    except Exception as e:
        print(f"  ✗ Failed: {title[:60]} - {e}")

print(f"\n✅ Deleted {deleted}/{len(events)} events")

# Verify
remaining_result = service.events().list(
    calendarId='primary',
    maxResults=10
).execute()
remaining = remaining_result.get('items', [])
print(f"Remaining events: {len(remaining)}")
