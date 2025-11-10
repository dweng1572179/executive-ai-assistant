#!/usr/bin/env python3
"""
Run G3 Gate - RSVP/Scheduling Validation

Validates that ≥95% of RSVP/scheduling actions are correctly handled.

FIX-ID: FIX-20251101-run-g3-gate
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Load environment variables
env_path = project_root / 'config' / '.env'
load_dotenv(env_path)

from src.adapters.calendar_adapter import GoogleCalendarAdapter
from src.mcps.gcal_mcp_wrapper import GCalMCPWrapper
from src.core.production_draft_generator import ProductionDraftGenerator
from src.test_infrastructure.g3_test_harness import G3TestHarness


def main():
    print("=" * 60)
    print("G3 GATE EXECUTION")
    print("=" * 60)
    print()
    print("This will test that ≥95% of RSVP/scheduling are correctly handled.")
    print("Requires: artifacts/shadow_mailbox.json")
    print()

    # Check if shadow mailbox exists
    shadow_mailbox_path = project_root / 'artifacts' / 'shadow_mailbox.json'

    if not shadow_mailbox_path.exists():
        print("❌ ERROR: Shadow mailbox not found at artifacts/shadow_mailbox.json")
        print()
        print("Please run: python generate_shadow_mailbox.py")
        sys.exit(1)

    print("✓ Shadow mailbox found")
    print()

    try:
        # Get credentials from environment
        client_id = os.getenv('GOOGLE_CALENDAR_CLIENT_ID')
        client_secret = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET')
        refresh_token = os.getenv('GOOGLE_CALENDAR_REFRESH_TOKEN')

        if not all([client_id, client_secret, refresh_token]):
            raise ValueError("Missing Google Calendar credentials in config/.env")

        # Initialize components
        print("Initializing Google Calendar MCP Wrapper...")
        gcal_wrapper = GCalMCPWrapper(
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=refresh_token
        )

        print("Initializing Production Draft Generator...")
        generator = ProductionDraftGenerator(gcal_wrapper)

        print("Initializing G3 Test Harness...")
        harness = G3TestHarness(generator, gcal_wrapper)

        print()
        print("Running G3 gate validation (read-only mode)...")
        print()

        # Run G3 gate
        report = harness.run_g3_gate(
            shadow_mailbox_path=str(shadow_mailbox_path),
            skip_calendar_actions=True  # Read-only validation
        )

        # Handle skip case
        if report.get('gate_status') == 'SKIPPED':
            print("\n⚠️  G3 GATE SKIPPED")
            print(f"   Reason: {report.get('reason')}")
            print()
            print("Note: Shadow mailbox needs RSVP/scheduling emails to test G3 gate")
            sys.exit(0)

        # Print final result
        print("\n" + "=" * 60)
        print("G3 GATE FINAL RESULT")
        print("=" * 60)

        if report['gate_status'] == 'PASS':
            print("✅ G3 GATE PASSED")
            print(f"   {report['pass_rate']:.1%} of RSVP/scheduling correctly handled")
            print(f"   Threshold: ≥{report['threshold']:.0%}")
            print()
            print("Artifacts generated:")
            print("  - artifacts/G3_test_report.json")
            print("  - artifacts/G3_summary.txt")
            sys.exit(0)
        else:
            print("❌ G3 GATE FAILED")
            print(f"   Only {report['pass_rate']:.1%} of RSVP/scheduling correctly handled")
            print(f"   Required: ≥{report['threshold']:.0%}")
            print()
            print("Review failures in: artifacts/G3_test_report.json")
            sys.exit(1)

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
