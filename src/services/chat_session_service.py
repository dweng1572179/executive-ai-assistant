"""
Chat Session Service

Manages chat session persistence to SQLite database.
- Each app startup creates a new session
- Messages are saved to database
- Can view previous chat sessions
"""

import sqlite3
import uuid
from datetime import datetime
from typing import Dict, List, Optional


class ChatSessionService:
    """Manages chat sessions and message history in SQLite."""

    def __init__(self, db_path: str):
        """
        Initialize chat session service.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path

    def create_session(self, title: str = None) -> str:
        """
        Create a new chat session.

        Args:
            title: Optional title for the session (auto-generated if not provided)

        Returns:
            session_id: UUID of the created session
        """
        session_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        if not title:
            title = f"Chat {datetime.now().strftime('%b %d, %Y %I:%M %p')}"

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO chat_sessions (id, title, created_at, updated_at, message_count)
                VALUES (?, ?, ?, ?, 0)
            """,
                (session_id, title, now, now),
            )
            conn.commit()

        print(f"[ChatSession] Created new session: {session_id} - {title}")
        return session_id

    def save_message(self, session_id: str, role: str, content: str) -> bool:
        """
        Save a message to the session.

        Args:
            session_id: Session ID
            role: 'user' or 'assistant'
            content: Message content

        Returns:
            Success status
        """
        now = datetime.now().isoformat()

        try:
            with sqlite3.connect(self.db_path) as conn:
                # Insert message
                conn.execute(
                    """
                    INSERT INTO chat_messages (session_id, role, content, timestamp)
                    VALUES (?, ?, ?, ?)
                """,
                    (session_id, role, content, now),
                )

                # Update session updated_at and message_count
                conn.execute(
                    """
                    UPDATE chat_sessions
                    SET updated_at = ?, message_count = message_count + 1
                    WHERE id = ?
                """,
                    (now, session_id),
                )

                conn.commit()
            return True
        except Exception as e:
            print(f"[ChatSession] Error saving message: {e}")
            return False

    def get_session_messages(self, session_id: str) -> List[Dict]:
        """
        Get all messages for a session.

        Args:
            session_id: Session ID

        Returns:
            List of messages with role, content, timestamp
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT role, content, timestamp
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id ASC
            """,
                (session_id,),
            )

            return [dict(row) for row in cursor.fetchall()]

    def list_sessions(self, limit: int = 50) -> List[Dict]:
        """
        List recent chat sessions with messages (excludes empty sessions).

        Args:
            limit: Maximum number of sessions to return

        Returns:
            List of sessions with id, title, created_at, updated_at, message_count
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT id, title, created_at, updated_at, message_count
                FROM chat_sessions
                WHERE message_count > 0
                ORDER BY updated_at DESC
                LIMIT ?
            """,
                (limit,),
            )

            return [dict(row) for row in cursor.fetchall()]

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a chat session and all its messages.

        Args:
            session_id: Session ID

        Returns:
            Success status
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
                # Messages are deleted automatically via CASCADE
                conn.commit()
            print(f"[ChatSession] Deleted session: {session_id}")
            return True
        except Exception as e:
            print(f"[ChatSession] Error deleting session: {e}")
            return False

    def get_session_title(self, session_id: str) -> Optional[str]:
        """Get the title of a session."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT title FROM chat_sessions WHERE id = ?", (session_id,))
            row = cursor.fetchone()
            return row[0] if row else None

    def update_session_title(self, session_id: str, title: str) -> bool:
        """Update the title of a session."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("UPDATE chat_sessions SET title = ? WHERE id = ?", (title, session_id))
                conn.commit()
            return True
        except Exception as e:
            print(f"[ChatSession] Error updating title: {e}")
            return False
