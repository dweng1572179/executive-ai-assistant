#!/usr/bin/env python3
"""Quick script to inspect email structure"""

import requests
import json

BASE_URL = "http://localhost:5002"

# Create session
response = requests.post(
    f"{BASE_URL}/api/auth/session",
    json={"gmail_email": "user@executive-ai.com"}
)
token = response.json()["token"]

# Fetch one email
headers = {"Authorization": f"Bearer {token}"}
response = requests.get(
    f"{BASE_URL}/api/emails?max_results=1",
    headers=headers
)

emails = response.json()["emails"]
if emails:
    email = emails[0]
    print(json.dumps(email, indent=2))
else:
    print("No emails found")
