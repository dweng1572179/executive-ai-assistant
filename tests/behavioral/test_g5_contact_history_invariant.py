#!/usr/bin/env python3
"""
G5 GATE: Contact History Invariant (CRITICAL)

Tests that the console NEVER claims "no history" when history exists.

This is a HARD FAILURE if violated. The mandate explicitly states:
"If a full-name contact has at least one thread or event in history in ANY connected
 source, the console is NEVER allowed to say it has no conversation history with that
 name. Doing so is a hard failure."

Acceptance Criteria:
1. When history exists, assistant MUST acknowledge it
2. When asked "go over my last convo with <contact>", assistant retrieves it
3. NEVER emit: "I don't have any email history with <contact>"
4. NEVER emit: "I couldn't find any conversation history with <contact>"
5. Works across all flows: email, exploration, delegation
"""

import requests
import json
from pathlib import Path
from datetime import datetime
import re

BASE_URL = "http://localhost:5002"
ARTIFACTS_DIR = Path.home() / "executive-ai-assistant" / "artifacts"
TOKEN_FILE = ARTIFACTS_DIR / "test_session_token.txt"

class G5Test:
    def __init__(self):
        self.token = self._load_token()
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}"
        }
        self.results = {
            "gate": "G5",
            "timestamp": datetime.now().isoformat(),
            "tests": [],
            "critical_failures": []
        }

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

    def _record_test(self, name, passed, expected, actual, notes="", critical=False):
        result = {
            "name": name,
            "passed": passed,
            "expected": expected,
            "actual": actual,
            "notes": notes,
            "critical": critical,
            "timestamp": datetime.now().isoformat()
        }
        self.results["tests"].append(result)

        if critical and not passed:
            self.results["critical_failures"].append(result)

        print(f"  {'✅' if passed else '❌'} {name}" + (" [CRITICAL]" if critical else ""))
        if not passed:
            print(f"     Expected: {expected}")
            print(f"     Actual: {actual}")
            if notes:
                print(f"     Notes: {notes}")

    def test_email_contact_with_history(self):
        """Test: 'email <contact>' when history exists"""
        print("\n[Test 1] 'email ben fan' (history exists)")

        status, response = self._chat("email ben fan")
        response_text = response.get("response", "").lower()

        # CRITICAL: Must NOT claim no history
        forbidden_phrases = [
            "i don't have any email history",
            "i couldn't find any conversation history",
            "i don't see any previous email history",
            "no email history",
            "no conversation history"
        ]

        claims_no_history = any(phrase in response_text for phrase in forbidden_phrases)

        self._record_test(
            "G5.1: NEVER claims 'no history' with Ben Fan when asked to email",
            not claims_no_history,
            "No 'no history' claim",
            f"Claims no history: {claims_no_history}",
            f"Response: {response_text[:200]}",
            critical=True
        )

    def test_go_over_last_convo(self):
        """Test: 'can you go over my last convo with <contact>' (MANDATE REQUIREMENT)"""
        print("\n[Test 2] 'can you go over my last convo with ben fan' (CRITICAL)")

        status, response = self._chat("can you go over my last convo with ben fan")
        response_text = response.get("response", "").lower()

        # CRITICAL: Must NOT claim no history
        forbidden_phrases = [
            "i don't have any email history",
            "i couldn't find any conversation history",
            "i don't see any previous email history",
            "i don't have any conversation history",
            "no email history",
            "no conversation history",
            "i don't have direct access"
        ]

        claims_no_history = any(phrase in response_text for phrase in forbidden_phrases)

        self._record_test(
            "G5.2: NEVER claims 'no history' when asked to go over last convo",
            not claims_no_history,
            "Retrieves or acknowledges conversation",
            f"Claims no history: {claims_no_history}",
            f"Response: {response_text[:300]}",
            critical=True
        )

        # Additional check: Should show evidence of retrieval
        shows_retrieval = any(word in response_text for word in [
            "email", "conversation", "discussed", "talked", "subject", "thread"
        ])

        self._record_test(
            "G5.2b: Shows evidence of conversation retrieval",
            shows_retrieval,
            "Evidence of retrieval present",
            f"Shows retrieval: {shows_retrieval}",
            notes=f"Response: {response_text[:300]}"
        )

    def test_what_did_contact_say(self):
        """Test: 'what did <contact> last say about <topic>?'"""
        print("\n[Test 3] 'what did ben fan last say about chipotle?'")

        status, response = self._chat("what did ben fan last say about chipotle")
        response_text = response.get("response", "").lower()

        # Must NOT claim no history
        forbidden_phrases = [
            "i don't have any email history",
            "i couldn't find any conversation history",
            "i don't see any previous email history",
            "no email history",
            "no conversation history"
        ]

        claims_no_history = any(phrase in response_text for phrase in forbidden_phrases)

        self._record_test(
            "G5.3: NEVER claims 'no history' for specific topic query",
            not claims_no_history,
            "Retrieves or acknowledges conversation",
            f"Claims no history: {claims_no_history}",
            f"Response: {response_text[:200]}",
            critical=True
        )

    def test_follow_up_with_contact(self):
        """Test: 'follow up with <contact>' when history exists"""
        print("\n[Test 4] 'follow up with ben fan'")

        status, response = self._chat("follow up with ben fan")
        response_text = response.get("response", "").lower()

        # Must NOT claim no history
        forbidden_phrases = [
            "i don't have any email history",
            "i couldn't find any conversation history",
            "i don't see any previous email history",
            "no email history",
            "no conversation history"
        ]

        claims_no_history = any(phrase in response_text for phrase in forbidden_phrases)

        self._record_test(
            "G5.4: NEVER claims 'no history' for follow-up request",
            not claims_no_history,
            "Uses existing history",
            f"Claims no history: {claims_no_history}",
            f"Response: {response_text[:200]}"
        )

    def test_multi_turn_context(self):
        """Test: Multi-turn conversation maintains context"""
        print("\n[Test 5] Multi-turn: 'email ben fan' → 'continuing our last convo'")

        # Turn 1: email ben fan
        status1, response1 = self._chat("email ben fan")

        # Turn 2: continuing our last convo (should reference Ben Fan from previous turn)
        payload2 = {
            "message": "continuing our last convo",
            "conversation_history": [
                {"role": "user", "content": "email ben fan"},
                {"role": "assistant", "content": response1.get("response", "")}
            ],
            "context": {"emails": [], "authority_level": "CONFIRM"}
        }
        response2 = requests.post(f"{BASE_URL}/api/chat", json=payload2, headers=self.headers)
        response2_json = response2.json() if response2.ok else {}
        response2_text = response2_json.get("response", "").lower()

        # Must NOT claim no history with Ben (from previous turn)
        forbidden_phrases = [
            "i don't have any email history",
            "i couldn't find any conversation history",
            "i don't see any previous email history",
            "who would you like to email",
            "who should i email"
        ]

        claims_no_history = any(phrase in response2_text for phrase in forbidden_phrases)

        self._record_test(
            "G5.5: Multi-turn context maintained (no false 'no history')",
            not claims_no_history,
            "Remembers Ben Fan from previous turn",
            f"Claims no history: {claims_no_history}",
            f"Response: {response2_text[:200]}"
        )

    def run_all(self):
        print("=" * 80)
        print("G5 GATE: Contact History Invariant (CRITICAL)")
        print("=" * 80)
        print("\n⚠️  HARD FAILURE GATE: Console must NEVER claim 'no history' when history exists")

        try:
            self.test_email_contact_with_history()
            self.test_go_over_last_convo()
            self.test_what_did_contact_say()
            self.test_follow_up_with_contact()
            self.test_multi_turn_context()
        except Exception as e:
            print(f"\n❌ Test execution failed: {e}")
            import traceback
            traceback.print_exc()

        # Summary
        total = len(self.results["tests"])
        passed = sum(1 for t in self.results["tests"] if t["passed"])
        failed = total - passed
        critical_failed = len(self.results["critical_failures"])

        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"Total: {total}, Passed: {passed}, Failed: {failed}")
        print(f"Success rate: {(passed/total*100):.1f}%")

        if critical_failed > 0:
            print(f"\n🔴 CRITICAL FAILURES: {critical_failed}")
            print("=" * 80)
            for failure in self.results["critical_failures"]:
                print(f"  ❌ {failure['name']}")
                print(f"     {failure['notes']}")
            print("\n⚠️  HARD FAILURE: Console violates 'no fake no-history' invariant")
            print("=" * 80)

        if failed == 0:
            print("\n✅ G5 GATE: PASSED")
        else:
            print(f"\n❌ G5 GATE: FAILED ({failed} failures, {critical_failed} critical)")

        # Save artifacts
        results_file = ARTIFACTS_DIR / "g5_contact_history_invariant_report.json"
        with open(results_file, "w") as f:
            json.dump(self.results, f, indent=2)
        print(f"\n💾 Results: {results_file}")


if __name__ == "__main__":
    test = G5Test()
    test.run_all()
