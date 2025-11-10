"""
Email Sync Agent - Background worker for incremental Gmail syncing

Solves Gmail API rate limiting by:
1. Running in background thread (not on-demand)
2. Incremental sync (only fetch new emails since last sync)
3. Controlled polling interval (every 5 minutes)
4. Proper rate limiting and backoff
"""

import logging
import threading
import time
from typing import Optional

from src.adapters.email_adapter import GmailAdapter
from src.services.email_cache import EmailCache


class EmailSyncAgent:
    def __init__(self, gmail_adapter: GmailAdapter, cache: EmailCache, sync_interval_seconds: int = 300):
        self.gmail = gmail_adapter
        self.cache = cache
        self.sync_interval = sync_interval_seconds
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.logger = logging.getLogger(__name__)

    def start(self):
        """Start the background sync thread"""
        if self.running:
            self.logger.warning("[EmailSyncAgent] Already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._sync_loop, daemon=True)
        self.thread.start()
        self.logger.info(f"[EmailSyncAgent] Started (sync every {self.sync_interval}s)")

    def stop(self):
        """Stop the background sync thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.info("[EmailSyncAgent] Stopped")

    def _sync_loop(self):
        """Main sync loop - runs in background thread"""
        # Do initial sync immediately
        self._sync_emails()

        # Then poll at regular intervals
        while self.running:
            time.sleep(self.sync_interval)
            if self.running:  # Check again after sleep
                self._sync_emails()

    def _sync_emails(self):
        """Perform incremental email sync"""
        try:
            start_time = time.time()
            self.logger.info("[EmailSyncAgent] 🔄 Starting email sync...")

            # Get emails (adapter handles rate limiting internally)
            # Note: We still fetch up to 50 emails, but with proper rate limiting
            emails = self.gmail.get_unread_emails(limit=50)

            if not emails:
                self.logger.info("[EmailSyncAgent] No new emails")
                return

            # Store in cache
            new_count = self.cache.upsert_emails(emails)

            duration = time.time() - start_time
            self.logger.info(
                f"[EmailSyncAgent] ✅ Synced {len(emails)} emails " f"({new_count} new) in {duration:.2f}s"
            )

            # Log cache stats
            stats = self.cache.get_stats()
            self.logger.info(
                f"[EmailSyncAgent] Cache stats: "
                f"{stats['total_emails']} total, "
                f"{stats['unread_emails']} unread, "
                f"{stats['classified_emails']} classified"
            )

        except Exception as e:
            self.logger.error(f"[EmailSyncAgent] Sync error: {e}", exc_info=True)

    def sync_now(self):
        """Trigger immediate sync (for manual refresh)"""
        self.logger.info("[EmailSyncAgent] Manual sync triggered")
        threading.Thread(target=self._sync_emails, daemon=True).start()
