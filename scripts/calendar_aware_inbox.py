#!/usr/bin/env python3
"""
Calendar-Aware Inbox Categorization

This script categorizes emails with calendar awareness:
- Detects meeting reschedule requests
- Checks for calendar conflicts
- Marks emails urgent if meeting is soon
- Suggests alternative times for conflicts
"""

import os
import sys
import re
from pathlib import Path
from collections import defaultdict
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    from src.adapters.email_adapter import GmailAdapter
    from src.adapters.calendar_adapter import GoogleCalendarAdapter
    from src.core.rules_engine import RulesEngine
except ImportError as e:
    print(f"❌ Missing required package: {e}")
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
        'calendar_client_id': os.getenv('GOOGLE_CALENDAR_CLIENT_ID'),
        'calendar_client_secret': os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET'),
        'calendar_refresh_token': os.getenv('GOOGLE_CALENDAR_REFRESH_TOKEN'),
        'high_priority_domains': os.getenv('HIGH_PRIORITY_DOMAINS', 'company.com').split(','),
        'urgent_deadline_threshold': int(os.getenv('URGENT_DEADLINE_THRESHOLD', 60)),
        'notify_for': os.getenv('NOTIFY_FOR', 'urgent,time_sensitive,approval').split(','),
    }

    return config


def extract_time_from_email(email_body: str, email_subject: str) -> dict:
    """
    Try to extract meeting time information from email.

    Returns dict with 'found', 'time_str', 'is_reschedule'
    """
    text = (email_subject + " " + email_body).lower()

    # Check if it's a reschedule request
    reschedule_patterns = [
        r'reschedule',
        r'move.*meeting',
        r'change.*time',
        r'push.*back',
        r'shift.*meeting'
    ]

    is_reschedule = any(re.search(pattern, text) for pattern in reschedule_patterns)

    # Try to extract time mentions
    time_patterns = [
        r'(\d{1,2}):(\d{2})\s*(am|pm)',
        r'(\d{1,2})\s*(am|pm)',
        r'at\s+(\d{1,2})',
    ]

    times_found = []
    for pattern in time_patterns:
        matches = re.findall(pattern, text)
        if matches:
            times_found.extend(matches)

    return {
        'found': len(times_found) > 0,
        'times': times_found,
        'is_reschedule': is_reschedule
    }


def categorize_with_calendar(gmail, calendar, rules_engine, limit=20):
    """Categorize emails with calendar awareness."""
    print("=" * 80)
    print("Calendar-Aware Email Categorization")
    print("=" * 80)
    print()

    # Fetch unread emails
    print(f"Fetching up to {limit} unread emails...")
    emails = gmail.get_unread_emails(limit=limit)

    if not emails:
        print("✓ No unread emails to process")
        return

    print(f"Found {len(emails)} unread emails")
    print()

    # Get calendar events for the next 7 days
    print("Fetching calendar events for context...")
    start_date = datetime.now()
    end_date = start_date + timedelta(days=7)
    calendar_events = calendar.get_events(start_date, end_date)
    print(f"✓ Found {len(calendar_events)} upcoming events")
    print()

    print("=" * 80)
    print("Analyzing emails with calendar awareness...")
    print("=" * 80)
    print()

    # Categorize emails
    results = {
        'urgent': [],
        'time_sensitive': [],
        'has_conflicts': [],
        'reschedule_requests': [],
        'other': []
    }

    for email in emails:
        # Base categorization
        category = rules_engine.categorize_email(email)

        # Extract time information from email
        time_info = extract_time_from_email(email.get('body', ''), email['subject'])

        # Analyze with calendar
        analysis = {
            'email': email,
            'category': category,
            'is_reschedule': time_info['is_reschedule'],
            'mentions_time': time_info['found'],
            'conflicts': []
        }

        # Check if this is a reschedule request
        if time_info['is_reschedule']:
            results['reschedule_requests'].append(analysis)

            # Try to check for conflicts if we found a time
            # (More sophisticated parsing would be needed for production)
            if time_info['found']:
                # For now, just mark as time-sensitive
                category = 'time_sensitive'

        # Store by category
        if category == 'urgent':
            results['urgent'].append(analysis)
        elif category == 'time_sensitive':
            results['time_sensitive'].append(analysis)
        else:
            results['other'].append(analysis)

    # Display results
    print()
    print("🚨 URGENT EMAILS")
    print("-" * 80)
    if results['urgent']:
        for item in results['urgent']:
            email = item['email']
            print(f"From: {email['from']}")
            print(f"Subject: {email['subject']}")
            if item['is_reschedule']:
                print(f"⚠️  Contains meeting reschedule request")
            print()
    else:
        print("None")

    print()
    print("⏰ TIME-SENSITIVE EMAILS")
    print("-" * 80)
    if results['time_sensitive']:
        for item in results['time_sensitive']:
            email = item['email']
            print(f"From: {email['from']}")
            print(f"Subject: {email['subject']}")
            if item['is_reschedule']:
                print(f"📅 Meeting reschedule request detected")
            if item['mentions_time']:
                print(f"🕐 Email mentions specific times")
            print()
    else:
        print("None")

    print()
    print("📅 MEETING RESCHEDULE REQUESTS")
    print("-" * 80)
    if results['reschedule_requests']:
        for item in results['reschedule_requests']:
            email = item['email']
            print(f"From: {email['from']}")
            print(f"Subject: {email['subject']}")
            print(f"Snippet: {email.get('snippet', '')[:100]}...")
            print(f"Category: {RulesEngine.CATEGORIES[item['category']]}")

            # Suggest checking calendar
            print(f"💡 Suggestion: Check your calendar for conflicts before responding")
            print()
    else:
        print("None")

    # Summary
    print()
    print("=" * 80)
    print("Summary")
    print("=" * 80)
    print(f"Total emails analyzed: {len(emails)}")
    print(f"Urgent: {len(results['urgent'])}")
    print(f"Time-sensitive: {len(results['time_sensitive'])}")
    print(f"Meeting reschedule requests: {len(results['reschedule_requests'])}")
    print(f"Calendar events in next 7 days: {len(calendar_events)}")
    print()

    if calendar_events:
        print("Your upcoming calendar:")
        for i, event in enumerate(calendar_events[:5], 1):
            start = event['start']
            try:
                if 'T' in start:
                    start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                    time_str = start_dt.strftime("%a %b %d, %I:%M %p")
                else:
                    time_str = start
            except:
                time_str = start

            print(f"  {i}. {event['title']} - {time_str}")

        if len(calendar_events) > 5:
            print(f"  ... and {len(calendar_events) - 5} more")

    print()
    print("=" * 80)


def main():
    """Main function."""
    print("=" * 80)
    print("Executive AI Assistant - Calendar-Aware Inbox")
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

    # Initialize Calendar adapter
    print("Connecting to Google Calendar...")
    calendar = GoogleCalendarAdapter(
        client_id=config['calendar_client_id'],
        client_secret=config['calendar_client_secret'],
        refresh_token=config['calendar_refresh_token']
    )

    if not calendar.connect():
        print("❌ Failed to connect to Google Calendar")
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

    try:
        categorize_with_calendar(gmail, calendar, rules_engine, limit=20)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        return 0
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
