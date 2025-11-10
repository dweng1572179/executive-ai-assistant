#!/usr/bin/env python3
"""
Generate Shadow Replay Mailbox

Samples 50 emails from user's Gmail inbox and creates anonymized test dataset.
Requires user permission to access Gmail.

Usage:
    python generate_shadow_mailbox.py

FIX-ID: FIX-20251101-shadow-mailbox-script
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables from config/.env
env_path = project_root / 'config' / '.env'
load_dotenv(env_path)

from src.adapters.email_adapter import GmailAdapter
from src.mcps.gmail_mcp_wrapper import GmailMCPWrapper
from src.test_infrastructure.shadow_mailbox_generator import ShadowMailboxGenerator


def main():
    print("=" * 60)
    print("SHADOW MAILBOX GENERATOR")
    print("=" * 60)
    print()

    print("⚠️  This script will access your Gmail inbox to sample emails.")
    print("   All emails will be anonymized (names, emails, amounts redacted).")
    print()

    # Ask for confirmation
    response = input("Proceed with Gmail access? (yes/no): ").strip().lower()

    if response != 'yes':
        print("Cancelled by user.")
        sys.exit(0)

    print("\nInitializing Gmail adapter...")

    try:
        # Get credentials from environment
        client_id = os.getenv('GMAIL_CLIENT_ID')
        client_secret = os.getenv('GMAIL_CLIENT_SECRET')
        refresh_token = os.getenv('GMAIL_REFRESH_TOKEN')

        if not all([client_id, client_secret, refresh_token]):
            raise ValueError("Missing Gmail credentials in config/.env. Please ensure GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, and GMAIL_REFRESH_TOKEN are set.")

        # Initialize Gmail MCP Wrapper (inherits from GmailAdapter)
        gmail_wrapper = GmailMCPWrapper(
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=refresh_token
        )

        # Connect to Gmail
        print("Connecting to Gmail...")
        gmail_wrapper.connect()
        print("✓ Connected to Gmail\n")

        # Create shadow mailbox generator
        generator = ShadowMailboxGenerator(gmail_wrapper)

        # Generate shadow mailbox
        print("\nGenerating shadow mailbox...")
        shadow_mailbox = generator.generate_shadow_mailbox(
            target_distribution={
                'urgent': 20,
                'scheduling': 15,
                'rsvp_needed': 10,
                'long_thread': 5
            },
            max_emails_to_scan=200,  # Scan up to 200 emails to find target distribution
            output_path=str(project_root / 'artifacts' / 'shadow_mailbox.json')
        )

        print("\n" + "=" * 60)
        print("✓ SHADOW MAILBOX GENERATED SUCCESSFULLY")
        print("=" * 60)
        print(f"\nFile: artifacts/shadow_mailbox.json")
        print(f"Total emails: {shadow_mailbox['total_emails']}")
        print(f"\nIntent distribution:")
        for intent, count in shadow_mailbox['distribution'].items():
            print(f"  {intent}: {count}")

        print("\nNext steps:")
        print("1. Review artifacts/shadow_mailbox.json")
        print("2. Build G1 test harness (Phase 3.2)")
        print("3. Build G3 test harness (Phase 3.3)")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
