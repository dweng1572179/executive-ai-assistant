#!/usr/bin/env python3
"""
Google OAuth Token Generator

This script helps you generate the refresh token needed for Gmail and Calendar access.

Usage:
    1. Download your OAuth credentials JSON from Google Cloud Console
    2. Run: python scripts/get_google_tokens.py
    3. Follow the prompts to authenticate
    4. Copy the tokens to your config/.env file
"""

import json
import sys
from pathlib import Path

# Try to import required libraries
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
except ImportError:
    print("Error: Required packages not installed.")
    print("Please run: pip install google-auth-oauthlib google-auth-httplib2")
    sys.exit(1)

# Define the scopes we need
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.send',
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.settings.basic',  # For signature access
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/calendar.events',
]


def get_credentials_from_json(credentials_file):
    """Load credentials from downloaded JSON file."""
    try:
        with open(credentials_file, 'r') as f:
            creds_data = json.load(f)

        # Extract installed or web credentials
        if 'installed' in creds_data:
            client_config = creds_data['installed']
        elif 'web' in creds_data:
            client_config = creds_data['web']
        else:
            raise ValueError("Invalid credentials file format")

        return {
            'client_id': client_config['client_id'],
            'client_secret': client_config['client_secret'],
            'redirect_uris': client_config.get('redirect_uris', ['http://localhost'])
        }
    except FileNotFoundError:
        print(f"Error: Credentials file '{credentials_file}' not found.")
        print("\nPlease download your OAuth credentials from Google Cloud Console:")
        print("1. Go to https://console.cloud.google.com/apis/credentials")
        print("2. Click on your OAuth 2.0 Client ID")
        print("3. Click 'Download JSON'")
        print("4. Save it as 'credentials.json' in this project directory")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading credentials file: {e}")
        sys.exit(1)


def generate_tokens(credentials_file='credentials.json'):
    """Generate OAuth tokens using the installed app flow."""
    print("=" * 70)
    print("Google OAuth Token Generator for Executive AI Assistant")
    print("=" * 70)
    print()

    # Check if credentials file exists
    if not Path(credentials_file).exists():
        print(f"❌ Credentials file '{credentials_file}' not found!")
        print("\nPlease follow these steps:")
        print("1. Go to https://console.cloud.google.com/apis/credentials")
        print("2. Click on your OAuth 2.0 Client ID (Donna Desktop Client)")
        print("3. Click 'DOWNLOAD JSON' at the top")
        print(f"4. Save it as '{credentials_file}' in the project root")
        print()
        return None

    print(f"✓ Found credentials file: {credentials_file}")
    print()

    try:
        # Create the flow using the client secrets file
        flow = InstalledAppFlow.from_client_secrets_file(
            credentials_file,
            scopes=SCOPES
        )

        print("Starting OAuth flow...")
        print("A browser window will open for you to authorize the app.")
        print()

        # Run the local server flow
        creds = flow.run_local_server(
            port=8080,
            success_message='Authorization successful! You can close this window.',
            open_browser=True
        )

        print()
        print("=" * 70)
        print("✅ SUCCESS! Tokens generated")
        print("=" * 70)
        print()

        # Extract the credentials info
        creds_info = get_credentials_from_json(credentials_file)

        print("Add these to your config/.env file:")
        print()
        print("# Gmail/Google Workspace Configuration")
        print(f"EMAIL_PROVIDER=gmail")
        print(f"GMAIL_CLIENT_ID={creds_info['client_id']}")
        print(f"GMAIL_CLIENT_SECRET={creds_info['client_secret']}")
        print(f"GMAIL_REFRESH_TOKEN={creds.refresh_token}")
        print()
        print("# Google Calendar Configuration")
        print(f"CALENDAR_PROVIDER=google")
        print(f"GOOGLE_CALENDAR_CLIENT_ID={creds_info['client_id']}")
        print(f"GOOGLE_CALENDAR_CLIENT_SECRET={creds_info['client_secret']}")
        print(f"GOOGLE_CALENDAR_REFRESH_TOKEN={creds.refresh_token}")
        print()
        print("=" * 70)

        # Optionally save to a file
        save_choice = input("\nSave these credentials to 'google_tokens.txt'? (y/n): ")
        if save_choice.lower() == 'y':
            with open('google_tokens.txt', 'w') as f:
                f.write("# Gmail/Google Workspace Configuration\n")
                f.write(f"EMAIL_PROVIDER=gmail\n")
                f.write(f"GMAIL_CLIENT_ID={creds_info['client_id']}\n")
                f.write(f"GMAIL_CLIENT_SECRET={creds_info['client_secret']}\n")
                f.write(f"GMAIL_REFRESH_TOKEN={creds.refresh_token}\n")
                f.write("\n# Google Calendar Configuration\n")
                f.write(f"CALENDAR_PROVIDER=google\n")
                f.write(f"GOOGLE_CALENDAR_CLIENT_ID={creds_info['client_id']}\n")
                f.write(f"GOOGLE_CALENDAR_CLIENT_SECRET={creds_info['client_secret']}\n")
                f.write(f"GOOGLE_CALENDAR_REFRESH_TOKEN={creds.refresh_token}\n")

            print(f"\n✓ Saved to google_tokens.txt")
            print("⚠️  Remember to add google_tokens.txt to .gitignore if not already!")

        return creds

    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR during token generation")
        print("=" * 70)
        print(f"Error: {e}")
        print()
        print("Common issues:")
        print("1. Make sure you added your email as a test user in OAuth consent screen")
        print("2. Ensure Gmail API and Calendar API are enabled")
        print("3. Check that you're using Desktop app credentials (not Web application)")
        print()
        return None


def main():
    """Main function."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Generate Google OAuth tokens for Executive AI Assistant'
    )
    parser.add_argument(
        '--credentials',
        default='credentials.json',
        help='Path to OAuth credentials JSON file (default: credentials.json)'
    )

    args = parser.parse_args()

    creds = generate_tokens(args.credentials)

    if creds:
        print("\n✅ All done! Copy the credentials above to your config/.env file")
        print()
    else:
        sys.exit(1)


if __name__ == '__main__':
    main()
