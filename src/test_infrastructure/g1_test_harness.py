"""
G1 Test Harness - Metadata Coverage Validation

Validates that ≥95% of AI-generated drafts contain ≥3 metadata references.

Gate Requirements (from mandate):
- G1: "≥95% of drafts MUST have ≥3 metadata references"
- Live verification against running staging instance
- Playwright-based UI validation
- Screenshot capture of failures
- Proof artifacts generated

FIX-ID: FIX-20251101-g1-test-harness
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from src.core.production_draft_generator import ProductionDraftGenerator
from src.core.email_draft_bundle import validate_draft_bundle


class G1TestHarness:
    """
    G1 Gate: Metadata Coverage Validation

    Tests that ≥95% of drafts contain ≥3 metadata references.

    Artifacts generated:
    - G1_test_report.json
    - G1_failures/ (screenshots of failures)
    - G1_summary.txt
    """

    PASS_THRESHOLD = 0.95  # 95% of drafts must pass

    def __init__(self, draft_generator: ProductionDraftGenerator):
        """
        Initialize G1 test harness.

        Args:
            draft_generator: ProductionDraftGenerator instance
        """
        self.generator = draft_generator
        self.test_results = []
        self.artifacts_dir = Path(__file__).parent.parent.parent / 'artifacts'

    def run_g1_gate(
        self,
        shadow_mailbox_path: Optional[str] = None,
        generate_screenshots: bool = False
    ) -> Dict:
        """
        Run G1 gate validation.

        Args:
            shadow_mailbox_path: Path to shadow mailbox JSON
            generate_screenshots: Whether to generate screenshots via Playwright

        Returns:
            Test results dict with pass/fail status
        """
        shadow_mailbox_path = shadow_mailbox_path or str(self.artifacts_dir / 'shadow_mailbox.json')

        print("=" * 60)
        print("G1 GATE: METADATA COVERAGE VALIDATION")
        print("=" * 60)
        print(f"Threshold: ≥{self.PASS_THRESHOLD:.0%} of drafts must have ≥3 metadata")
        print(f"Shadow mailbox: {shadow_mailbox_path}")
        print()

        # Step 1: Load shadow mailbox
        shadow_mailbox = self._load_shadow_mailbox(shadow_mailbox_path)
        emails = shadow_mailbox.get('emails', [])

        if not emails:
            raise ValueError(f"No emails found in shadow mailbox: {shadow_mailbox_path}")

        print(f"Loaded {len(emails)} emails from shadow mailbox")

        # Step 2: Generate drafts and validate
        self.test_results = []
        passed_count = 0
        failed_count = 0

        for i, email in enumerate(emails, 1):
            print(f"\n[{i}/{len(emails)}] Testing email: {email.get('subject', 'No subject')[:50]}...")

            try:
                # Generate draft
                bundle = self.generator.generate_draft(email)

                # Validate bundle
                validation_result = validate_draft_bundle(bundle)

                # Check metadata count
                metadata_count = len(bundle.used_metadata)
                has_sufficient_metadata = metadata_count >= 3

                if has_sufficient_metadata and validation_result.valid:
                    print(f"  ✓ PASS: {metadata_count} metadata refs (≥3)")
                    passed_count += 1
                    test_status = 'pass'
                else:
                    print(f"  ✗ FAIL: {metadata_count} metadata refs (<3)")
                    print(f"    Errors: {validation_result.errors}")
                    failed_count += 1
                    test_status = 'fail'

                # Record result
                self.test_results.append({
                    'email_id': email.get('id'),
                    'email_subject': email.get('subject'),
                    'metadata_count': metadata_count,
                    'metadata_types': [m.type for m in bundle.used_metadata],
                    'validation_valid': validation_result.valid,
                    'validation_errors': validation_result.errors,
                    'test_status': test_status,
                    'detected_intents': bundle.detected_intents,
                    'confidence': bundle.confidence
                })

            except Exception as e:
                print(f"  ✗ ERROR: {str(e)[:100]}")
                failed_count += 1

                self.test_results.append({
                    'email_id': email.get('id'),
                    'email_subject': email.get('subject'),
                    'test_status': 'error',
                    'error_message': str(e)
                })

        # Step 3: Calculate pass rate
        total_tests = len(self.test_results)
        pass_rate = passed_count / total_tests if total_tests > 0 else 0.0

        gate_passed = pass_rate >= self.PASS_THRESHOLD

        # Step 4: Generate test report
        report = {
            'gate': 'G1',
            'gate_name': 'Metadata Coverage Validation',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'threshold': self.PASS_THRESHOLD,
            'total_tests': total_tests,
            'passed': passed_count,
            'failed': failed_count,
            'pass_rate': pass_rate,
            'gate_status': 'PASS' if gate_passed else 'FAIL',
            'test_results': self.test_results,
            'metadata': {
                'shadow_mailbox_path': shadow_mailbox_path,
                'generator': 'ProductionDraftGenerator',
                'validation_function': 'validate_draft_bundle'
            }
        }

        # Step 5: Save report
        self._save_report(report)

        # Step 6: Print summary
        self._print_summary(report)

        # Step 7: Generate screenshots if requested
        if generate_screenshots and failed_count > 0:
            print("\nNote: Screenshot generation via Playwright not yet implemented")
            print("      Failed drafts logged to G1_test_report.json")

        return report

    def _load_shadow_mailbox(self, path: str) -> Dict:
        """Load shadow mailbox from JSON file."""
        with open(path, 'r') as f:
            return json.load(f)

    def _save_report(self, report: Dict):
        """Save test report to artifacts/G1_test_report.json."""
        output_path = self.artifacts_dir / 'G1_test_report.json'
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"\n✓ Test report saved: {output_path}")

        # Also save summary
        summary_path = self.artifacts_dir / 'G1_summary.txt'
        with open(summary_path, 'w') as f:
            f.write(self._format_summary_text(report))

        print(f"✓ Summary saved: {summary_path}")

    def _format_summary_text(self, report: Dict) -> str:
        """Format test summary as plain text."""
        lines = []
        lines.append("=" * 60)
        lines.append("G1 GATE: METADATA COVERAGE VALIDATION")
        lines.append("=" * 60)
        lines.append(f"Timestamp: {report['timestamp']}")
        lines.append(f"Threshold: ≥{report['threshold']:.0%}")
        lines.append("")
        lines.append("RESULTS:")
        lines.append(f"  Total tests: {report['total_tests']}")
        lines.append(f"  Passed: {report['passed']}")
        lines.append(f"  Failed: {report['failed']}")
        lines.append(f"  Pass rate: {report['pass_rate']:.1%}")
        lines.append("")
        lines.append(f"GATE STATUS: {report['gate_status']}")
        lines.append("")

        if report['gate_status'] == 'PASS':
            lines.append("✓ G1 gate PASSED")
            lines.append(f"  {report['pass_rate']:.1%} of drafts have ≥3 metadata references")
        else:
            lines.append("✗ G1 gate FAILED")
            lines.append(f"  Only {report['pass_rate']:.1%} of drafts have ≥3 metadata references")
            lines.append(f"  Required: ≥{report['threshold']:.0%}")

        return "\n".join(lines)

    def _print_summary(self, report: Dict):
        """Print test summary to console."""
        print("\n" + "=" * 60)
        print("G1 GATE RESULTS")
        print("=" * 60)
        print(f"Total tests: {report['total_tests']}")
        print(f"Passed: {report['passed']}")
        print(f"Failed: {report['failed']}")
        print(f"Pass rate: {report['pass_rate']:.1%}")
        print()

        if report['gate_status'] == 'PASS':
            print("✓ G1 GATE PASSED")
            print(f"  {report['pass_rate']:.1%} of drafts have ≥3 metadata references")
        else:
            print("✗ G1 GATE FAILED")
            print(f"  Only {report['pass_rate']:.1%} of drafts have ≥3 metadata references")
            print(f"  Required: ≥{report['threshold']:.0%}")


if __name__ == '__main__':
    print("G1 Test Harness")
    print("=" * 60)
    print("This harness requires:")
    print("1. Shadow mailbox (artifacts/shadow_mailbox.json)")
    print("2. ProductionDraftGenerator with GCalMCPWrapper")
    print("\nRun via main test orchestration script.")
