#!/usr/bin/env python3
"""
Test runner for Python backend unit tests.

Runs all unit tests in tests/python_unit/ directory and generates
coverage report.

Usage:
    python run_python_tests.py              # Run all tests
    python run_python_tests.py --verbose    # Run with verbose output
    python run_python_tests.py --coverage   # Run with coverage report
    python run_python_tests.py --module auth  # Run specific test module
"""

import sys
import os
import argparse
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def run_tests(verbose=False, coverage=False, module=None):
    """
    Run pytest tests.

    Args:
        verbose: Enable verbose output
        coverage: Generate coverage report
        module: Specific test module to run (e.g., 'auth', 'validation')
    """
    try:
        import pytest
    except ImportError:
        print("❌ pytest not installed. Run: pip install pytest pytest-cov")
        return 1

    # Build pytest arguments
    args = []

    # Test path
    if module:
        test_file = project_root / f"tests/python_unit/test_{module}.py"
        if not test_file.exists():
            print(f"❌ Test module not found: {test_file}")
            return 1
        args.append(str(test_file))
    else:
        args.append(str(project_root / "tests/python_unit"))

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
            "--cov-report=html:test-results/coverage_python"
        ])

    # Additional options
    args.extend([
        "--tb=short",  # Shorter traceback format
        "-W", "ignore::DeprecationWarning",  # Ignore deprecation warnings
    ])

    print("🧪 Running Python backend unit tests...")
    print(f"   Command: pytest {' '.join(args)}\n")

    # Run pytest
    exit_code = pytest.main(args)

    if exit_code == 0:
        print("\n✅ All tests passed!")
        if coverage:
            print(f"📊 Coverage report: test-results/coverage_python/index.html")
    else:
        print(f"\n❌ Tests failed with exit code: {exit_code}")

    return exit_code


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run Python backend unit tests",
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

    parser.add_argument(
        "-m", "--module",
        type=str,
        choices=["auth", "validation", "token_budget", "retry", "email_adapter", "calendar_adapter", "elite_drafter"],
        help="Run specific test module"
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available test modules"
    )

    args = parser.parse_args()

    if args.list:
        print("Available test modules:")
        print("  - auth:            JWT authentication tests")
        print("  - validation:      Input validation tests")
        print("  - token_budget:    Token budget optimization tests")
        print("  - retry:           Retry logic tests")
        print("  - email_adapter:   Gmail adapter tests")
        print("  - calendar_adapter: Calendar adapter tests")
        print("  - elite_drafter:   Elite Drafter orchestrator tests")
        return 0

    return run_tests(
        verbose=args.verbose,
        coverage=args.coverage,
        module=args.module
    )


if __name__ == "__main__":
    sys.exit(main())
