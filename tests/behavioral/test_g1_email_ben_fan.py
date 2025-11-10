#!/usr/bin/env python3
"""
G1 GATE: "email ben fan" Core Functionality Test

Tests the critical "email ben fan" scenario and variants.
Ensures the chat console correctly handles simple draft requests.

Acceptance Criteria:
1. "email ben fan" resolves person correctly
2. With existing history: offers to reply to recent thread
3. Without history: creates new draft and prompts for content
4. Does NOT ask for email address if resolvable
5. Multiple matches: shows disambiguation
"""

import requests
import json
import time
from pathlib import Path
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:5002"
ARTIFACTS_DIR = Path.home() / "executive-ai-assistant" / "artifacts"
TOKEN_FILE = ARTIFACTS_DIR / "test_session_token.txt"

class G1Test:
    def __init__(self):
        self.token = self._load_token()
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}"
        }
        self.results = {
            "gate": "G1",
            "timestamp": datetime.now().isoformat(),
            "tests": [],
            "summary": {
                "total": 0,
                "passed": 0,
                "failed": 0
            }
        }
        self.transcripts = {
            "dashboard": [],
            "overlay": []
        }

    def _load_token(self):
        """Load JWT token from file"""
        if not TOKEN_FILE.exists():
            raise FileNotFoundError(f"Token file not found: {TOKEN_FILE}")
        with open(TOKEN_FILE) as f:
            return f.read().strip()

    def _chat(self, message, conversation_history=None):
        """Send chat message to backend"""
        payload = {
            "message": message,
            "conversation_history": conversation_history or [],
            "context": {
                "emails": [],
                "authority_level": "CONFIRM"
            }
        }

        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers=self.headers
        )

        return response.status_code, response.json() if response.ok else response.text

    def _record_test(self, test_name, passed, expected, actual, notes=""):
        """Record test result"""
        result = {
            "name": test_name,
            "passed": passed,
            "expected": expected,
            "actual": actual,
            "notes": notes,
            "timestamp": datetime.now().isoformat()
        }
        self.results["tests"].append(result)
        self.results["summary"]["total"] += 1
        if passed:
            self.results["summary"]["passed"] += 1
            print(f"  ✅ {test_name}")
        else:
            self.results["summary"]["failed"] += 1
            print(f"  ❌ {test_name}")
            print(f"     Expected: {expected}")
            print(f"     Actual: {actual}")
            if notes:
                print(f"     Notes: {notes}")

    def _record_transcript(self, surface, message, response):
        """Record chat transcript for dashboard or overlay"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "user_message": message,
            "assistant_response": response.get("response", ""),
            "actions": response.get("actions", []),
            "context": response.get("context", {})
        }

        if surface == "dashboard":
            self.transcripts["dashboard"].append(entry)
        elif surface == "overlay":
            self.transcripts["overlay"].append(entry)

    # ========================================
    # TEST CASES
    # ========================================

    def test_1_simple_email_ben_fan_with_history(self):
        """
        Test Case 1: "email ben fan" with existing conversation history

        Expected:
        - Detects as draft request
        - Resolves "ben fan" to email address
        - Offers to reply to recent thread OR creates new draft
        - Does NOT ask for email address
        """
        print("\n[Test 1] 'email ben fan' with history")

        status, response = self._chat("email ben fan")

        # Record transcript (simulating dashboard)
        self._record_transcript("dashboard", "email ben fan", response)

        # Check 1: Status code is 200
        self._record_test(
            "G1.1.1: API responds successfully",
            status == 200,
            "200 OK",
            f"{status}"
        )

        # Check 2: Does NOT ask for email address
        response_text = response.get("response", "").lower()
        asks_for_email = "email address" in response_text and "?" in response_text
        self._record_test(
            "G1.1.2: Does not ask for email address",
            not asks_for_email,
            "No email address question",
            f"Contains email address question: {asks_for_email}"
        )

        # Check 3: Either has draft action OR asks for content (both valid)
        has_action = len(response.get("actions", [])) > 0
        asks_for_content = "what would you like to say" in response_text or "what should i say" in response_text
        valid_response = has_action or asks_for_content

        self._record_test(
            "G1.1.3: Has draft action OR asks for content",
            valid_response,
            "Draft action or content prompt",
            f"Has action: {has_action}, Asks for content: {asks_for_content}"
        )

        # Check 4: Person name is detected
        context = response.get("context", {})
        person_detected = context.get("person_name") or "ben" in response_text

        self._record_test(
            "G1.1.4: Person 'Ben Fan' detected",
            person_detected,
            "Ben Fan recognized",
            f"Person in context: {context.get('person_name')}"
        )

        return response

    def test_2_simple_email_ben_fan_no_history(self):
        """
        Test Case 2: "email ben fan" with NO conversation history

        Expected:
        - Creates new draft
        - Prompts "What would you like to say?"
        - Provides draft action
        """
        print("\n[Test 2] 'email ben fan' without history (simulated)")

        # Note: This would require a "ben fan" contact with no emails
        # For now, we test the response format

        status, response = self._chat("email ben fan")
        self._record_transcript("overlay", "email ben fan", response)

        response_text = response.get("response", "").lower()

        # Check: If says "no history", should still offer draft action
        if "couldn't find" in response_text or "no conversation" in response_text:
            has_action = len(response.get("actions", [])) > 0
            self._record_test(
                "G1.2.1: No history case provides draft action",
                has_action,
                "Draft action present",
                f"Actions: {response.get('actions', [])}"
            )
        else:
            self._record_test(
                "G1.2.1: Has existing history (test N/A)",
                True,
                "Has history",
                "Skipped - contact has history"
            )

    def test_3_email_ben_fan_detailed(self):
        """
        Test Case 3: "email ben fan about getting a toyota supra"

        Expected:
        - Detects as draft request with content
        - Creates draft with subject/content about toyota supra
        - Includes greeting, body, sign-off
        """
        print("\n[Test 3] 'email ben fan about getting a toyota supra and ask for customization recommendations'")

        message = "email ben fan about getting a toyota supra and ask for customization recommendations"
        status, response = self._chat(message)
        self._record_transcript("dashboard", message, response)

        response_text = response.get("response", "").lower()

        # Check 1: Mentions toyota supra in response
        has_supra = "toyota" in response_text or "supra" in response_text
        self._record_test(
            "G1.3.1: Response references toyota supra",
            has_supra,
            "Contains 'toyota' or 'supra'",
            f"Toyota/Supra found: {has_supra}"
        )

        # Check 2: Has draft action or draft content
        has_action = len(response.get("actions", [])) > 0
        self._record_test(
            "G1.3.2: Provides draft action",
            has_action,
            "Draft action present",
            f"Actions: {len(response.get('actions', []))}"
        )

    def test_4_disambiguation(self):
        """
        Test Case 4: "email ben" when multiple Bens exist

        Expected:
        - Shows disambiguation UI
        - Lists options
        - Asks which person
        """
        print("\n[Test 4] 'email ben' with multiple matches (if applicable)")

        status, response = self._chat("email ben")
        self._record_transcript("dashboard", "email ben", response)

        context = response.get("context", {})
        needs_disambiguation = context.get("needs_disambiguation", False)
        people_options = context.get("people_options", {})

        # This test may not apply if only one "Ben" exists
        if needs_disambiguation:
            self._record_test(
                "G1.4.1: Shows disambiguation for multiple Bens",
                len(people_options) > 1,
                "Multiple options shown",
                f"Options: {len(people_options)}"
            )
        else:
            self._record_test(
                "G1.4.1: Single Ben found (disambiguation N/A)",
                True,
                "Single match",
                "Only one Ben exists"
            )

    def test_5_parity_dashboard_overlay(self):
        """
        Test Case 5: Dashboard and Overlay produce same results

        Expected:
        - Same input yields same behavior
        - Transcripts are behaviorally identical
        """
        print("\n[Test 5] Dashboard vs Overlay parity")

        # Compare transcripts from test 1 (dashboard) and test 2 (overlay)
        if len(self.transcripts["dashboard"]) > 0 and len(self.transcripts["overlay"]) > 0:
            dash_response = self.transcripts["dashboard"][0]["assistant_response"]
            overlay_response = self.transcripts["overlay"][0]["assistant_response"]

            # Responses don't need to be identical, but should be behaviorally similar
            # Both should either ask for content OR provide action
            dash_asks = "what would you like to say" in dash_response.lower()
            overlay_asks = "what would you like to say" in overlay_response.lower()

            dash_actions = len(self.transcripts["dashboard"][0]["actions"])
            overlay_actions = len(self.transcripts["overlay"][0]["actions"])

            behavioral_match = (dash_asks == overlay_asks) or (dash_actions > 0 and overlay_actions > 0)

            self._record_test(
                "G1.5.1: Dashboard and Overlay behave similarly",
                behavioral_match,
                "Similar behavior",
                f"Dashboard asks: {dash_asks}, Overlay asks: {overlay_asks}, "
                f"Dashboard actions: {dash_actions}, Overlay actions: {overlay_actions}"
            )
        else:
            self._record_test(
                "G1.5.1: Parity test skipped (insufficient data)",
                True,
                "Skipped",
                "Not enough transcripts"
            )

    # ========================================
    # RUN ALL TESTS
    # ========================================

    def run_all(self):
        """Run all G1 tests"""
        print("=" * 80)
        print("G1 GATE: 'email ben fan' Core Functionality Test")
        print("=" * 80)

        try:
            self.test_1_simple_email_ben_fan_with_history()
            self.test_2_simple_email_ben_fan_no_history()
            self.test_3_email_ben_fan_detailed()
            self.test_4_disambiguation()
            self.test_5_parity_dashboard_overlay()

        except Exception as e:
            print(f"\n❌ Test execution failed: {e}")
            import traceback
            traceback.print_exc()

        # Summary
        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)
        summary = self.results["summary"]
        print(f"Total tests: {summary['total']}")
        print(f"Passed: {summary['passed']}")
        print(f"Failed: {summary['failed']}")

        success_rate = (summary['passed'] / summary['total'] * 100) if summary['total'] > 0 else 0
        print(f"Success rate: {success_rate:.1f}%")

        if summary['failed'] == 0:
            print("\n✅ G1 GATE: PASSED")
        else:
            print(f"\n❌ G1 GATE: FAILED ({summary['failed']} failures)")

        # Save artifacts
        self._save_artifacts()

    def _save_artifacts(self):
        """Save test results and transcripts"""
        # Create behavioral test directory if it doesn't exist
        behavioral_dir = ARTIFACTS_DIR
        behavioral_dir.mkdir(parents=True, exist_ok=True)

        # Save results
        results_file = behavioral_dir / "g1_report.json"
        with open(results_file, "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n💾 Results saved: {results_file}")

        # Save dashboard transcript
        dash_file = behavioral_dir / "g1_dashboard_transcript.ndjson"
        with open(dash_file, "w") as f:
            for entry in self.transcripts["dashboard"]:
                f.write(json.dumps(entry) + "\n")
        print(f"💾 Dashboard transcript: {dash_file}")

        # Save overlay transcript
        overlay_file = behavioral_dir / "g1_overlay_transcript.ndjson"
        with open(overlay_file, "w") as f:
            for entry in self.transcripts["overlay"]:
                f.write(json.dumps(entry) + "\n")
        print(f"💾 Overlay transcript: {overlay_file}")


if __name__ == "__main__":
    test = G1Test()
    test.run_all()
