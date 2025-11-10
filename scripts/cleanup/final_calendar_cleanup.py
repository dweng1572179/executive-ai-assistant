#!/usr/bin/env python3
"""Final calendar cleanup"""
import sys
import os
import json

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
except ImportError:
    os.system("pip install -q google-api-python-client google-auth 2>/dev/null")
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

# Load root credentials.json
with open("credentials.json") as f:
    creds_data = json.load(f)

# Check .env for refresh token
env_vars = {}
with open("config/.env") as f:
    for line in f:
        if "=" in line and not line.strip().startswith("#"):
            key, val = line.strip().split("=", 1)
            env_vars[key] = val.strip('"').strip("'")

refresh_token = env_vars.get("GOOGLE_REFRESH_TOKEN")
client_id = env_vars.get("GOOGLE_CLIENT_ID")
client_secret = env_vars.get("GOOGLE_CLIENT_SECRET")

if not all([refresh_token, client_id, client_secret]):
    print("Error: Missing Google Calendar credentials in config/.env")
    sys.exit(1)

# Build credentials
creds = Credentials(
    token=None,
    refresh_token=refresh_token,
    token_uri="https://oauth2.googleapis.com/token",
    client_id=client_id,
    client_secret=client_secret
)

# Build service
service = build('calendar', 'v3', credentials=creds)

# List events
events_result = service.events().list(
    calendarId='primary',
    maxResults=50
).execute()

events = events_result.get('items', [])
print(f"Found {len(events)} events to delete\n")

# Delete all
deleted = 0
for event in events:
    event_id = event['id']
    title = event.get('summary', 'No title')
    
    try:
        service.events().delete(calendarId='primary', eventId=event_id).execute()
        print(f"  ✓ {title[:50]}")
        deleted += 1
    except Exception as e:
        print(f"  ✗ {title[:50]}: {e}")

print(f"\n✅ Deleted {deleted}/{len(events)} test events")
