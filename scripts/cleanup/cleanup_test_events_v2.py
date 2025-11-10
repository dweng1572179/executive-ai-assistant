#!/usr/bin/env python3
"""
Clean up test events from Google Calendar
Version 2 - More aggressive pattern matching
"""
import requests
import sys

BASE_URL = "http://localhost:5002"

# Get auth token
print("Getting auth token...")
resp = requests.post(f"{BASE_URL}/api/auth/session", json={"gmail_email": "user@executive-ai.com"})
if resp.status_code != 200:
    print(f"Error: {resp.text}")
    sys.exit(1)

token = resp.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Get all events
print("Fetching calendar events...")
events_resp = requests.get(f"{BASE_URL}/api/calendar/events", headers=headers)
if events_resp.status_code != 200:
    print(f"Error: {events_resp.text}")
    sys.exit(1)

events = events_resp.json().get("events", [])
print(f"Found {len(events)} total events\n")

# Identify test events by patterns
test_patterns = [
    "g5 verification",
    "drop table",
    "script",
    "xss",
    "sql injection",
    "'; drop",
    "&#",  # HTML entities (from XSS escaping)
    "&lt;",  # HTML escaping
    "&amp;",  # HTML escaping
    "&quot;",  # HTML escaping
]

# Also check for emoji spam (100+ emojis)
test_event_ids = []
for evt in events:
    title = evt.get("summary", "")
    event_id = evt.get("id", "")

    # Check patterns
    is_test = any(pattern.lower() in title.lower() for pattern in test_patterns)

    # Check for emoji spam (100+ emoji chars)
    emoji_count = sum(1 for c in title if ord(c) > 0x1F300)
    if emoji_count > 50:
        is_test = True

    if is_test:
        test_event_ids.append({
            "id": event_id,
            "title": title[:100],
        })

print(f"Found {len(test_event_ids)} test events to delete:\n")
for evt in test_event_ids:
    print(f"  - {evt['title']}")
    print(f"    ID: {evt['id']}")

if not test_event_ids:
    print("\nNo test events found! Calendar is clean.")
    sys.exit(0)

# Confirm deletion
print(f"\n⚠️  About to delete {len(test_event_ids)} test events")
confirmation = input("Continue? (yes/no): ")

if confirmation.lower() != "yes":
    print("Aborted.")
    sys.exit(0)

# Delete events via API
print(f"\nDeleting {len(test_event_ids)} test events...")
deleted_count = 0
failed_count = 0

for evt in test_event_ids:
    event_id = evt["id"]
    title = evt["title"][:60]

    try:
        # Use the DELETE endpoint
        delete_resp = requests.delete(
            f"{BASE_URL}/api/calendar/event/{event_id}",
            headers=headers
        )

        if delete_resp.status_code == 200:
            print(f"  ✓ Deleted: {title}")
            deleted_count += 1
        else:
            print(f"  ✗ Failed: {title} (HTTP {delete_resp.status_code})")
            failed_count += 1
    except Exception as e:
        print(f"  ✗ Error deleting {title}: {e}")
        failed_count += 1

print(f"\n✅ Deleted {deleted_count}/{len(test_event_ids)} test events")
if failed_count > 0:
    print(f"⚠️  Failed to delete {failed_count} events")

print("\nDone!")
