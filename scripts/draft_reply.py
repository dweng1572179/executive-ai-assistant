#!/usr/bin/env python3
"""
AI Email Reply Drafter - Interactive tool for drafting email replies

This script helps you:
1. Select an email to reply to
2. Generate an AI-drafted reply
3. Preview and edit the draft
4. Send or save as draft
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
    from src.adapters.email_adapter import GmailAdapter
    from src.adapters.calendar_adapter import GoogleCalendarAdapter
    from src.core.ai_drafter import AIDrafter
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
        'calendar_client_id': os.getenv('GOOGLE_CALENDAR_CLIENT_ID'),
        'calendar_client_secret': os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET'),
        'calendar_refresh_token': os.getenv('GOOGLE_CALENDAR_REFRESH_TOKEN'),
        'openai_api_key': os.getenv('OPENAI_API_KEY'),
        'ai_model': os.getenv('AI_MODEL', 'gpt-4'),
        'email_tone': os.getenv('EMAIL_TONE', 'professional'),
    }

    # Validate required fields
    if not all([config['gmail_client_id'], config['gmail_client_secret'],
                config['gmail_refresh_token'], config['openai_api_key']]):
        print("❌ Error: Missing required credentials in .env file!")
        return None

    return config


def select_email(emails: list) -> dict:
    """
    Interactive email selection.

    Args:
        emails: List of email dicts

    Returns:
        Selected email dict or None
    """
    if not emails:
        print("No emails available.")
        return None

    print("\n" + "=" * 80)
    print("Select an email to reply to:")
    print("=" * 80)

    for i, email in enumerate(emails, 1):
        sender = email['from']
        subject = email['subject'][:60] + "..." if len(email['subject']) > 60 else email['subject']
        snippet = email.get('snippet', '')[:80] + "..." if len(email.get('snippet', '')) > 80 else email.get('snippet', '')

        print(f"\n{i}. FROM: {sender}")
        print(f"   SUBJECT: {subject}")
        print(f"   PREVIEW: {snippet}")

    print(f"\n{len(emails) + 1}. Cancel")
    print("=" * 80)

    while True:
        try:
            choice = input(f"\nSelect email (1-{len(emails) + 1}): ").strip()
            choice_num = int(choice)

            if choice_num == len(emails) + 1:
                return None
            elif 1 <= choice_num <= len(emails):
                return emails[choice_num - 1]
            else:
                print(f"Please enter a number between 1 and {len(emails) + 1}")
        except ValueError:
            print("Please enter a valid number")
        except KeyboardInterrupt:
            print("\n\nCancelled.")
            return None


def preview_draft(draft: dict, email: dict):
    """
    Display draft for preview.

    Args:
        draft: Draft dict with subject and body
        email: Original email dict
    """
    print("\n" + "=" * 80)
    print("📧 DRAFT PREVIEW")
    print("=" * 80)
    print(f"\nReplying to: {email['from']}")
    print(f"Original subject: {email['subject']}")
    print(f"\nIntent detected: {draft.get('intent', 'unknown').upper()}")
    print(f"Confidence: {draft.get('confidence', 0):.0%}")
    print(f"Model: {draft.get('model', 'unknown')}")
    print("\n" + "-" * 80)
    print(f"SUBJECT: {draft['subject']}")
    print("-" * 80)
    print(draft['body'])
    print("=" * 80)


def edit_draft_interactive(draft_body: str) -> str:
    """
    Allow user to edit draft interactively.

    Args:
        draft_body: Current draft body

    Returns:
        Edited draft body
    """
    print("\nEnter your edits below. Type 'DONE' on a new line when finished:")
    print("-" * 80)

    lines = []
    try:
        while True:
            line = input()
            if line.strip().upper() == 'DONE':
                break
            lines.append(line)
    except KeyboardInterrupt:
        print("\n\nEdit cancelled.")
        return draft_body

    if lines:
        return '\n'.join(lines)
    else:
        return draft_body


def draft_reply_interactive(gmail, calendar, drafter):
    """
    Interactive email reply drafting workflow.

    Args:
        gmail: GmailAdapter instance
        calendar: GoogleCalendarAdapter instance (optional)
        drafter: AIDrafter instance
    """
    print("=" * 80)
    print("AI Email Reply Drafter")
    print("=" * 80)

    # Fetch recent emails
    print("\nFetching recent emails...")
    emails = gmail.get_unread_emails(limit=10)

    if not emails:
        print("✓ No unread emails found")
        # Offer to fetch recent emails instead
        response = input("\nFetch 10 most recent emails (read or unread)? (y/n): ").strip().lower()
        if response == 'y':
            # For now, just get unread. In production, we'd have a get_recent_emails method
            print("No recent emails available in this demo.")
            return
        return

    print(f"Found {len(emails)} unread emails")

    # Select email
    selected = select_email(emails)
    if not selected:
        print("\nCancelled.")
        return

    # Show full email
    print("\n" + "=" * 80)
    print("ORIGINAL EMAIL")
    print("=" * 80)
    print(f"FROM: {selected['from']}")
    print(f"SUBJECT: {selected['subject']}")
    print("-" * 80)
    print(selected.get('body', selected.get('snippet', '')))
    print("=" * 80)

    # Get calendar availability if calendar is connected
    calendar_availability = None
    if calendar and calendar.connected:
        response = input("\nInclude calendar availability in reply? (y/n): ").strip().lower()
        if response == 'y':
            print("\nFetching calendar availability...")
            tomorrow = datetime.now() + timedelta(days=1)
            free_slots = calendar.get_free_slots(tomorrow, duration_minutes=30)

            if free_slots:
                print(f"✓ Found {len(free_slots)} free slots tomorrow")
                calendar_availability = free_slots[:3]  # Top 3 slots
            else:
                print("No free slots found tomorrow (9 AM - 5 PM)")

    # Get custom instructions
    custom = input("\nAny specific instructions for the AI? (press Enter to skip): ").strip()

    # Generate draft
    print("\n🤖 Generating AI draft...")
    draft = drafter.draft_reply(
        email=selected,
        calendar_availability=calendar_availability,
        custom_instructions=custom
    )

    if not draft:
        print("❌ Failed to generate draft")
        return

    # Preview draft
    preview_draft(draft, selected)

    # Action menu
    while True:
        print("\nOptions:")
        print("  1. Send reply")
        print("  2. Save as draft (not send)")
        print("  3. Edit draft")
        print("  4. Regenerate draft")
        print("  5. Use quick response instead")
        print("  6. Cancel")

        choice = input("\nSelect option (1-6): ").strip()

        if choice == '1':
            # Send reply
            confirm = input(f"\n⚠️  Send this email to {selected['from']}? (yes/no): ").strip().lower()
            if confirm == 'yes':
                print("\n📤 Sending email...")
                success = gmail.send_email(
                    to=selected['from'],
                    subject=draft['subject'],
                    body=draft['body'],
                    thread_id=selected.get('thread_id')
                )

                if success:
                    print("✅ Email sent successfully!")

                    # Mark original as read
                    gmail.mark_as_read(selected['id'])
                    print("✓ Marked original email as read")
                else:
                    print("❌ Failed to send email")

                break
            else:
                print("Send cancelled.")
                continue

        elif choice == '2':
            # Save as draft
            print("\n💾 Saving as draft...")
            success = gmail.save_draft(
                to=selected['from'],
                subject=draft['subject'],
                body=draft['body']
            )

            if success:
                print("✅ Draft saved in Gmail!")
            else:
                print("❌ Failed to save draft")

            break

        elif choice == '3':
            # Edit draft
            print("\n✏️  Edit mode")
            draft['body'] = edit_draft_interactive(draft['body'])
            preview_draft(draft, selected)
            continue

        elif choice == '4':
            # Regenerate
            print("\n🔄 Regenerating draft...")
            new_custom = input("Additional instructions? (press Enter to skip): ").strip()
            draft = drafter.draft_reply(
                email=selected,
                calendar_availability=calendar_availability,
                custom_instructions=new_custom if new_custom else custom
            )
            preview_draft(draft, selected)
            continue

        elif choice == '5':
            # Quick response
            print("\nQuick responses:")
            print("  1. Approve")
            print("  2. Decline")
            print("  3. Acknowledge/Thanks")
            print("  4. Need more info")

            quick_choice = input("Select quick response (1-4): ").strip()

            response_types = {
                '1': 'approve',
                '2': 'decline',
                '3': 'acknowledge',
                '4': 'need_info'
            }

            if quick_choice in response_types:
                quick_draft = drafter.draft_quick_response(
                    response_types[quick_choice],
                    {'subject': selected['subject']}
                )
                draft['subject'] = quick_draft['subject']
                draft['body'] = quick_draft['body']
                preview_draft(draft, selected)
                continue
            else:
                print("Invalid choice")
                continue

        elif choice == '6':
            print("\nCancelled.")
            break

        else:
            print("Invalid option. Please select 1-6.")


def main():
    """Main function."""
    print("=" * 80)
    print("Executive AI Assistant - AI Email Reply Drafter")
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

    # Initialize Calendar adapter (optional)
    calendar = None
    if config.get('calendar_client_id') and config.get('calendar_refresh_token'):
        print("Connecting to Google Calendar...")
        calendar = GoogleCalendarAdapter(
            client_id=config['calendar_client_id'],
            client_secret=config['calendar_client_secret'],
            refresh_token=config['calendar_refresh_token']
        )
        calendar.connect()  # Non-fatal if fails
    else:
        print("⚠️  Calendar credentials not found - calendar features disabled")

    # Initialize AI drafter
    print("Connecting to OpenAI...")
    drafter = AIDrafter(
        api_key=config['openai_api_key'],
        model=config['ai_model'],
        tone=config['email_tone']
    )

    if not drafter.connect():
        print("❌ Failed to connect to OpenAI")
        print("Make sure you have: pip install openai")
        return 1

    print()

    try:
        draft_reply_interactive(gmail, calendar, drafter)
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
