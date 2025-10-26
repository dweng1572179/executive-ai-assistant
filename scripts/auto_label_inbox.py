#!/usr/bin/env python3
"""
Auto-Label Inbox - Automatically label emails by category

This script connects to Gmail, categorizes unread emails,
and applies appropriate labels to organize your inbox.
"""

import os
import sys
import time
from pathlib import Path
from collections import defaultdict
from datetime import datetime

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


def auto_label_emails(gmail, rules_engine, archive_spam=False, dry_run=False):
    """
    Fetch unread emails and apply labels based on categories.

    Args:
        gmail: GmailAdapter instance
        rules_engine: RulesEngine instance
        archive_spam: If True, automatically archive spam emails
        dry_run: If True, show what would happen without making changes

    Returns:
        dict: Statistics about labeled emails
    """
    print(f"Fetching unread emails...")
    emails = gmail.get_unread_emails(limit=50)

    if not emails:
        print("✓ No unread emails to process")
        return {'total': 0, 'labeled': 0, 'archived': 0}

    print(f"Found {len(emails)} unread emails")
    print()

    # Categorize emails
    categorized = defaultdict(list)

    for email in emails:
        category = rules_engine.categorize_email(email)
        categorized[category].append(email)

    # Statistics
    stats = {
        'total': len(emails),
        'labeled': 0,
        'archived': 0,
        'by_category': {}
    }

    # Label mapping (category -> Gmail label name)
    label_mapping = {
        'urgent': 'Donna/Urgent',
        'time_sensitive': 'Donna/Time-Sensitive',
        'approval': 'Donna/Approval-Needed',
        'fyi': 'Donna/FYI',
        'later': 'Donna/Later',
        'spam': 'Donna/Spam'
    }

    # Process each category
    for category, emails_in_category in categorized.items():
        label_name = label_mapping.get(category, f'Donna/{category}')
        count = len(emails_in_category)
        stats['by_category'][category] = count

        print(f"📋 Processing {count} emails in category: {RulesEngine.CATEGORIES[category]}")

        for email in emails_in_category:
            email_id = email['id']
            subject = email['subject'][:60] + "..." if len(email['subject']) > 60 else email['subject']

            if dry_run:
                print(f"   [DRY RUN] Would label: {subject}")
                if category == 'spam' and archive_spam:
                    print(f"   [DRY RUN] Would archive spam")
            else:
                # Apply label
                success = gmail.label_email(email_id, label_name)

                if success:
                    stats['labeled'] += 1
                    print(f"   ✓ Labeled: {subject}")

                    # Archive spam if requested
                    if category == 'spam' and archive_spam:
                        if gmail.archive_email(email_id):
                            stats['archived'] += 1
                            print(f"   📁 Archived spam")
                else:
                    print(f"   ✗ Failed to label: {subject}")

        print()

    return stats


def monitor_inbox(gmail, rules_engine, interval=300, archive_spam=False):
    """
    Continuously monitor inbox and auto-label new emails.

    Args:
        gmail: GmailAdapter instance
        rules_engine: RulesEngine instance
        interval: Check interval in seconds (default: 300 = 5 minutes)
        archive_spam: If True, automatically archive spam
    """
    print("=" * 80)
    print("📧 Starting Inbox Monitor")
    print("=" * 80)
    print(f"Check interval: {interval} seconds ({interval // 60} minutes)")
    print(f"Archive spam: {'Yes' if archive_spam else 'No'}")
    print("Press Ctrl+C to stop")
    print("=" * 80)
    print()

    iteration = 0

    try:
        while True:
            iteration += 1
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            print(f"\n[{timestamp}] Check #{iteration}")
            print("-" * 80)

            try:
                stats = auto_label_emails(
                    gmail,
                    rules_engine,
                    archive_spam=archive_spam,
                    dry_run=False
                )

                print(f"\nSummary:")
                print(f"  Total processed: {stats['total']}")
                print(f"  Labeled: {stats['labeled']}")
                print(f"  Archived: {stats['archived']}")

                if stats['by_category']:
                    print(f"\n  By category:")
                    for category, count in stats['by_category'].items():
                        print(f"    {RulesEngine.CATEGORIES[category]}: {count}")

            except Exception as e:
                print(f"❌ Error during check: {e}")

            # Wait for next check
            print(f"\n⏰ Next check in {interval} seconds...")
            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n\n⚠️  Monitor stopped by user")
        print("=" * 80)


