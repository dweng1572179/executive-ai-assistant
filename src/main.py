#!/usr/bin/env python3
"""
Executive AI Assistant - Main Entry Point

This is the main application entry point. It initializes the assistant,
loads configuration, and starts the various services.
"""

import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def load_config():
    """Load configuration from environment variables."""
    from dotenv import load_dotenv

    env_path = project_root / "config" / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✓ Loaded configuration from {env_path}")
    else:
        print(f"⚠ No .env file found at {env_path}")
        print("  Copy config/env.example to config/.env and configure it.")
        return False

    return True


def main():
    """Main application entry point."""
    print("=" * 60)
    print("Executive AI Assistant - Starting...")
    print("=" * 60)

    # Load configuration
    if not load_config():
        print("\n❌ Configuration not found. Exiting.")
        return 1

    # TODO: Initialize components
    # - Email adapter (Gmail/O365)
    # - Calendar adapter (Google Calendar/O365)
    # - Rules engine
    # - Learning module
    # - UI overlay

    print("\n🚀 Executive AI Assistant initialized successfully!")
    print("\nNext steps:")
    print("  1. Implement email adapter (src/adapters/email_adapter.py)")
    print("  2. Implement calendar adapter (src/adapters/calendar_adapter.py)")
    print("  3. Build rules engine (src/core/rules_engine.py)")
    print("  4. Create UI overlay (src/ui/overlay.py)")
    print("  5. Implement learning module (src/core/learning.py)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
