#!/usr/bin/env python3
"""
Test Google Calendar API Connection

This script tests if your Google Calendar API credentials are working correctly.
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    from src.adapters.calendar_adapter import GoogleCalendarAdapter
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)


def test_calendar_connection():
    """Test Google Calendar API connection."""
    print("=" * 70)
    print("Testing Google Calendar API Connection")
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
    client_id = os.getenv('GOOGLE_CALENDAR_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET')
    refresh_token = os.getenv('GOOGLE_CALENDAR_REFRESH_TOKEN')

    if not all([client_id, client_secret, refresh_token]):
        print("❌ Error: Missing Google Calendar credentials in .env file!")
        print(f"   CLIENT_ID: {'✓' if client_id else '✗'}")
        print(f"   CLIENT_SECRET: {'✓' if client_secret else '✗'}")
        print(f"   REFRESH_TOKEN: {'✓' if refresh_token else '✗'}")
        return False

    print("✓ Found Google Calendar credentials in .env")
    print()

    try:
        # Create calendar adapter
        calendar = GoogleCalendarAdapter(
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=refresh_token
        )

        print("Connecting to Google Calendar API...")
        if not calendar.connect():
            print("❌ Failed to connect to Google Calendar API")
            return False

        print()
        print("=" * 70)
        print("✅ SUCCESS! Google Calendar API is working!")
        print("=" * 70)
        print()

        # Fetch events for the next 7 days
        print("Fetching your calendar events for the next 7 days...")
        start_date = datetime.utcnow()
        end_date = start_date + timedelta(days=7)

        events = calendar.get_events(start_date, end_date)

        if not events:
            print("No events found in the next 7 days.")
        else:
            print(f"✓ Found {len(events)} upcoming events")
            print()
            print("Your upcoming events:")
            print("-" * 70)

            for i, event in enumerate(events[:10], 1):  # Show first 10
                title = event['title']
                start = event['start']

                # Parse and format start time
                try:
                    if 'T' in start:  # DateTime event
                        start_dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                        formatted_time = start_dt.strftime("%a %b %d, %I:%M %p")
                    else:  # All-day event
                        formatted_time = start
                except:
                    formatted_time = start

                print(f"\n  {i}. {title}")
                print(f"     Time: {formatted_time}")

                if event.get('location'):
                    print(f"     Location: {event['location']}")

                if event.get('attendees'):
                    attendees_count = len(event['attendees'])
                    print(f"     Attendees: {attendees_count} person(s)")

            if len(events) > 10:
                print(f"\n  ... and {len(events) - 10} more events")

        print()
        print("-" * 70)

        # Test conflict checking
        print()
        print("Testing conflict detection...")

        # Check for conflicts tomorrow at 2 PM
        tomorrow = datetime.utcnow() + timedelta(days=1)
        test_time = tomorrow.replace(hour=14, minute=0, second=0, microsecond=0)
        test_end = test_time + timedelta(hours=1)

        conflicts = calendar.check_conflicts(test_time, test_end)

        if conflicts:
            print(f"Found {len(conflicts)} conflict(s) for tomorrow at 2 PM:")
            for conflict in conflicts:
                print(f"  - {conflict['title']}")
        else:
            print("✓ No conflicts for tomorrow at 2 PM - time slot is free!")

        # Test finding free slots
        print()
        print("Finding free time slots for tomorrow...")
        free_slots = calendar.get_free_slots(tomorrow, duration_minutes=30)

        if free_slots:
            print(f"✓ Found {len(free_slots)} free slots (30+ min) tomorrow:")
            for i, slot in enumerate(free_slots[:5], 1):  # Show first 5
                start_time = slot['start'].strftime("%I:%M %p")
                end_time = slot['end'].strftime("%I:%M %p")
                duration = slot['duration_minutes']
                print(f"  {i}. {start_time} - {end_time} ({duration} minutes)")

            if len(free_slots) > 5:
                print(f"  ... and {len(free_slots) - 5} more slots")
        else:
            print("No free slots available tomorrow during working hours (9 AM - 5 PM)")

        print()
        print("=" * 70)
        print("🎉 Calendar connection test completed successfully!")
        print("=" * 70)
        return True

    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR: Failed to connect to Google Calendar API")
        print("=" * 70)
        print(f"Error: {e}")
        print()
        print("Troubleshooting:")
        print("1. Check that Google Calendar API is enabled in Google Cloud Console")
        print("2. Verify your refresh token is correct")
        print("3. Make sure you granted calendar permissions during OAuth")
        print("4. Try regenerating your tokens: python scripts/get_google_tokens.py")
        print()
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = test_calendar_connection()
    sys.exit(0 if success else 1)