def main():
    """Main function."""
    import argparse

    parser = argparse.ArgumentParser(
        description='Auto-label Gmail inbox using Executive AI Assistant',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Label all unread emails (dry run to preview)
  python scripts/auto_label_inbox.py --dry-run

  # Actually label emails
  python scripts/auto_label_inbox.py

  # Label and archive spam
  python scripts/auto_label_inbox.py --archive-spam

  # Monitor inbox continuously (check every 5 minutes)
  python scripts/auto_label_inbox.py --monitor

  # Monitor with custom interval (10 minutes)
  python scripts/auto_label_inbox.py --monitor --interval 600
        """
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview what would happen without making changes'
    )

    parser.add_argument(
        '--archive-spam',
        action='store_true',
        help='Automatically archive emails categorized as spam'
    )

    parser.add_argument(
        '--monitor',
        action='store_true',
        help='Continuously monitor inbox for new emails'
    )

    parser.add_argument(
        '--interval',
        type=int,
        default=300,
        help='Check interval in seconds for monitor mode (default: 300 = 5 minutes)'
    )

    args = parser.parse_args()

    print("=" * 80)
    print("Executive AI Assistant - Auto-Label Inbox")
    print("=" * 80)
    print()

    # Load config
    config = load_config()
    if not config:
        return 1

    print("✓ Loaded configuration")

    # Initialize Gmail adapter
    print("Connecting to Gmail...")
    gmail = GmailAdapter(
        client_id=config['gmail_client_id'],
        client_secret=config['gmail_client_secret'],
        refresh_token=config['gmail_refresh_token']
    )

    if not gmail.connect():
        print("❌ Failed to connect to Gmail")
        return 1

    print()

    # Initialize rules engine
    rules_config = {
        'high_priority_domains': config['high_priority_domains'],
        'urgent_deadline_threshold': config['urgent_deadline_threshold'],
        'notify_for': config['notify_for'],
        'trusted_contacts': []
    }
    rules_engine = RulesEngine(rules_config)

    if args.dry_run:
        print("🔍 DRY RUN MODE - No changes will be made")
        print()

    try:
        if args.monitor:
            # Continuous monitoring mode
            monitor_inbox(
                gmail,
                rules_engine,
                interval=args.interval,
                archive_spam=args.archive_spam
            )
        else:
            # One-time labeling
            stats = auto_label_emails(
                gmail,
                rules_engine,
                archive_spam=args.archive_spam,
                dry_run=args.dry_run
            )

            # Print summary
            print("=" * 80)
            print("Summary")
            print("=" * 80)
            print(f"Total emails processed: {stats['total']}")
            print(f"Successfully labeled: {stats['labeled']}")

            if args.archive_spam:
                print(f"Archived spam: {stats['archived']}")

            if stats['by_category']:
                print()
                print("By category:")
                for category, count in stats['by_category'].items():
                    label = label_mapping.get(category, category)
                    print(f"  {RulesEngine.CATEGORIES[category]}: {count} → {label}")

            print()

            if args.dry_run:
                print("💡 This was a dry run. Run without --dry-run to apply labels.")
            else:
                print("✅ Auto-labeling complete!")
                print()
                print("Check your Gmail inbox - emails are now organized with labels!")

            print("=" * 80)

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        return 0
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


# Label mapping for reference
label_mapping = {
    'urgent': 'Donna/Urgent',
    'time_sensitive': 'Donna/Time-Sensitive',
    'approval': 'Donna/Approval-Needed',
    'fyi': 'Donna/FYI',
    'later': 'Donna/Later',
    'spam': 'Donna/Spam'
}


if __name__ == '__main__':
    sys.exit(main())
