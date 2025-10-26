#!/usr/bin/env python3
"""
Test AI Email Drafter

This script tests the AI drafting functionality.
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
    from src.core.ai_drafter import AIDrafter
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)


def test_ai_drafter():
    """Test AI drafter functionality."""
    print("=" * 70)
    print("Testing AI Email Drafter")
    print("=" * 70)
    print()

    # Load environment variables
    env_path = project_root / "config" / ".env"
    if not env_path.exists():
        print("❌ Error: config/.env file not found!")
        return False

    load_dotenv(env_path)
    print("✓ Loaded environment variables from config/.env")

    # Get OpenAI API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ Error: OPENAI_API_KEY not found in .env file!")
        return False

    print("✓ Found OpenAI API key in .env")
    print()

    # Initialize AI drafter
    print("Connecting to OpenAI API...")
    drafter = AIDrafter(
        api_key=api_key,
        model='gpt-4',
        tone='professional'
    )

    if not drafter.connect():
        print("❌ Failed to connect to OpenAI API")
        return False

    print()
    print("=" * 70)
    print("✅ SUCCESS! AI Drafter is working!")
    print("=" * 70)
    print()

    # Test 1: Intent detection
    print("Test 1: Intent Detection")
    print("-" * 70)

    test_emails = [
        {
            'subject': 'Quick question about the budget',
            'body': 'Hi, could you clarify the Q4 budget allocation?',
            'from': 'colleague@company.com'
        },
        {
            'subject': 'Meeting request',
            'body': 'Would you be available for a 30-min call next week to discuss the project?',
            'from': 'client@example.com'
        },
        {
            'subject': 'Approval needed: Marketing budget',
            'body': 'Please review and approve the attached marketing budget for Q1.',
            'from': 'marketing@company.com'
        },
        {
            'subject': 'FYI: Server maintenance',
            'body': 'Just a heads up that we\'ll be doing server maintenance this weekend.',
            'from': 'it@company.com'
        }
    ]

    for i, email in enumerate(test_emails, 1):
        intent = drafter.analyze_email_intent(email)
        print(f"{i}. \"{email['subject']}\" → {intent.upper()}")

    print()

    # Test 2: Quick responses
    print("Test 2: Quick Responses")
    print("-" * 70)

    quick_types = ['approve', 'decline', 'acknowledge', 'need_info']
    for response_type in quick_types:
        response = drafter.draft_quick_response(
            response_type,
            {'subject': 'Test Subject'}
        )
        print(f"{response_type.upper()}:")
        print(f"  Subject: {response['subject']}")
        print(f"  Body: {response['body'][:60]}...")
        print()

    # Test 3: Draft generation
    print("Test 3: AI Draft Generation")
    print("-" * 70)
    print("Generating a test draft (this will use a small amount of API credits)...")

    if True:
        print("\nGenerating draft for meeting request...")

        # Create calendar availability
        tomorrow = datetime.now() + timedelta(days=1)
        mock_availability = [
            {
                'start': tomorrow.replace(hour=10, minute=0),
                'end': tomorrow.replace(hour=10, minute=30),
                'duration_minutes': 30
            },
            {
                'start': tomorrow.replace(hour=14, minute=0),
                'end': tomorrow.replace(hour=14, minute=30),
                'duration_minutes': 30
            }
        ]

        draft = drafter.draft_reply(
            email=test_emails[1],  # Meeting request
            calendar_availability=mock_availability
        )

        if draft:
            print()
            print("=" * 70)
            print("GENERATED DRAFT")
            print("=" * 70)
            print(f"Intent: {draft.get('intent', 'unknown').upper()}")
            print(f"Confidence: {draft.get('confidence', 0):.0%}")
            print(f"Model: {draft.get('model', 'unknown')}")
            print()
            print(f"SUBJECT: {draft['subject']}")
            print("-" * 70)
            print(draft['body'])
            print("=" * 70)
        else:
            print("❌ Failed to generate draft")
    else:
        print("Skipped draft generation test.")

    print()
    print("=" * 70)
    print("🎉 AI Drafter test completed!")
    print("=" * 70)
    return True


if __name__ == '__main__':
    success = test_ai_drafter()
    sys.exit(0 if success else 1)
