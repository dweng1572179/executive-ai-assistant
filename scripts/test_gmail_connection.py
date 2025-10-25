#!/usr/bin/env python3
"""
Test Gmail API Connection

This script tests if your Gmail API credentials are working correctly.
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from dotenv import load_dotenv
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)


def test_gmail_connection():
    """Test Gmail API connection."""
    print("=" * 70)
    print("Testing Gmail API Connection")
    print("=" * 70)
    print()

    # Load environment variables
    env_path = project_root / "config" / ".env"
    if not env_path.exists():
        print("❌ Error: config/.env file not found!")
        return False

    load_dotenv(env_path)
    print("✓ Loaded environment variables from config/.env")

    # Get credentials from environment
    client_id = os.getenv('GMAIL_CLIENT_ID')
    client_secret = os.getenv('GMAIL_CLIENT_SECRET')
    refresh_token = os.getenv('GMAIL_REFRESH_TOKEN')

    if not all([client_id, client_secret, refresh_token]):
        print("❌ Error: Missing Gmail credentials in .env file!")
        print(f"   CLIENT_ID: {'✓' if client_id else '✗'}")
        print(f"   CLIENT_SECRET: {'✓' if client_secret else '✗'}")
        print(f"   REFRESH_TOKEN: {'✓' if refresh_token else '✗'}")
        return False

    print("✓ Found Gmail credentials in .env")
    print()

    try:
        # Create credentials object
        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri='https://oauth2.googleapis.com/token',
            client_id=client_id,
            client_secret=client_secret,
            scopes=[
                'https://www.googleapis.com/auth/gmail.readonly',
                'https://www.googleapis.com/auth/gmail.send',
                'https://www.googleapis.com/auth/gmail.modify',
            ]
        )

        print("Connecting to Gmail API...")

        # Build the Gmail service
        service = build('gmail', 'v1', credentials=creds)

        print("✓ Successfully connected to Gmail API!")
        print()

        # Get user profile to verify
        print("Fetching your Gmail profile...")
        profile = service.users().getProfile(userId='me').execute()

        print("=" * 70)
        print("✅ SUCCESS! Gmail API is working!")
        print("=" * 70)
        print()
        print(f"Email Address: {profile['emailAddress']}")
        print(f"Total Messages: {profile.get('messagesTotal', 'N/A')}")
        print(f"Total Threads: {profile.get('threadsTotal', 'N/A')}")
        print()

        # Try to fetch a few recent messages
        print("Fetching your 5 most recent emails...")
        results = service.users().messages().list(
            userId='me',
            maxResults=5,
            q=''  # No filter, get all
        ).execute()

        messages = results.get('messages', [])

        if not messages:
            print("No messages found in your inbox.")
        else:
            print(f"✓ Found {len(messages)} recent messages")
            print()
            print("Recent emails:")
            for i, msg in enumerate(messages, 1):
                msg_data = service.users().messages().get(
                    userId='me',
                    id=msg['id'],
                    format='metadata',
                    metadataHeaders=['From', 'Subject', 'Date']
                ).execute()

                headers = {h['name']: h['value'] for h in msg_data['payload']['headers']}

                print(f"\n  {i}. From: {headers.get('From', 'Unknown')}")
                print(f"     Subject: {headers.get('Subject', '(no subject)')}")
                print(f"     Date: {headers.get('Date', 'Unknown')}")

        print()
        print("=" * 70)
        print("🎉 Gmail connection test completed successfully!")
        print("=" * 70)
        return True

    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR: Failed to connect to Gmail API")
        print("=" * 70)
        print(f"Error: {e}")
        print()
        print("Troubleshooting:")
        print("1. Check that Gmail API is enabled in Google Cloud Console")
        print("2. Verify your refresh token is correct")
        print("3. Make sure you granted all required permissions during OAuth")
        print("4. Try regenerating your tokens: python scripts/get_google_tokens.py")
        print()
        return False


if __name__ == '__main__':
    success = test_gmail_connection()
    sys.exit(0 if success else 1)
