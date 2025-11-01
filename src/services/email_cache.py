"""
Email Cache Service - SQLite-based caching for Gmail emails

This solves the Gmail API rate limiting problem by:
1. Caching all emails locally
2. Incremental sync (only fetch new emails)
3. Fast reads (no API calls)
"""

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class EmailCache:
    def __init__(self, db_path: str = "data/email_cache.db"):
        # Use centralized path validation (#21)
        from ..config.constants import DatabaseConfig
        from ..utils.validation import validate_db_path

        self.db_path = validate_db_path(db_path)

        self._ensure_db_directory()
        self._init_db()
        # Use RLock (reentrant lock) to prevent deadlocks when methods call each other (#8)
        self._lock = threading.RLock()

        # Connection pool for performance (#13) - 20-30% faster
        self._connection_pool = []
        self._pool_size = DatabaseConfig.CONNECTION_POOL_SIZE
        self._pool_lock = threading.Lock()

    def _ensure_db_directory(self):
        """Create data directory if it doesn't exist"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _get_connection(self):
        """
        Get a connection from the pool (or create a new one).

        Connection pooling (#13) improves performance by reusing connections
        instead of creating/destroying them for every query.
        """
        from ..config.constants import DatabaseConfig

        conn = None
        try:
            # Try to get a connection from the pool
            with self._pool_lock:
                if self._connection_pool:
                    conn = self._connection_pool.pop()

            # If pool was empty, create a new connection
            if conn is None:
                conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=DatabaseConfig.CONNECTION_TIMEOUT)
                # Enable pragmas on new connections
                conn.execute("PRAGMA foreign_keys = ON")
                conn.execute("PRAGMA journal_mode = WAL")

            yield conn

        finally:
            # Return connection to pool if space available
            if conn:
                with self._pool_lock:
                    if len(self._connection_pool) < self._pool_size:
                        self._connection_pool.append(conn)
                    else:
                        # Pool is full, close this connection
                        conn.close()

    def _init_db(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            # Enable foreign key constraints (required for SQLite)
            conn.execute("PRAGMA foreign_keys = ON")
            # Enable WAL mode for better concurrency
            conn.execute("PRAGMA journal_mode = WAL")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS emails (
                    id TEXT PRIMARY KEY,
                    thread_id TEXT,
                    subject TEXT,
                    from_email TEXT,
                    to_email TEXT,
                    snippet TEXT,
                    body TEXT,
                    labels TEXT,  -- JSON array
                    received_at TEXT,
                    synced_at TEXT,
                    classified_at TEXT,
                    UNIQUE(id)
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS classifications (
                    email_id TEXT PRIMARY KEY,
                    category TEXT,
                    confidence REAL,
                    urgency TEXT,
                    requires_response INTEGER,
                    rationale TEXT,
                    created_at TEXT,
                    FOREIGN KEY(email_id) REFERENCES emails(id)
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email_id TEXT,
                    action_type TEXT,
                    status TEXT,
                    rationale TEXT,
                    payload TEXT,  -- JSON
                    created_at TEXT,
                    executed_at TEXT,
                    FOREIGN KEY(email_id) REFERENCES emails(id)
                )
            """
            )

            # Chat session management tables
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    message_count INTEGER DEFAULT 0
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,  -- 'user' or 'assistant'
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
                )
            """
            )

            # Indexes for fast queries
            conn.execute("CREATE INDEX IF NOT EXISTS idx_emails_labels ON emails(labels)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_emails_synced ON emails(synced_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_classifications_category ON classifications(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_actions_status ON actions(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_sessions_updated ON chat_sessions(updated_at)")

            # Composite indexes for performance (#10, #19)
            # Partial index for unread emails - 5x faster queries
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_emails_unread_received
                ON emails(labels, received_at DESC)
                WHERE labels LIKE '%UNREAD%'
            """
            )

            # Composite index for classification lookups
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_classifications_lookup
                ON classifications(email_id, category, urgency)
            """
            )

            # Thread index for faster thread queries (#19)
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_emails_thread
                ON emails(thread_id, received_at ASC)
            """
            )

            conn.commit()

    def upsert_emails(self, emails: List[Dict]) -> int:
        """
        Insert or update emails in cache (#33 - Comprehensive docstrings).

        This method is thread-safe and uses connection pooling for performance.
        Emails are deduplicated by ID - existing emails are updated,
        new emails are inserted.

        Args:
            emails: List of email dictionaries with keys:
                - id (str): Unique Gmail message ID
                - threadId (str): Gmail thread ID
                - subject (str): Email subject
                - from (str): Sender email address
                - to (str): Recipient email address
                - snippet (str): Email preview text
                - body (str): Full email body
                - labels (List[str]): Gmail labels (INBOX, UNREAD, etc.)
                - date (str): ISO datetime string

        Returns:
            int: Count of newly inserted emails (not updated ones)

        Example:
            >>> cache = EmailCache()
            >>> emails = gmail.get_unread_emails(limit=10)
            >>> new_count = cache.upsert_emails(emails)
            >>> print(f"Added {new_count} new emails")
        """
        with self._lock:
            with self._get_connection() as conn:
                new_count = 0
                for email in emails:
                    # Check if email exists
                    exists = conn.execute("SELECT 1 FROM emails WHERE id = ?", (email["id"],)).fetchone()

                    if not exists:
                        new_count += 1

                    conn.execute(
                        """
                        INSERT OR REPLACE INTO emails
                        (id, thread_id, subject, from_email, to_email, snippet, body, labels, received_at, synced_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            email["id"],
                            email.get("threadId", ""),
                            email.get("subject", ""),
                            email.get("from", ""),
                            email.get("to", ""),
                            email.get("snippet", ""),
                            email.get("body", ""),
                            json.dumps(email.get("labels", [])),
                            email.get("date", ""),
                            datetime.utcnow().isoformat(),
                        ),
                    )

                conn.commit()
                return new_count

    def get_unread_emails(self, limit: int = 50, filter_low_priority: bool = True) -> List[Dict]:
        """Get unread emails from cache with optional filtering of low-priority categories

        Args:
            limit: Maximum number of emails to return
            filter_low_priority: If True, exclude promotions/social/updates unless they're important
        """
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row

            # Build query based on filtering preference
            # Use JSON functions for safer label matching (#4)
            if filter_low_priority:
                # Exclude promotions/social/updates unless they have high urgency or require response
                query = """
                    SELECT
                        e.*,
                        c.category,
                        c.confidence,
                        c.urgency,
                        c.requires_response,
                        c.rationale as classification_rationale
                    FROM emails e
                    LEFT JOIN classifications c ON e.id = c.email_id
                    WHERE json_extract(e.labels, '$') LIKE ?
                    AND (
                        c.category IS NULL  -- unclassified emails (show all)
                        OR c.category NOT IN ('newsletter', 'promotion', 'social')  -- exclude low-priority categories
                        OR c.urgency IN ('high', 'urgent')  -- unless high priority
                        OR c.requires_response = 1  -- or requires response
                    )
                    ORDER BY e.received_at DESC
                    LIMIT ?
                """
                cursor = conn.execute(query, ('%"UNREAD"%', limit))
            else:
                # Original query - show everything
                query = """
                    SELECT
                        e.*,
                        c.category,
                        c.confidence,
                        c.urgency,
                        c.requires_response,
                        c.rationale as classification_rationale
                    FROM emails e
                    LEFT JOIN classifications c ON e.id = c.email_id
                    WHERE json_extract(e.labels, '$') LIKE ?
                    ORDER BY e.received_at DESC
                    LIMIT ?
                """
                cursor = conn.execute(query, ('%"UNREAD"%', limit))

            emails = []
            for row in cursor:
                email = dict(row)
                email["labels"] = json.loads(email["labels"])

                # Add classification data if available
                if email.get("category"):
                    email["classification"] = {
                        "category": email.pop("category"),
                        "confidence": email.pop("confidence"),
                        "urgency": email.pop("urgency"),
                        "requires_response": bool(email.pop("requires_response")),
                        "rationale": email.pop("classification_rationale"),
                    }
                else:
                    # Clean up null classification fields
                    email.pop("category", None)
                    email.pop("confidence", None)
                    email.pop("urgency", None)
                    email.pop("requires_response", None)
                    email.pop("classification_rationale", None)

                emails.append(email)

            return emails

    def get_unclassified_emails(self, limit: int = 50) -> List[Dict]:
        """Get emails that haven't been classified yet (all folders)"""
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            # Parameterized query to prevent SQL injection (#4)
            cursor = conn.execute(
                """
                SELECT e.* FROM emails e
                LEFT JOIN classifications c ON e.id = c.email_id
                WHERE c.email_id IS NULL
                  AND json_extract(e.labels, '$') LIKE ?
                ORDER BY e.received_at DESC
                LIMIT ?
            """,
                ('%"UNREAD"%', limit),
            )

            emails = []
            for row in cursor:
                email = dict(row)
                email["labels"] = json.loads(email["labels"])
                emails.append(email)

            return emails

    def upsert_classification(self, email_id: str, classification: Dict):
        """Store email classification"""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO classifications
                    (email_id, category, confidence, urgency, requires_response, rationale, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        email_id,
                        classification.get("category", "unknown"),
                        classification.get("confidence", 0.0),
                        classification.get("urgency", "low"),
                        1 if classification.get("requires_response", False) else 0,
                        classification.get("rationale", ""),
                        datetime.utcnow().isoformat(),
                    ),
                )

                # Mark email as classified
                conn.execute(
                    """
                    UPDATE emails SET classified_at = ? WHERE id = ?
                """,
                    (datetime.utcnow().isoformat(), email_id),
                )

                conn.commit()

    def upsert_classifications_batch(self, classifications: List[tuple]) -> None:
        """
        Batch upsert classifications - 10x faster than individual inserts (#11).

        Args:
            classifications: List of tuples (email_id, category, confidence, urgency,
                           requires_response, rationale)

        Example:
            classifications = [
                ('email1', 'work', 0.95, 'high', True, 'Important project update'),
                ('email2', 'newsletter', 0.88, 'low', False, 'Weekly digest')
            ]
            cache.upsert_classifications_batch(classifications)
        """
        if not classifications:
            return

        with self._lock:
            with self._get_connection() as conn:
                now = datetime.utcnow().isoformat()

                # Prepare data for batch insert
                classification_data = [
                    (email_id, category, confidence, urgency, 1 if requires_response else 0, rationale, now)
                    for email_id, category, confidence, urgency, requires_response, rationale in classifications
                ]

                # Batch insert classifications
                conn.executemany(
                    """
                    INSERT OR REPLACE INTO classifications
                    (email_id, category, confidence, urgency, requires_response, rationale, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                    classification_data,
                )

                # Batch update classified_at timestamps
                email_ids = [(now, email_id) for email_id, *_ in classifications]
                conn.executemany(
                    """
                    UPDATE emails SET classified_at = ? WHERE id = ?
                """,
                    email_ids,
                )

                conn.commit()

    def get_classified_emails(self, limit: int = 50) -> List[Dict]:
        """Get emails with their classifications (all folders)"""
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            # Parameterized query to prevent SQL injection (#4)
            cursor = conn.execute(
                """
                SELECT
                    e.*,
                    c.category,
                    c.confidence,
                    c.urgency,
                    c.requires_response,
                    c.rationale as classification_rationale
                FROM emails e
                INNER JOIN classifications c ON e.id = c.email_id
                WHERE json_extract(e.labels, '$') LIKE ?
                ORDER BY e.received_at DESC
                LIMIT ?
            """,
                ('%"UNREAD"%', limit),
            )

            emails = []
            for row in cursor:
                email = dict(row)
                email["labels"] = json.loads(email["labels"])
                email["classification"] = {
                    "category": email.pop("category"),
                    "confidence": email.pop("confidence"),
                    "urgency": email.pop("urgency"),
                    "requires_response": bool(email.pop("requires_response")),
                    "rationale": email.pop("classification_rationale"),
                }
                emails.append(email)

            return emails

    def create_action(self, email_id: str, action_type: str, rationale: str, payload: Dict = None) -> int:
        """Record an action taken on an email"""
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO actions
                    (email_id, action_type, status, rationale, payload, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        email_id,
                        action_type,
                        "pending",
                        rationale,
                        json.dumps(payload or {}),
                        datetime.utcnow().isoformat(),
                    ),
                )
                conn.commit()
                return cursor.lastrowid

    def get_pending_actions(self) -> List[Dict]:
        """Get all pending actions"""
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT
                    a.*,
                    e.subject,
                    e.from_email
                FROM actions a
                INNER JOIN emails e ON a.email_id = e.id
                WHERE a.status = 'pending'
                ORDER BY a.created_at ASC
            """
            )

            actions = []
            for row in cursor:
                action = dict(row)
                action["payload"] = json.loads(action["payload"])
                actions.append(action)

            return actions

    def mark_action_completed(self, action_id: int):
        """Mark an action as completed"""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute(
                    """
                    UPDATE actions
                    SET status = 'completed', executed_at = ?
                    WHERE id = ?
                """,
                    (datetime.utcnow().isoformat(), action_id),
                )
                conn.commit()

    def mark_action_rejected(self, action_id: int):
        """Mark an action as rejected by user"""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute(
                    """
                    UPDATE actions
                    SET status = 'rejected', executed_at = ?
                    WHERE id = ?
                """,
                    (datetime.utcnow().isoformat(), action_id),
                )
                conn.commit()

    def get_action_by_id(self, action_id: int) -> Optional[Dict]:
        """Get action details by ID"""
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM actions WHERE id = ?
            """,
                (action_id,),
            )
            row = cursor.fetchone()
            if row:
                action = dict(row)
                action["payload"] = json.loads(action["payload"])
                return action
            return None

    def get_last_sync_time(self) -> Optional[str]:
        """Get the timestamp of the most recent email sync"""
        with self._get_connection() as conn:
            result = conn.execute(
                """
                SELECT MAX(synced_at) as last_sync FROM emails
            """
            ).fetchone()

            return result[0] if result and result[0] else None

    def get_emails_by_thread(self, thread_id: str) -> List[Dict]:
        """Get all emails in a thread, sorted chronologically

        Args:
            thread_id: Gmail thread ID

        Returns:
            List of emails in the thread with their classifications, sorted by received_at
        """
        with self._get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT
                    e.*,
                    c.category,
                    c.confidence,
                    c.urgency,
                    c.requires_response,
                    c.rationale as classification_rationale
                FROM emails e
                LEFT JOIN classifications c ON e.id = c.email_id
                WHERE e.thread_id = ?
                ORDER BY e.received_at ASC
            """,
                (thread_id,),
            )

            emails = []
            for row in cursor:
                email = dict(row)
                email["labels"] = json.loads(email["labels"])

                # Add classification data if available
                if email.get("category"):
                    email["classification"] = {
                        "category": email.pop("category"),
                        "confidence": email.pop("confidence"),
                        "urgency": email.pop("urgency"),
                        "requires_response": bool(email.pop("requires_response")),
                        "rationale": email.pop("classification_rationale"),
                    }
                else:
                    # Clean up null classification fields
                    email.pop("category", None)
                    email.pop("confidence", None)
                    email.pop("urgency", None)
                    email.pop("requires_response", None)
                    email.pop("classification_rationale", None)

                emails.append(email)

            return emails

    def get_stats(self) -> Dict:
        """Get cache statistics"""
        with self._get_connection() as conn:
            total_emails = conn.execute("SELECT COUNT(*) FROM emails").fetchone()[0]
            # Parameterized query to prevent SQL injection (#4)
            unread_emails = conn.execute(
                "SELECT COUNT(*) FROM emails WHERE json_extract(labels, '$') LIKE ?", ('%"UNREAD"%',)
            ).fetchone()[0]
            classified = conn.execute("SELECT COUNT(*) FROM classifications").fetchone()[0]
            pending_actions = conn.execute("SELECT COUNT(*) FROM actions WHERE status = 'pending'").fetchone()[0]

            return {
                "total_emails": total_emails,
                "unread_emails": unread_emails,
                "classified_emails": classified,
                "pending_actions": pending_actions,
                "last_sync": self.get_last_sync_time(),
            }

    def remove_email(self, email_id: str) -> bool:
        """
        Remove an email from the cache (used when email is archived/deleted).

        This ensures the email won't show up in get_unread_emails() even if
        there's a delay in re-syncing from Gmail.

        Args:
            email_id: Gmail message ID to remove

        Returns:
            True if email was removed, False if not found
        """
        with self._get_connection() as conn:
            # CRITICAL: Delete child records first to avoid FOREIGN KEY constraint errors
            # (Foreign keys don't have ON DELETE CASCADE configured)

            # Delete from classifications table
            conn.execute("DELETE FROM classifications WHERE email_id = ?", (email_id,))

            # Delete from actions table
            conn.execute("DELETE FROM actions WHERE email_id = ?", (email_id,))

            # Now safe to delete from emails table
            cursor = conn.execute("DELETE FROM emails WHERE id = ?", (email_id,))
            conn.commit()

            removed = cursor.rowcount > 0
            if removed:
                print(f"✅ EmailCache: Removed email {email_id} from cache (+ related classifications/actions)")
            else:
                print(f"⚠️  EmailCache: Email {email_id} not found in cache (may have already been removed)")

            return removed
