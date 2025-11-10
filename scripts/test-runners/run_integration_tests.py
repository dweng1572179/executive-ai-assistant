#!/usr/bin/env python3
"""
Test runner for integration tests.

Runs integration tests that test full API stack including:
- Authentication flow
- Input validation
- Business logic
- External API mocking

Usage:
    python run_integration_tests.py              # Run all integration tests
    python run_integration_tests.py --verbose    # Run with verbose output
    python run_integration_tests.py --coverage   # Run with coverage report
"""

import sys
import os
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def run_tests(verbose=False, coverage=False):
    """
    Run pytest integration tests.

    Args:
        verbose: Enable verbose output
        coverage: Generate coverage report
    """
    try:
        import pytest
    except ImportError:
        print("❌ pytest not installed. Run: pip install pytest pytest-cov")
        return 1

    # Build pytest arguments
    args = []

    # Test path
    args.append(str(project_root / "tests/integration"))

    # Verbosity
    if verbose:
        args.append("-v")
    else:
        args.append("-q")

    # Coverage
    if coverage:
        args.extend([
            "--cov=src",
            "--cov-report=term-missing",
            "--cov-report=html:test-results/coverage_integration",
            "--cov-append"  # Append to existing coverage data
        ])

    # Additional options
    args.extend([
        "--tb=short",  # Shorter traceback format
        "-W", "ignore::DeprecationWarning",  # Ignore deprecation warnings
    ])

    print("🧪 Running integration tests...")
    print(f"   Command: pytest {' '.join(args)}\n")

    # Run pytest
    exit_code = pytest.main(args)

    if exit_code == 0:
        print("\n✅ All integration tests passed!")
        if coverage:
            print(f"📊 Coverage report: test-results/coverage_integration/index.html")
    else:
        print(f"\n❌ Integration tests failed with exit code: {exit_code}")

    return exit_code


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run integration tests",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )

    parser.add_argument(
        "-c", "--coverage",
        action="store_true",
        help="Generate coverage report"
    )

    args = parser.parse_args()

    return run_tests(
        verbose=args.verbose,
        coverage=args.coverage
    )


if __name__ == "__main__":
    sys.exit(main())
