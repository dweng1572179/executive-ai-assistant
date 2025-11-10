#!/usr/bin/env python3
"""
Quick diagnostic test for "email ben fan" scenario
Tests the chat console behavior when user types "email ben fan"
"""

import requests
import json
import os
from pathlib import Path

# Load JWT token from file if available
token_file = Path.home() / "executive-ai-assistant" / "artifacts" / "test_session_token.txt"
if not token_file.exists():
    print("❌ No JWT token found. Please run the app first to generate a token.")
    print(f"Expected location: {token_file}")
    exit(1)

with open(token_file) as f:
    jwt_token = f.read().strip()

def test_email_ben_fan():
    """Test the 'email ben fan' command"""
    print("=" * 80)
    print("TESTING: 'email ben fan' scenario")
    print("=" * 80)

    # Simulate chat console input
    url = "http://localhost:5002/api/chat"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {jwt_token}"
    }

    payload = {
        "message": "email ben fan",
        "conversation_history": [],
        "context": {
            "emails": [],
            "authority_level": "CONFIRM"
        }
    }

    print(f"\n📤 Sending request to {url}")
    print(f"📝 Message: '{payload['message']}'")
    print(f"🔐 Auth: Bearer {jwt_token[:20]}...")

    response = requests.post(url, json=payload, headers=headers)

    print(f"\n📥 Response status: {response.status_code}")

    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Success!")
        print(f"\n📨 AI Response:")
        print("-" * 80)
        print(data.get("response", "No response"))
        print("-" * 80)

        if "actions" in data and data["actions"]:
            print(f"\n⚡ Actions suggested: {len(data['actions'])}")
            for action in data["actions"]:
                print(f"  - {action.get('type')}: {action.get('params', [])}")

        if "context" in data:
            ctx = data["context"]
            if ctx.get("needs_disambiguation"):
                print(f"\n⚠️ NEEDS DISAMBIGUATION")
                print(f"   Options: {ctx.get('people_options', {})}")
            if ctx.get("no_history"):
                print(f"\n⚠️ NO HISTORY FOUND for: {ctx.get('person_name')}")

        # Save full response
        output_file = Path.home() / "executive-ai-assistant" / "artifacts" / "email_ben_fan_test.json"
        with open(output_file, "w") as f:
            json.dump(data, f, indent=2)
        print(f"\n💾 Full response saved to: {output_file}")

        # Analyze the response
        analyze_response(data)

    else:
        print(f"\n❌ Error: {response.status_code}")
        print(response.text)

def analyze_response(data):
    """Analyze what the backend did"""
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)

    response_text = data.get("response", "").lower()

    # Check for common failure patterns
    issues = []

    if "couldn't find" in response_text or "no conversation" in response_text:
        issues.append("❌ ISSUE: Backend claims no history with Ben Fan (but should search)")

    if "would you like" in response_text or "what should" in response_text:
        issues.append("⚠️ EXCESSIVE CLARIFICATION: Asking unnecessary questions")

    if "email address" in response_text and "?" in response_text:
        issues.append("❌ ASKING FOR EMAIL: Should resolve this automatically")

    if data.get("actions"):
        issues.append("✅ GOOD: Actions were generated")
    else:
        issues.append("⚠️ NO ACTIONS: Should have draft action ready")

    # Check for person resolution
    context = data.get("context", {})
    if context.get("person_name") == "ben fan":
        issues.append("✅ GOOD: Person name detected correctly")

    if context.get("needs_disambiguation"):
        issues.append("⚠️ DISAMBIGUATION NEEDED: Multiple Ben Fans found")

    if context.get("no_history"):
        issues.append("❌ NO HISTORY: Backend thinks there's no conversation with Ben Fan")

    print("\nFindings:")
    for issue in issues:
        print(f"  {issue}")

    # Determine pass/fail
    critical_failures = [i for i in issues if i.startswith("❌")]
    if critical_failures:
        print(f"\n❌ TEST FAILED: {len(critical_failures)} critical issues found")
    else:
        print(f"\n✅ TEST PASSED: No critical issues (may have warnings)")

if __name__ == "__main__":
    test_email_ben_fan()
