#!/usr/bin/env python3
"""
Test Priority 2: Entity Disambiguation

Tests that entity resolution does NOT auto-pick when there are multiple potential matches.
It should show disambiguation UI instead of automatically choosing.

Test Cases:
1. "email ben" - should ask "Which Ben?" not auto-pick Ben Fan
2. "email john" - if multiple Johns exist, should disambiguate
3. "email ben fan" - full name match should work directly (OK to auto-pick)
"""

import requests
import json
import time

API_BASE = "http://localhost:5002"

# Load test JWT token
with open("artifacts/test_session_token.txt", "r") as f:
    JWT_TOKEN = f.read().strip()

def send_chat_message(message):
    """Helper to send chat message and return response"""
    start = time.time()
    response = requests.post(
        f"{API_BASE}/api/chat",
        headers={"Authorization": f"Bearer {JWT_TOKEN}"},
        json={"message": message}
    )
    latency = (time.time() - start) * 1000

    if response.status_code != 200:
        return None, latency, f"HTTP {response.status_code}: {response.text[:200]}"

    return response.json(), latency, None

def test_short_name_disambiguation():
    """
    Test: 'email ben' should ask which Ben, not auto-pick

    Expected behavior:
    - System should detect "ben" is ambiguous (could match Ben Fan, Benjamin Smith, etc.)
    - Should return disambiguation options
    - Should NOT automatically pick Ben Fan
    """
    print("\n" + "=" * 70)
    print("TEST 1: Short name should trigger disambiguation")
    print("=" * 70)

    result, latency, error = send_chat_message("email ben")

    if error:
        print(f"❌ FAIL: {error}")
        return False

    print(f"✅ Response received in {latency:.1f}ms")
    print()

    # Check if disambiguation was triggered
    mode = result.get("mode", "")
    has_draft = "draft" in result
    response_text = result.get("response", "").lower()

    print(f"Response mode: {mode}")
    print(f"Has draft: {has_draft}")
    print(f"Response preview: {response_text[:200]}")
    print()

    # SUCCESS: System asks for clarification
    if any(phrase in response_text for phrase in ["which ben", "multiple", "which one", "clarify", "which person"]):
        print("✅ PASS: System correctly asks for disambiguation")
        return True

    # FAILURE: System auto-picked and drafted
    if has_draft:
        draft_recipient = result["draft"]["recipient"]
        print(f"❌ FAIL: System auto-picked '{draft_recipient}' without asking")
        print("   Expected: Ask 'Which Ben?'")
        print("   Actual: Auto-picked and drafted email")
        return False

    # AMBIGUOUS: Not sure what happened
    print("⚠️  UNCLEAR: Response doesn't clearly disambiguate or auto-pick")
    print(f"   Mode: {mode}")
    print(f"   Response: {response_text[:300]}")
    return False

def test_full_name_no_disambiguation():
    """
    Test: 'email ben fan' should work directly (full name match)

    Expected behavior:
    - Full name "Ben Fan" is specific enough
    - Should resolve directly to benfan87@gmail.com
    - Should NOT ask for disambiguation
    """
    print("\n" + "=" * 70)
    print("TEST 2: Full name should NOT need disambiguation")
    print("=" * 70)

    result, latency, error = send_chat_message("email ben fan")

    if error:
        print(f"❌ FAIL: {error}")
        return False

    print(f"✅ Response received in {latency:.1f}ms")
    print()

    has_draft = "draft" in result
    response_text = result.get("response", "").lower()

    if has_draft:
        draft_recipient = result["draft"]["recipient"]
        print(f"✅ PASS: Resolved directly to {draft_recipient}")
        return True
    elif any(phrase in response_text for phrase in ["which ben", "multiple", "which one"]):
        print(f"❌ FAIL: Unnecessarily asked for disambiguation on full name")
        return False
    else:
        print(f"⚠️  UNCLEAR: No draft generated, but not clear disambiguation request")
        print(f"   Response: {response_text[:300]}")
        return False

def test_exact_email_no_disambiguation():
    """
    Test: 'email benfan87@gmail.com' should work directly

    Expected behavior:
    - Exact email address provided
    - Should NOT ask for disambiguation
    - Should draft immediately
    """
    print("\n" + "=" * 70)
    print("TEST 3: Exact email should NOT need disambiguation")
    print("=" * 70)

    result, latency, error = send_chat_message("email benfan87@gmail.com")

    if error:
        print(f"❌ FAIL: {error}")
        return False

    print(f"✅ Response received in {latency:.1f}ms")
    print()

    has_draft = "draft" in result
    response_text = result.get("response", "").lower()

    if has_draft:
        draft_recipient = result["draft"]["recipient"]
        print(f"✅ PASS: Resolved directly to {draft_recipient}")
        return True
    else:
        print(f"❌ FAIL: Didn't draft despite exact email address")
        print(f"   Response: {response_text[:300]}")
        return False

def run_all_tests():
    """Run all Priority 2 disambiguation tests"""
    print("\n" + "=" * 70)
    print("PRIORITY 2: ENTITY DISAMBIGUATION TEST SUITE")
    print("=" * 70)

    tests = [
        ("Short Name Disambiguation", test_short_name_disambiguation),
        ("Full Name Direct Match", test_full_name_no_disambiguation),
        ("Exact Email Direct Match", test_exact_email_no_disambiguation),
    ]

    results = {}
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"\n❌ EXCEPTION in {name}: {e}")
            import traceback
            traceback.print_exc()
            results[name] = False

    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for name, passed_test in results.items():
        status = "✅ PASS" if passed_test else "❌ FAIL"
        print(f"{status}: {name}")

    print("\n" + "=" * 70)
    print(f"TOTAL: {passed}/{total} tests passed ({passed*100//total if total > 0 else 0}%)")
    print("=" * 70)

    if passed == total:
        print("\n✅ PRIORITY 2 COMPLETE")
        print("   Entity disambiguation is working correctly")
    else:
        print("\n❌ PRIORITY 2 NEEDS FIXES")
        print("   Short names should trigger disambiguation, not auto-pick")

    return passed == total

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
