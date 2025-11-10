"""
Chat Context Cache - Application-level prompt caching for OpenAI API (#AI-20).

Since OpenAI doesn't have native prompt caching like Anthropic Claude, we implement
application-level caching of formatted email/calendar context strings to avoid
regenerating identical prompts for every chat message.

Strategy:
- Cache formatted email context strings per session
- Invalidate on email operations (fetch/create/delete)
- Use cache keys based on email IDs + timestamps
"""

import hashlib
import threading
import time
from typing import Dict, List, Optional


class ChatContextCache:
    """
    Application-level cache for formatted chat context strings (#AI-20).

    Caches expensive-to-generate prompt sections (email formatting, person context)
    to avoid regenerating them for every chat message in a session.
    """

    def __init__(self, ttl_seconds: int = 300):
        """
        Initialize context cache.

        Args:
            ttl_seconds: Time-to-live for cache entries (default 5 minutes)
        """
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, Dict] = {}
        self._lock = threading.RLock()

    def _compute_cache_key(self, emails: List[Dict], person_email: Optional[str] = None) -> str:
        """
        Compute cache key from email data.

        Args:
            emails: List of email dicts
            person_email: Optional person email for person-specific caching

        Returns:
            Cache key string (hash of email IDs + timestamps)
        """
        # Build key from email IDs and timestamps
        key_data = []
        for email in emails:
            email_id = email.get("id", "")
            timestamp = email.get("timestamp", email.get("internalDate", ""))
            key_data.append(f"{email_id}:{timestamp}")

        if person_email:
            key_data.append(f"person:{person_email}")

        # Hash to create compact key
        key_str = "|".join(sorted(key_data))
        return hashlib.sha256(key_str.encode()).hexdigest()[:16]

    def get_formatted_email_context(
        self, cache_key: str, emails: List[Dict], person_email: Optional[str] = None
    ) -> Optional[str]:
        """
        Get cached formatted email context string.

        Args:
            cache_key: Cache key from compute_cache_key()
            emails: Email data (for validation)
            person_email: Optional person email

        Returns:
            Cached formatted string, or None if cache miss
        """
        with self._lock:
            cache_entry = self._cache.get(cache_key)

            if cache_entry is None:
                return None

            # Check TTL
            age = time.time() - cache_entry["timestamp"]
            if age > self.ttl_seconds:
                # Expired - remove and return None
                del self._cache[cache_key]
                return None

            # Cache hit!
            return cache_entry["formatted_context"]

    def set_formatted_email_context(
        self, cache_key: str, formatted_context: str, emails: List[Dict], person_email: Optional[str] = None
    ) -> None:
        """
        Store formatted email context in cache.

        Args:
            cache_key: Cache key from compute_cache_key()
            formatted_context: Formatted prompt string
            emails: Email data
            person_email: Optional person email
        """
        with self._lock:
            self._cache[cache_key] = {
                "formatted_context": formatted_context,
                "timestamp": time.time(),
                "email_count": len(emails),
                "person_email": person_email,
            }

    def invalidate_all(self) -> None:
        """
        Invalidate all cached contexts.

        Call this when emails are fetched/created/deleted to ensure fresh data.
        """
        with self._lock:
            self._cache.clear()

    def invalidate_person(self, person_email: str) -> None:
        """
        Invalidate cached contexts for a specific person.

        Args:
            person_email: Email address of person to invalidate
        """
        with self._lock:
            # Find and remove entries for this person
            keys_to_remove = [key for key, entry in self._cache.items() if entry.get("person_email") == person_email]
            for key in keys_to_remove:
                del self._cache[key]

    def get_stats(self) -> Dict:
        """
        Get cache statistics.

        Returns:
            Dict with cache stats (size, oldest entry, etc.)
        """
        with self._lock:
            if not self._cache:
                return {"size": 0, "entries": 0, "oldest_age_seconds": 0}

            now = time.time()
            ages = [now - entry["timestamp"] for entry in self._cache.values()]

            return {
                "size": len(self._cache),
                "entries": len(self._cache),
                "oldest_age_seconds": max(ages) if ages else 0,
                "newest_age_seconds": min(ages) if ages else 0,
                "average_age_seconds": sum(ages) / len(ages) if ages else 0,
            }


# Global singleton instance
_chat_context_cache = ChatContextCache(ttl_seconds=300)  # 5 minute TTL


def get_chat_context_cache() -> ChatContextCache:
    """Get global chat context cache instance."""
    return _chat_context_cache
