#!/usr/bin/env python3
import requests
import json

# Auth
r = requests.post('http://localhost:5002/api/auth/session', json={'gmail_email': 'user@executive-ai.com'})
token = r.json()['token']

# Get emails
r = requests.get('http://localhost:5002/api/emails?max_results=20', headers={'Authorization': f'Bearer {token}'})
emails = r.json()

# Debug: check response type
if isinstance(emails, dict):
    print(f"Response keys: {emails.keys()}")
    emails = emails.get('emails', [])
elif isinstance(emails, str):
    print(f"Got string response: {emails[:200]}")
    exit(1)

# Find Ben Fan email
for email in emails:
    if 'Ben Fan' in email.get('from_name', '') or 'Ben Fan' in email.get('from', ''):
        print("="*70)
        print("BEN FAN EMAIL:")
        print("="*70)
        print(f"From: {email.get('from_name')} <{email.get('from_email')}>")
        print(f"Subject: {email.get('subject')}")
        print(f"\nBody:\n{email.get('body', email.get('snippet'))}")
        print("="*70)

        # Try to generate draft
        print("\nGenerating draft...")
        r = requests.post('http://localhost:5002/api/draft',
                         json={'email': email},
                         headers={'Authorization': f'Bearer {token}'})

        if r.status_code == 200:
            draft = r.json()
            print(f"\nIntents: {draft.get('intents')}")
            print(f"Meeting Proposals: {len(draft.get('meeting_proposals') or [])}")
            if draft.get('meeting_proposals'):
                for i, prop in enumerate(draft['meeting_proposals'], 1):
                    print(f"\n  Proposal {i}:")
                    print(f"    Time: {prop.get('time_slot')}")
                    print(f"    Meet Link: {prop.get('meet_link')}")
        break
