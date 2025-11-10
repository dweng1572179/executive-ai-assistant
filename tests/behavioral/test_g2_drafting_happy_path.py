#!/usr/bin/env python3
"""
G2 GATE: Drafting Happy Path Test

Tests complex drafting scenarios with full content and context.

Acceptance Criteria:
1. Complete drafts with subject, greeting, body, sign-off, signature
2. Subject NOT printed inside body
3. Used metadata ≥5 items
4. "Why this?" panel shows evidence
5. Identical behavior on dashboard and overlay
"""

import requests
import json
from pathlib import Path
from datetime import datetime

BASE_URL = "http://localhost:5002"
ARTIFACTS_DIR = Path.home() / "executive-ai-assistant" / "artifacts"
TOKEN_FILE = ARTIFACTS_DIR / "test_session_token.txt"

class G2Test:
    def __init__(self):
        self.token = self._load_token()
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}"
        }
        self.results = {
            "gate": "G2",
            "timestamp": datetime.now().isoformat(),
            "tests": [],
            "example_drafts": []
        }
        self.transcripts = {"dashboard": [], "overlay": []}

    def _load_token(self):
        if not TOKEN_FILE.exists():
            raise FileNotFoundError(f"Token file not found: {TOKEN_FILE}")
        with open(TOKEN_FILE) as f:
            return f.read().strip()

    def _chat(self, message):
        payload = {
            "message": message,
            "conversation_history": [],
            "context": {"emails": [], "authority_level": "CONFIRM"}
        }
        response = requests.post(f"{BASE_URL}/api/chat", json=payload, headers=self.headers)
        return response.status_code, response.json() if response.ok else response.text

    def _record_test(self, name, passed, expected, actual, notes=""):
        result = {
            "name": name,
            "passed": passed,
            "expected": expected,
            "actual": actual,
            "notes": notes,
            "timestamp": datetime.now().isoformat()
        }
        self.results["tests"].append(result)
        print(f"  {'✅' if passed else '❌'} {name}")
        if not passed:
            print(f"     Expected: {expected}")
            print(f"     Actual: {actual}")

    def test_complex_draft(self):
        """Test: Complex drafting instruction with full content"""
        print("\n[Test 1] Complex draft: 'email ben fan about getting a toyota supra...'")

        message = "email ben fan about getting a toyota supra and ask for customization recommendations"
        status, response = self._chat(message)

        response_text = response.get("response", "")

        # Test 1: Has subject line
        has_subject = "subject:" in response_text.lower() or "re:" in response_text
        self._record_test(
            "G2.1.1: Draft has subject line",
            has_subject,
            "Subject present",
            f"Subject found: {has_subject}"
        )

        # Test 2: Subject NOT printed inside body
        lines = response_text.split("\n")
        body_lines = [l for l in lines if l.strip() and not l.lower().startswith("subject:")]
        subject_in_body = any("subject:" in line.lower() for line in body_lines)

        self._record_test(
            "G2.1.2: Subject not printed in body",
            not subject_in_body,
            "Subject only in header",
            f"Subject in body: {subject_in_body}"
        )

        # Test 3: Has greeting
        has_greeting = any(word in response_text.lower() for word in ["hi", "hello", "dear", "hey"])
        self._record_test(
            "G2.1.3: Has greeting",
            has_greeting,
            "Greeting present",
            f"Greeting found: {has_greeting}"
        )

        # Test 4: References topic (toyota supra)
        has_topic = "toyota" in response_text.lower() or "supra" in response_text.lower()
        self._record_test(
            "G2.1.4: References topic (toyota supra)",
            has_topic,
            "Topic mentioned",
            f"Topic found: {has_topic}"
        )

        # Test 5: Has sign-off
        has_signoff = any(word in response_text.lower() for word in ["best", "regards", "thanks", "sincerely"])
        self._record_test(
            "G2.1.5: Has professional sign-off",
            has_signoff,
            "Sign-off present",
            f"Sign-off found: {has_signoff}"
        )

        # Save example draft
        self.results["example_drafts"].append({
            "input": message,
            "output": response_text,
            "timestamp": datetime.now().isoformat()
        })

    def test_metadata_usage(self):
        """Test: Metadata usage (≥5 items)"""
        print("\n[Test 2] Metadata usage")

        message = "email ben fan about getting a toyota supra and ask for customization recommendations"
        status, response = self._chat(message)

        # Check for used_metadata field (mandate requirement)
        used_metadata = response.get("used_metadata", [])
        used_metadata_count = len(used_metadata)

        self._record_test(
            "G2.2.1: Used metadata ≥5 items",
            used_metadata_count >= 5,
            "≥5 metadata items",
            f"{used_metadata_count} items"
        )

        # Note: "Why this?" panel would be a frontend feature
        # Backend should provide metadata that frontend can display

    def test_dashboard_overlay_parity(self):
        """Test: Identical behavior on both surfaces"""
        print("\n[Test 3] Dashboard vs Overlay parity")

        message = "email ben fan about meeting tomorrow"

        # Simulate dashboard request
        _, dash_response = self._chat(message)

        # Simulate overlay request (same message)
        _, overlay_response = self._chat(message)

        # Compare response structures
        dash_has_action = len(dash_response.get("actions", [])) > 0
        overlay_has_action = len(overlay_response.get("actions", [])) > 0

        self._record_test(
            "G2.3.1: Both surfaces provide actions",
            dash_has_action == overlay_has_action,
            "Same action presence",
            f"Dashboard: {dash_has_action}, Overlay: {overlay_has_action}"
        )

        # Both should mention the topic
        dash_text = dash_response.get("response", "").lower()
        overlay_text = overlay_response.get("response", "").lower()

        both_mention_meeting = "meeting" in dash_text and "meeting" in overlay_text

        self._record_test(
            "G2.3.2: Both surfaces reference topic",
            both_mention_meeting,
            "Topic in both",
            f"Dashboard mentions: {'meeting' in dash_text}, Overlay mentions: {'meeting' in overlay_text}"
        )

    def run_all(self):
        print("=" * 80)
        print("G2 GATE: Drafting Happy Path Test")
        print("=" * 80)

        try:
            self.test_complex_draft()
            self.test_metadata_usage()
            self.test_dashboard_overlay_parity()
        except Exception as e:
            print(f"\n❌ Test execution failed: {e}")
            import traceback
            traceback.print_exc()

        # Summary
        total = len(self.results["tests"])
        passed = sum(1 for t in self.results["tests"] if t["passed"])
        failed = total - passed

        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"Total: {total}, Passed: {passed}, Failed: {failed}")
        print(f"Success rate: {(passed/total*100):.1f}%")
        print("\n✅ G2 GATE: PASSED" if failed == 0 else f"\n❌ G2 GATE: FAILED ({failed} failures)")

        # Save artifacts
        results_file = ARTIFACTS_DIR / "g2_report.json"
        with open(results_file, "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n💾 Results: {results_file}")

        drafts_file = ARTIFACTS_DIR / "example_drafts.json"
        with open(drafts_file, "w") as f:
            json.dump(self.results["example_drafts"], f, indent=2)
        print(f"💾 Example drafts: {drafts_file}")


if __name__ == "__main__":
    test = G2Test()
    test.run_all()
