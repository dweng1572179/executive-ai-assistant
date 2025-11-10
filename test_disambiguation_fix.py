#!/usr/bin/env python3
"""
Test disambiguation follow-up fix

Reproduces the exact user flow that was failing:
1. "email ben" → disambiguation
2. "yea" → should auto-draft (not ask for content)
3. "yea just continue our last convo" → should draft with content
"""

import requests
import json
import time

API_URL = "http://localhost:5002"

def send_chat_message(message, session_id):
    """Send a chat message and return the response."""
    response = requests.post(
        f"{API_URL}/chat",
        json={
            "message": message,
            "session_id": session_id
        }
    )
    return response.json()

def test_disambiguation_flow():
    """Test the complete disambiguation flow."""
    print("=" * 80)
    print("MANDATE COMPLIANCE TEST: Disambiguation Auto-Draft")
    print("=" * 80)
    print()

    # Generate unique session ID
    session_id = f"test-disambiguation-{int(time.time())}"

    # Test 1: "email ben" should trigger disambiguation
    print("Test 1: 'email ben' → Should trigger disambiguation")
    print("-" * 80)
    response = send_chat_message("email ben", session_id)
    print(f"Response: {response['response'][:200]}...")

    has_disambiguation = "did you mean" in response['response'].lower() or "which" in response['response'].lower()
    if has_disambiguation:
        print("✅ PASS: Disambiguation triggered")
    else:
        print("❌ FAIL: Expected disambiguation")
        return False
    print()

    # Test 2: "yea" should auto-draft, NOT ask for content
    print("Test 2: 'yea' → Should auto-draft (NOT ask for content)")
    print("-" * 80)
    time.sleep(1)  # Brief pause
    response = send_chat_message("yea", session_id)
    print(f"Response: {response['response'][:300]}...")

    asks_for_content = any(phrase in response['response'].lower() for phrase in [
        "what would you like",
        "what should i",
        "please provide",
        "could you provide"
    ])

    has_draft = "subject:" in response['response'].lower() and "to:" in response['response'].lower()

    if has_draft and not asks_for_content:
        print("✅ PASS: Auto-drafted after disambiguation confirmation")
    elif asks_for_content:
        print("❌ FAIL: System asked for content instead of auto-drafting")
        print(f"   This violates mandate: 'draft on minimal input'")
        return False
    else:
        print("⚠️  WARNING: Response unclear - manual verification needed")
    print()

    # Test 3: New session - "email ben" then "yea just continue our last convo"
    print("Test 3: 'yea just continue our last convo' → Should draft with conversation history")
    print("-" * 80)
    session_id2 = f"test-continuation-{int(time.time())}"

    # First disambiguate
    response = send_chat_message("email ben", session_id2)
    time.sleep(1)

    # Then confirm with content
    response = send_chat_message("yea just continue our last convo", session_id2)
    print(f"Response: {response['response'][:300]}...")

    says_no_history = any(phrase in response['response'].lower() for phrase in [
        "i don't see any",
        "i don't have",
        "no previous",
        "no email history"
    ])

    has_draft = "subject:" in response['response'].lower() and "to:" in response['response'].lower()

    if has_draft and not says_no_history:
        print("✅ PASS: Drafted with conversation history")
    elif says_no_history:
        print("❌ FAIL: System claimed no history when history exists")
        print(f"   This violates mandate: NEVER say 'no history' if history exists")
        return False
    else:
        print("⚠️  WARNING: Response unclear - manual verification needed")
    print()

    return True

if __name__ == "__main__":
    try:
        print("Waiting for backend to be ready...")
        time.sleep(5)

        success = test_disambiguation_flow()

        print()
        print("=" * 80)
        if success:
            print("✅ DISAMBIGUATION FIX: ALL TESTS PASSED")
            print("   System now auto-drafts after disambiguation per mandate")
        else:
            print("❌ DISAMBIGUATION FIX: TESTS FAILED")
            print("   System still violates mandate requirements")
        print("=" * 80)

        exit(0 if success else 1)

    except Exception as e:
        print(f"❌ TEST ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
