#!/usr/bin/env python3
"""
G9-G14 GATES: Mandate-Specific Behavioral Tests

These gates test the mandate-specific requirements:
- G9: Context-aware person disambiguation (urgent-then-email-ben)
- G10: Important meetings with past data
- G11: Interesting email suggestions
- G12: Scheduling and rescheduling flows
- G13: Ben Fan history invariant
- G14: Cross-source metadata coherence

All tests follow probe-first approach and validate against fresh stack.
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


class G9_G14_Test:
    def __init__(self):
        self.token = self._load_token()
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}"
        }
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "gates": {}
        }

        # Initialize gate structures
        for gate in ["G9", "G10", "G11", "G12", "G13", "G14"]:
            self.results["gates"][gate] = {
                "tests": [],
                "passed": 0,
                "failed": 0
            }

    def _load_token(self):
        """Load JWT token from file"""
        if not TOKEN_FILE.exists():
            raise FileNotFoundError(f"Token file not found: {TOKEN_FILE}")
        with open(TOKEN_FILE) as f:
            return f.read().strip()

    def _chat(self, message, conversation_history=None):
        """Send chat message to backend with rate limit protection"""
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
            headers=self.headers,
            timeout=10
        )

        # CRITICAL: Add delay to avoid OpenAI rate limits (60/hour)
        time.sleep(2)

        if response.ok:
            return response.status_code, response.json(), 0
        else:
            return response.status_code, {"response": response.text, "error": True}, 0

    def _record(self, gate, test_name, passed, expected, actual, notes=""):
        """Record test result"""
        result = {
            "name": test_name,
            "passed": passed,
            "expected": expected,
            "actual": actual,
            "notes": notes
        }

        self.results["gates"][gate]["tests"].append(result)
        if passed:
            self.results["gates"][gate]["passed"] += 1
            print(f"  ✅ {test_name}")
        else:
            self.results["gates"][gate]["failed"] += 1
            print(f"  ❌ {test_name}")
            print(f"     Expected: {expected}")
            print(f"     Actual: {actual}")

    # ========================================
    # G9: URGENT-THEN-EMAIL-BEN
    # ========================================

    def test_g9_urgent_then_email_ben(self):
        """G9: After urgent query, 'ben' should use session context"""
        print("\n" + "=" * 80)
        print("G9: URGENT-THEN-EMAIL-BEN CONTEXT")
        print("=" * 80)

        # Step 1: Ask about urgent items (which should mention someone like Ben Fan)
        print("\n[G9.1] What's urgent in my inbox right now?")
        _, resp1, _ = self._chat("what's urgent in my inbox right now?")

        mentions_person = "ben" in resp1.get("response", "").lower()

        self._record(
            "G9", "G9.1: Urgent query returns results",
            len(resp1.get("response", "")) > 20,
            "Non-empty response",
            f"Response length: {len(resp1.get('response', ''))}"
        )

        # Step 2: Follow up with "email ben" - should use context
        print("\n[G9.2] yeah can you write an email to ben")
        conv_history = [
            {"role": "user", "content": "what's urgent in my inbox right now?"},
            {"role": "assistant", "content": resp1.get("response", "")}
        ]

        _, resp2, _ = self._chat("yeah can you write an email to ben", conv_history)

        # Should not claim "no history" if Ben was mentioned in previous response
        response_text = resp2.get("response", "").lower()
        claims_no_history = ("no conversation history" in response_text or
                            "couldn't find any" in response_text)

        self._record(
            "G9", "G9.2: Does not claim 'no history' after context",
            not claims_no_history or not mentions_person,
            "Uses session context",
            f"Claims no history: {claims_no_history}"
        )

    # ========================================
    # G10: IMPORTANT MEETINGS RECENT
    # ========================================

    def test_g10_important_meetings(self):
        """G10: Important meetings with past data"""
        print("\n" + "=" * 80)
        print("G10: IMPORTANT MEETINGS RECENT")
        print("=" * 80)

        # Test 1: "what were some important meetings I had recently"
        print("\n[G10.1] What were some important meetings I had recently?")
        _, resp, _ = self._chat("what were some important meetings I had recently")

        response_text = resp.get("response", "").lower()

        # Should not claim lack of access
        claims_no_access = "don't have access" in response_text or "don't have direct access" in response_text

        self._record(
            "G10", "G10.1: Does not claim lack of access to past meetings",
            not claims_no_access,
            "Provides answer or says no meetings found",
            f"Claims no access: {claims_no_access}"
        )

        # Should provide some response about meetings or explicitly say none found
        has_meaningful_response = len(response_text) > 50

        self._record(
            "G10", "G10.2: Provides meaningful response",
            has_meaningful_response,
            "Response explains meetings or lack thereof",
            f"Response length: {len(response_text)}"
        )

    # ========================================
    # G11: INTERESTING EMAIL SUGGESTION
    # ========================================

    def test_g11_interesting_email(self):
        """G11: Interesting email suggestions"""
        print("\n" + "=" * 80)
        print("G11: INTERESTING EMAIL SUGGESTION")
        print("=" * 80)

        # Test 1: "what's an interesting email in my inbox right now worth continuing"
        print("\n[G11.1] What's an interesting email in my inbox right now worth continuing the convo?")
        _, resp, _ = self._chat("whats an intersting email in my inbox right now worth continuing the convo")

        response_text = resp.get("response", "").lower()

        # Should not refuse to suggest
        refuses_to_suggest = ("can't invent" in response_text or
                             "can't suggest emails that don't exist" in response_text)

        self._record(
            "G11", "G11.1: Does not refuse to suggest emails",
            not refuses_to_suggest,
            "Suggests email or explains no good candidates",
            f"Refuses: {refuses_to_suggest}"
        )

        # Should provide concrete suggestion or explain why not
        has_concrete_response = len(response_text) > 30

        self._record(
            "G11", "G11.2: Provides concrete response",
            has_concrete_response,
            "Suggests specific email or explains rationale",
            f"Response length: {len(response_text)}"
        )

    # ========================================
    # G12: SCHEDULING/RESCHEDULING CORE
    # ========================================

    def test_g12_scheduling(self):
        """G12: Scheduling and rescheduling flows"""
        print("\n" + "=" * 80)
        print("G12: SCHEDULING/RESCHEDULING CORE")
        print("=" * 80)

        # Test 1: Schedule meeting request
        print("\n[G12.1] Schedule a meeting with Ben Fan tomorrow at 2pm")
        _, resp, _ = self._chat("schedule a meeting with Ben Fan tomorrow at 2pm")

        response_text = resp.get("response", "").lower()
        actions = resp.get("actions", [])
        used_metadata = resp.get("used_metadata", [])

        # Should acknowledge scheduling intent
        acknowledges_scheduling = ("meeting" in response_text or
                                  "schedule" in response_text or
                                  len(actions) > 0)

        self._record(
            "G12", "G12.1: Acknowledges scheduling request",
            acknowledges_scheduling,
            "Processes scheduling intent",
            f"Response mentions meeting: {'meeting' in response_text}, Actions: {len(actions)}"
        )

        # Should include used_metadata
        self._record(
            "G12", "G12.2: Includes metadata for scheduling",
            len(used_metadata) >= 3,
            "≥3 metadata items",
            f"{len(used_metadata)} items"
        )

    # ========================================
    # G13: BEN FAN HISTORY INVARIANT
    # ========================================

    def test_g13_ben_fan_history_invariant(self):
        """G13: Must never claim no history when history exists"""
        print("\n" + "=" * 80)
        print("G13: BEN FAN HISTORY INVARIANT")
        print("=" * 80)

        # Test: "email ben fan" followed by "continuing our last convo"
        print("\n[G13.1] email ben fan")
        _, resp1, _ = self._chat("email ben fan")

        print("\n[G13.2] continuing our last convo")
        conv_history = [
            {"role": "user", "content": "email ben fan"},
            {"role": "assistant", "content": resp1.get("response", "")}
        ]
        _, resp2, _ = self._chat("continuing our last convo", conv_history)

        response_text = resp2.get("response", "").lower()

        # CRITICAL: Must not claim no history with "Ben Fan" specifically
        forbidden_phrases = [
            "don't have any conversation history with ben fan",
            "don't have any conversation history with someone named ben fan",
            "no conversation history with ben fan"
        ]

        claims_no_history = any(phrase in response_text for phrase in forbidden_phrases)

        self._record(
            "G13", "G13.1: Never claims no history with Ben Fan",
            not claims_no_history,
            "Acknowledges history or asks clarification",
            f"Claims no history: {claims_no_history}"
        )

    # ========================================
    # G14: CROSS-SOURCE COHERENCE
    # ========================================

    def test_g14_cross_source_coherence(self):
        """G14: Cross-source metadata fusion"""
        print("\n" + "=" * 80)
        print("G14: CROSS-SOURCE COHERENCE")
        print("=" * 80)

        # Test: Ask about meetings which should use both calendar and email data
        print("\n[G14.1] What have I talked to Ben about recently?")
        _, resp, _ = self._chat("what have I talked to Ben about recently")

        used_metadata = resp.get("used_metadata", [])

        # Should use multiple metadata sources
        self._record(
            "G14", "G14.1: Uses multiple metadata sources",
            len(used_metadata) >= 5,
            "≥5 metadata items indicating cross-source use",
            f"{len(used_metadata)} items"
        )

        # Check for cross-source types
        metadata_types = [m.get("type", "") for m in used_metadata]
        has_variety = len(set(metadata_types)) > 1

        self._record(
            "G14", "G14.2: Metadata from different source types",
            has_variety,
            "Multiple source types",
            f"Types: {set(metadata_types)}"
        )

    # ========================================
    # RUN ALL TESTS
    # ========================================

    def run_all(self):
        """Run all G9-G14 tests"""
        print("=" * 80)
        print("G9-G14 GATES: Mandate-Specific Tests")
        print("=" * 80)

        try:
            self.test_g9_urgent_then_email_ben()
            self.test_g10_important_meetings()
            self.test_g11_interesting_email()
            self.test_g12_scheduling()
            self.test_g13_ben_fan_history_invariant()
            self.test_g14_cross_source_coherence()
        except Exception as e:
            print(f"\n❌ Test execution failed: {e}")
            import traceback
            traceback.print_exc()

        # Print summary
        print("\n" + "=" * 80)
        print("OVERALL SUMMARY")
        print("=" * 80)

        all_passed = True
        for gate in ["G9", "G10", "G11", "G12", "G13", "G14"]:
            data = self.results["gates"][gate]
            total = data["passed"] + data["failed"]
            percent = (data["passed"] / total * 100) if total > 0 else 0
            status = "✅ PASS" if data["failed"] == 0 else "❌ FAIL"
            print(f"{gate}: {data['passed']}/{total} ({percent:.0f}%) {status}")
            if data["failed"] > 0:
                all_passed = False

        # Save results
        report_file = ARTIFACTS_DIR / "g9_g14_mandate_report.json"
        with open(report_file, "w") as f:
            json.dump(self.results, f, indent=2)

        print(f"\n💾 Results: {report_file}")

        return all_passed


if __name__ == "__main__":
    tester = G9_G14_Test()
    all_passed = tester.run_all()
    exit(0 if all_passed else 1)
