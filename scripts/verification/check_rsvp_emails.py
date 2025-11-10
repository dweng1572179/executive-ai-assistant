#!/usr/bin/env python3
"""
Check if any emails contain RSVP/meeting invitation content
"""

import requests
import json

BASE_URL = "http://localhost:5002"

# Create session
response = requests.post(
    f"{BASE_URL}/api/auth/session",
    json={"gmail_email": "user@executive-ai.com"}
)
token = response.json()["token"]

# Fetch all emails
headers = {"Authorization": f"Bearer {token}"}
response = requests.get(
    f"{BASE_URL}/api/emails?max_results=50",
    headers=headers
)

emails = response.json()["emails"]

print(f"Total emails: {len(emails)}\n")
print("=" * 80)

rsvp_keywords = ["meeting", "invite", "invitation", "calendar", "schedule", "rsvp", "event", "conference", "zoom", "teams", "webinar"]

for i, email in enumerate(emails, 1):
    subject = email.get("subject", "").lower()
    body = email.get("body", "").lower()

    # Check for RSVP/meeting keywords
    found_keywords = [kw for kw in rsvp_keywords if kw in subject or kw in body]

    if found_keywords:
        print(f"\nEmail {i}: {email['id']}")
        print(f"Subject: {email.get('subject', '')[:80]}")
        print(f"From: {email.get('from_email', '')}")
        print(f"Keywords found: {', '.join(found_keywords)}")

        # Check classification
        classification = email.get("classification", {})
        if classification:
            print(f"Category: {classification.get('category', 'N/A')}")
            print(f"Requires response: {classification.get('requires_response', False)}")

        print("-" * 80)

print(f"\nSearch complete.")
