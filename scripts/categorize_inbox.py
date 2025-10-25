#!/usr/bin/env python3
"""
Categorize Inbox - Fetch and categorize real emails

This script connects to your Gmail, fetches unread emails,
and categorizes them using the rules engine.
"""

import os
import sys
from pathlib import Path
from collections import defaultdict

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    from src.adapters.email_adapter import GmailAdapter
    from src.core.rules_engine import RulesEngine
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)


def load_config():
    """Load configuration from .env file."""
    env_path = project_root / "config" / ".env"
    if not env_path.exists():
        print("❌ Error: config/.env file not found!")
        return None

    load_dotenv(env_path)

    config = {
        'gmail_client_id': os.getenv('GMAIL_CLIENT_ID'),
        'gmail_client_secret': os.getenv('GMAIL_CLIENT_SECRET'),
        'gmail_refresh_token': os.getenv('GMAIL_REFRESH_TOKEN'),
        'high_priority_domains': os.getenv('HIGH_PRIORITY_DOMAINS', 'company.com').split(','),
        'urgent_deadline_threshold': int(os.getenv('URGENT_DEADLINE_THRESHOLD', 60)),
        'notify_for': os.getenv('NOTIFY_FOR', 'urgent,time_sensitive,approval').split(','),
    }

    # Validate
    if not all([config['gmail_client_id'], config['gmail_client_secret'], config['gmail_refresh_token']]):
        print("❌ Error: Missing Gmail credentials in .env file!")
        return None

    return config


def categorize_inbox(limit=20):
    """Fetch and categorize emails from inbox."""
    print("=" * 80)
    print("Executive AI Assistant - Email Categorization")
    print("=" * 80)
    print()

    # Load config
    config = load_config()
    if not config:
        return

    print("✓ Loaded configuration")
    print()

    # Initialize Gmail adapter
    print("Connecting to Gmail...")
    gmail = GmailAdapter(
        client_id=config['gmail_client_id'],
        client_secret=config['gmail_client_secret'],
        refresh_token=config['gmail_refresh_token']
    )

    if not gmail.connect():
        print("❌ Failed to connect to Gmail")
        return

    print()

    # Initialize rules engine
    rules_config = {
        'high_priority_domains': config['high_priority_domains'],
        'urgent_deadline_threshold': config['urgent_deadline_threshold'],
        'notify_for': config['notify_for'],
        'trusted_contacts': []
    }
    rules_engine = RulesEngine(rules_config)

    print(f"Fetching up to {limit} unread emails...")
    emails = gmail.get_unread_emails(limit=limit)

    if not emails:
        print()
        print("=" * 80)
        print("✓ No unread emails found - your inbox is clean!")
        print("=" * 80)
        return

    print()
    print("=" * 80)
    print(f"Categorizing {len(emails)} unread emails...")
    print("=" * 80)
    print()

    # Categorize each email
    categorized = defaultdict(list)

    for email in emails:
        category = rules_engine.categorize_email(email)
        should_notify = rules_engine.should_notify(email, category)

        categorized[category].append({
            'email': email,
            'should_notify': should_notify
        })

    # Display results by category
    category_order = ['urgent', 'time_sensitive', 'approval', 'fyi', 'later', 'spam']

    for category_key in category_order:
        if category_key not in categorized:
            continue

        category_name = RulesEngine.CATEGORIES[category_key]
        items = categorized[category_key]

        # Category header with emoji
        emoji_map = {
            'urgent': '🚨',
            'time_sensitive': '⏰',
            'approval': '✅',
            'fyi': 'ℹ️',
            'later': '📅',
            'spam': '🗑️'
        }

        print()
        print(f"{emoji_map.get(category_key, '📧')} {category_name.upper()} ({len(items)} emails)")
        print("-" * 80)

        for i, item in enumerate(items, 1):
            email = item['email']
            notify = item['should_notify']

            # Extract sender name
            from_addr = email['from']
            if '<' in from_addr:
                sender = from_addr.split('<')[0].strip().strip('"')
            else:
                sender = from_addr

            # Truncate long subjects
            subject = email['subject']
            if len(subject) > 60:
                subject = subject[:60] + "..."

            # Notify indicator
            notify_icon = "🔔" if notify else "  "

            print(f"{notify_icon} {i}. From: {sender}")
            print(f"     Subject: {subject}")

            # Show snippet for urgent/time-sensitive
            if category_key in ['urgent', 'time_sensitive']:
                snippet = email.get('snippet', '')
                if snippet and len(snippet) > 100:
                    snippet = snippet[:100] + "..."
                if snippet:
                    print(f"     Preview: {snippet}")

            print()

    # Summary
    print()
    print("=" * 80)
    print("Summary")
    print("=" * 80)

    total_notify = sum(
        1 for items in categorized.values()
        for item in items
        if item['should_notify']
    )

    print(f"Total emails: {len(emails)}")
    print(f"Require notification: {total_notify}")
    print()

    for category_key in category_order:
        if category_key in categorized:
            count = len(categorized[category_key])
            category_name = RulesEngine.CATEGORIES[category_key]
            print(f"  {category_name}: {count}")

    print()
    print("=" * 80)
    print()
    print("💡 Tip: Emails marked with 🔔 would trigger a notification")
    print()


def main():
    """Main function."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Categorize your Gmail inbox using the Executive AI Assistant'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=20,
        help='Maximum number of emails to fetch (default: 20)'
    )

    args = parser.parse_args()

    try:
        categorize_inbox(limit=args.limit)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
