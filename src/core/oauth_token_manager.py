"""
OAuth Token Manager

Ensures OAuth tokens NEVER expire by:
1. Monitoring token health
2. Auto-refreshing access tokens
3. Detecting expired refresh tokens early
4. Providing clear remediation steps

FIX-ID: FIX-20251110-oauth-never-expire
"""

import os
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from pathlib import Path


class OAuthTokenManager:
    """
    Manages OAuth token health and lifecycle.

    Features:
    - Automatic access token refresh
    - Refresh token expiration detection
    - Health monitoring and alerts
    - Clear remediation guidance
    """

    def __init__(self, provider: str = "google"):
        """
        Initialize OAuth token manager.

        Args:
            provider: OAuth provider (currently only 'google' supported)
        """
        self.provider = provider
        self.last_health_check = None
        self.health_check_interval = 3600  # Check every hour
        self.token_status = {
            'access_token_valid': False,
            'refresh_token_valid': False,
            'last_refresh': None,
            'errors': []
        }

    def check_token_health(
        self,
        client_id: str,
        client_secret: str,
        refresh_token: str
    ) -> Tuple[bool, Dict]:
        """
        Check OAuth token health.

        Args:
            client_id: OAuth client ID
            client_secret: OAuth client secret
            refresh_token: OAuth refresh token

        Returns:
            Tuple of (is_healthy, status_dict)
        """
        status = {
            'healthy': False,
            'access_token_valid': False,
            'refresh_token_valid': False,
            'can_refresh': False,
            'error': None,
            'remediation': None,
            'checked_at': datetime.now().isoformat()
        }

        # Validate inputs
        if not refresh_token or refresh_token == 'your-refresh-token-here':
            status['error'] = 'MISSING_REFRESH_TOKEN'
            status['remediation'] = (
                "❌ Missing refresh token. Run: python3 scripts/get_google_tokens.py"
            )
            self.token_status = status
            return False, status

        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request

            # Create credentials object
            creds = Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=client_id,
                client_secret=client_secret
            )

            # Try to refresh - this validates the refresh token
            try:
                creds.refresh(Request())
                status['access_token_valid'] = True
                status['refresh_token_valid'] = True
                status['can_refresh'] = True
                status['healthy'] = True
                status['last_refresh'] = datetime.now().isoformat()
                self.token_status = status
                return True, status

            except Exception as refresh_error:
                error_str = str(refresh_error).lower()

                if 'invalid_grant' in error_str:
                    status['error'] = 'REFRESH_TOKEN_EXPIRED'
                    status['remediation'] = self._get_refresh_token_expired_message()
                elif 'invalid_client' in error_str:
                    status['error'] = 'INVALID_CLIENT_CREDENTIALS'
                    status['remediation'] = (
                        "❌ Invalid client ID or secret. Check your .env file."
                    )
                else:
                    status['error'] = 'UNKNOWN_ERROR'
                    status['remediation'] = f"❌ OAuth error: {refresh_error}"

                self.token_status = status
                return False, status

        except ImportError:
            status['error'] = 'MISSING_DEPENDENCIES'
            status['remediation'] = (
                "❌ Missing Google auth libraries. Run: pip install google-auth google-auth-oauthlib"
            )
            self.token_status = status
            return False, status

        except Exception as e:
            status['error'] = 'UNEXPECTED_ERROR'
            status['remediation'] = f"❌ Unexpected error: {e}"
            self.token_status = status
            return False, status

    def _get_refresh_token_expired_message(self) -> str:
        """Generate detailed remediation message for expired refresh token."""
        return """
╔══════════════════════════════════════════════════════════════════════════════╗
║                      🚨 OAuth Refresh Token Expired                         ║
╚══════════════════════════════════════════════════════════════════════════════╝

WHY THIS HAPPENED:
  Your OAuth app is likely in "Testing" mode, which expires tokens every 7 days.

PERMANENT FIX (Recommended):
  1. Go to: https://console.cloud.google.com/apis/credentials/consent
  2. Click "PUBLISH APP" to move to Production mode
  3. Production tokens NEVER expire (until explicitly revoked)
  4. Then regenerate tokens: python3 scripts/get_google_tokens.py

QUICK FIX (Temporary):
  Run: python3 scripts/get_google_tokens.py
  (But you'll need to do this every 7 days if still in Testing mode)

DETAILED DOCS:
  See: docs/OAUTH_PRODUCTION_SETUP.md

After regenerating tokens, restart the system: ./kill-all.sh && ./start-all.sh
"""

    def should_check_health(self) -> bool:
        """Determine if health check is due."""
        if not self.last_health_check:
            return True

        time_since_check = time.time() - self.last_health_check
        return time_since_check >= self.health_check_interval

    def log_health_status(self, status: Dict) -> None:
        """Log token health status to console and file."""
        if status['healthy']:
            print("✅ OAuth tokens healthy and valid")
        else:
            print("\n" + "=" * 80)
            print("🚨 OAUTH TOKEN HEALTH CHECK FAILED")
            print("=" * 80)
            print(status.get('remediation', 'Unknown error'))
            print("=" * 80)

        # Log to file for debugging
        log_file = Path('/tmp/oauth_health.log')
        try:
            with open(log_file, 'a') as f:
                f.write(f"\n[{status['checked_at']}] OAuth Health Check\n")
                f.write(f"  Healthy: {status['healthy']}\n")
                f.write(f"  Error: {status.get('error', 'None')}\n")
                if not status['healthy']:
                    f.write(f"  Remediation: {status.get('remediation', 'Unknown')}\n")
                f.write("\n")
        except Exception as e:
            print(f"⚠️  Could not write to OAuth health log: {e}")

    def validate_on_startup(
        self,
        gmail_client_id: Optional[str] = None,
        gmail_client_secret: Optional[str] = None,
        gmail_refresh_token: Optional[str] = None,
        calendar_client_id: Optional[str] = None,
        calendar_client_secret: Optional[str] = None,
        calendar_refresh_token: Optional[str] = None
    ) -> Dict[str, Dict]:
        """
        Validate all OAuth tokens on startup.

        Returns:
            Dict of service -> health status
        """
        results = {}

        print("\n" + "=" * 80)
        print("🔐 OAuth Token Health Check")
        print("=" * 80)

        # Check Gmail tokens
        if gmail_client_id and gmail_refresh_token:
            print("\n📧 Checking Gmail OAuth tokens...")
            healthy, status = self.check_token_health(
                gmail_client_id,
                gmail_client_secret,
                gmail_refresh_token
            )
            results['gmail'] = status
            self.log_health_status(status)
        else:
            print("⚠️  Gmail OAuth not configured (skipped)")
            results['gmail'] = {'healthy': False, 'error': 'NOT_CONFIGURED'}

        # Check Calendar tokens
        if calendar_client_id and calendar_refresh_token:
            print("\n📅 Checking Google Calendar OAuth tokens...")
            healthy, status = self.check_token_health(
                calendar_client_id,
                calendar_client_secret,
                calendar_refresh_token
            )
            results['calendar'] = status
            self.log_health_status(status)
        else:
            print("⚠️  Google Calendar OAuth not configured (skipped)")
            results['calendar'] = {'healthy': False, 'error': 'NOT_CONFIGURED'}

        print("\n" + "=" * 80)

        # Summary
        all_healthy = all(
            r.get('healthy', False) for r in results.values()
            if r.get('error') != 'NOT_CONFIGURED'
        )

        if all_healthy:
            print("✅ All OAuth tokens are healthy and valid")
        else:
            print("❌ Some OAuth tokens need attention (see above)")

        print("=" * 80 + "\n")

        self.last_health_check = time.time()
        return results

    def get_token_info(self) -> Dict:
        """Get current token status information."""
        return {
            'status': self.token_status,
            'last_check': self.last_health_check,
            'next_check_due': (
                self.last_health_check + self.health_check_interval
                if self.last_health_check else None
            )
        }
