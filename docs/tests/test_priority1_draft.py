#!/usr/bin/env python3
"""
Test Priority 1: Draft Generation
Tests that the chat endpoint actually generates drafts using ProductionDraftGenerator
"""

import requests
import json
import time

# Backend URL
API_BASE = "http://localhost:5002"

# Test JWT token (from artifacts/test_session_token.txt)
with open("artifacts/test_session_token.txt", "r") as f:
    JWT_TOKEN = f.read().strip()

def test_draft_generation():
    """Test that 'email ben fan' generates a real draft"""

    print("=" * 70)
    print("PRIORITY 1 TEST: Draft Generation")
    print("=" * 70)
    print()

    # Step 1: Send "email ben fan" command (no session needed for this test)
    print("Step 1: Sending 'email ben fan' command...")
    start_time = time.time()

    response = requests.post(
        f"{API_BASE}/api/chat",
        headers={"Authorization": f"Bearer {JWT_TOKEN}"},
        json={
            "message": "email ben fan"
        }
    )

    latency = (time.time() - start_time) * 1000

    if response.status_code != 200:
        print(f"❌ Failed to send message: {response.status_code}")
        print(response.text)
        return False

    result = response.json()
    print(f"✅ Response received in {latency:.1f}ms")
    print()

    # Step 2: Verify draft structure
    print("Step 2: Verifying draft structure...")
    print()

    # Check for 'draft' field (NEW in Priority 1 fix)
    if "draft" in result:
        print("✅ PASS: Response contains 'draft' field")
        draft = result["draft"]

        # Verify draft structure
        required_fields = ["recipient", "subject", "body", "thread_context", "metadata_used", "confidence"]
        for field in required_fields:
            if field in draft:
                print(f"   ✅ Draft has '{field}' field")
            else:
                print(f"   ❌ Draft missing '{field}' field")
                return False

        print()
        print("Draft Details:")
        print(f"  Recipient: {draft['recipient']}")
        print(f"  Subject: {draft['subject']}")
        print(f"  Body length: {len(draft['body'])} chars")
        print(f"  Thread context: {draft['thread_context']['thread_count']} emails")
        print(f"  Metadata refs: {len(draft['metadata_used'])}")
        print(f"  Confidence: {draft['confidence']}")
        print()

        # Verify metadata tracking
        if "used_metadata" in result:
            draft_metadata = [m for m in result["used_metadata"] if m.get("type") == "draft_generation"]
            if draft_metadata:
                print("✅ PASS: Metadata tracking includes draft_generation")
                print(f"   Method: {draft_metadata[0].get('method')}")
            else:
                print("❌ FAIL: No draft_generation metadata found")
                return False

        print()
        print("Response Preview:")
        print("-" * 70)
        print(result["response"][:500])
        print("-" * 70)
        print()

        return True
    else:
        print("❌ FAIL: Response does NOT contain 'draft' field")
        print("   This means ProductionDraftGenerator was NOT called")
        print()
        print("Response keys:", list(result.keys()))
        print("Response:", result.get("response", "")[:300])
        return False

if __name__ == "__main__":
    success = test_draft_generation()

    print()
    print("=" * 70)
    if success:
        print("✅ PRIORITY 1 TEST PASSED")
        print("   The chat endpoint now generates real drafts using ProductionDraftGenerator")
    else:
        print("❌ PRIORITY 1 TEST FAILED")
        print("   The chat endpoint did not generate a structured draft")
    print("=" * 70)
