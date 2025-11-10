#!/usr/bin/env python3
"""
MINIMAL G12 & G14 Tests - Rate Limit Safe

Only runs the 2 critical failing gates with strategic delays to avoid OpenAI rate limits.
"""

import requests
import json
import time
from pathlib import Path
from datetime import datetime

BASE_URL = "http://localhost:5002"
ARTIFACTS_DIR = Path.home() / "executive-ai-assistant" / "artifacts"
TOKEN_FILE = ARTIFACTS_DIR / "test_session_token.txt"

# CRITICAL: Add delay between API calls to avoid rate limits
REQUEST_DELAY_SECONDS = 3


def load_token():
    with open(TOKEN_FILE) as f:
        return f.read().strip()


def chat(token, message):
    """Send chat message with rate limit protection"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }

    payload = {
        "message": message,
        "conversation_history": [],
        "context": {"emails": [], "authority_level": "CONFIRM"}
    }

    print(f"  📤 Sending: {message[:60]}...")
    resp = requests.post(f"{BASE_URL}/api/chat", json=payload, headers=headers, timeout=15)

    # Wait to avoid rate limit
    time.sleep(REQUEST_DELAY_SECONDS)

    if resp.ok:
        data = resp.json()
        print(f"  📥 Response: {len(data.get('response', ''))} chars, {len(data.get('used_metadata', []))} metadata items")
        return True, data
    else:
        print(f"  ❌ Error {resp.status_code}: {resp.text[:100]}")
        return False, {"error": resp.text}


def main():
    print("=" * 80)
    print("MINIMAL G12 & G14 TESTS (Rate Limit Safe)")
    print("=" * 80)
    print(f"Using {REQUEST_DELAY_SECONDS}s delay between requests to avoid rate limits\n")

    token = load_token()
    results = {"G12": [], "G14": []}

    # ========================================
    # G12: SCHEDULING
    # ========================================
    print("\n" + "=" * 80)
    print("G12: SCHEDULING/RESCHEDULING")
    print("=" * 80)

    # Test 1: Basic scheduling
    print("\n[G12.1] Schedule meeting request")
    success, resp = chat(token, "schedule a meeting with Ben Fan tomorrow at 2pm")

    if success:
        response_text = resp.get("response", "").lower()
        actions = resp.get("actions", [])
        used_metadata = resp.get("used_metadata", [])

        # Check if scheduling is acknowledged
        acknowledges_scheduling = ("meeting" in response_text or
                                  "schedule" in response_text or
                                  len(actions) > 0)

        test1_pass = acknowledges_scheduling
        test2_pass = len(used_metadata) >= 3

        results["G12"].append({
            "name": "G12.1: Acknowledges scheduling request",
            "passed": test1_pass,
            "response_length": len(response_text),
            "actions_count": len(actions),
            "mentions_meeting": "meeting" in response_text
        })

        results["G12"].append({
            "name": "G12.2: Includes metadata for scheduling",
            "passed": test2_pass,
            "metadata_count": len(used_metadata)
        })

        print(f"  {'✅' if test1_pass else '❌'} Acknowledges scheduling: {acknowledges_scheduling}")
        print(f"  {'✅' if test2_pass else '❌'} Metadata count: {len(used_metadata)}")
    else:
        print("  ❌ Request failed")
        results["G12"].append({"name": "G12.1", "passed": False, "error": "request_failed"})
        results["G12"].append({"name": "G12.2", "passed": False, "error": "request_failed"})

    # ========================================
    # G14: CROSS-SOURCE COHERENCE
    # ========================================
    print("\n" + "=" * 80)
    print("G14: CROSS-SOURCE COHERENCE")
    print("=" * 80)

    # Test 1: Cross-source query
    print("\n[G14.1] Cross-source metadata query")
    success, resp = chat(token, "what have I talked to Ben about recently")

    if success:
        used_metadata = resp.get("used_metadata", [])
        metadata_types = [m.get("type", "") for m in used_metadata]
        unique_types = set(metadata_types)

        test1_pass = len(used_metadata) >= 5
        test2_pass = len(unique_types) > 1

        results["G14"].append({
            "name": "G14.1: Uses multiple metadata sources",
            "passed": test1_pass,
            "metadata_count": len(used_metadata)
        })

        results["G14"].append({
            "name": "G14.2: Metadata from different source types",
            "passed": test2_pass,
            "unique_types": len(unique_types),
            "types": list(unique_types)[:5]
        })

        print(f"  {'✅' if test1_pass else '❌'} Metadata count: {len(used_metadata)} (need ≥5)")
        print(f"  {'✅' if test2_pass else '❌'} Unique types: {len(unique_types)} (need >1)")
        print(f"  Types found: {list(unique_types)[:3]}")
    else:
        print("  ❌ Request failed")
        results["G14"].append({"name": "G14.1", "passed": False, "error": "request_failed"})
        results["G14"].append({"name": "G14.2", "passed": False, "error": "request_failed"})

    # ========================================
    # SUMMARY
    # ========================================
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)

    for gate in ["G12", "G14"]:
        total = len(results[gate])
        passed = sum(1 for t in results[gate] if t.get("passed", False))
        percent = (passed / total * 100) if total > 0 else 0
        status = "✅ PASS" if passed == total else "❌ FAIL"
        print(f"{gate}: {passed}/{total} ({percent:.0f}%) {status}")

    # Save results
    output_file = ARTIFACTS_DIR / "g12_g14_minimal_report.json"
    with open(output_file, "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "results": results,
            "delay_used": REQUEST_DELAY_SECONDS
        }, f, indent=2)

    print(f"\n💾 Results: {output_file}")

    # Exit code
    all_passed = all(
        all(t.get("passed", False) for t in results[gate])
        for gate in ["G12", "G14"]
    )
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit(main())
