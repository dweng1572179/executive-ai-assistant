"""
Email Adapter - Abstract interface for email providers

Supports Gmail/Google Workspace and Office 365.
Implements: read, send, delete, archive, label, categorize
"""

import time
from abc import ABC, abstractmethod
from functools import wraps
from typing import Any, Callable, Dict, List, Optional


def gmail_retry(max_retries: int = 5, base_delay: float = 1.0, silent_on_ssl_fail: bool = False):
    """
    Decorator for bulletproof Gmail API retry with exponential backoff.
    Handles SSL, socket, connection, and timeout errors automatically.

    Args:
        max_retries: Number of retry attempts (default: 5)
        base_delay: Base delay in seconds for exponential backoff (default: 1.0)
        silent_on_ssl_fail: If True, return False on SSL errors instead of raising (default: False)
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    error_str = str(e)
                    is_retryable = any(
                        x in error_str
                        for x in [
                            "SSL",
                            "ssl",
                            "socket",
                            "Connection",
                            "timeout",
                            "IncompleteRead",
                            "BrokenPipe",
                            "ConnectionReset",
                            "ETIMEDOUT",
                            "record layer",
                        ]
                    )

                    if attempt < max_retries - 1 and is_retryable:
                        # Exponential backoff with jitter to avoid thundering herd
                        delay = base_delay * (2**attempt) * (0.5 + time.time() % 1)
                        # Silently retry (no warning logs to keep output clean)
                        time.sleep(delay)
                        continue
                    else:
                        # Last attempt or non-retryable error
                        # For SSL errors, return False silently if configured
                        if silent_on_ssl_fail and is_retryable:
                            return False
                        raise

            # Should never reach here, but handle gracefully
            if silent_on_ssl_fail and last_exception:
                return False
            raise Exception("Max retries exhausted")

        return wrapper

    return decorator


class EmailAdapter(ABC):
    """Abstract base class for email adapters."""

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the email service."""

    @abstractmethod
    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Fetch unread emails."""

    @abstractmethod
    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None) -> bool:
        """Send an email."""

    @abstractmethod
    def delete_email(self, email_id: str) -> bool:
        """Delete an email."""

    @abstractmethod
    def archive_email(self, email_id: str) -> bool:
        """Archive an email."""

    @abstractmethod
    def label_email(self, email_id: str, label: str) -> bool:
        """Apply a label to an email."""


class MockEmailAdapter(EmailAdapter):
    """Mock email adapter for testing."""

    def __init__(self):
        self.connected = False
        self.emails = []

    def connect(self) -> bool:
        """Mock connection."""
        print("📧 MockEmailAdapter: Connected")
        self.connected = True
        return True

    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Return mock emails."""
        return [
            {
                "id": "mock-1",
                "from": "ceo@company.com",
                "subject": "Urgent: Board meeting moved to 4:30 PM",
                "body": "Can we reschedule our 4:00 PM meeting to 4:30 PM today?",
                "timestamp": "2025-10-25T15:35:00Z",
                "priority": "high",
            },
            {
                "id": "mock-2",
                "from": "newsletter@marketing.com",
                "subject": "Weekly digest",
                "body": "Here's what happened this week...",
                "timestamp": "2025-10-25T09:00:00Z",
                "priority": "low",
            },
        ]

    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None) -> bool:
        """Mock send email."""
        print(f"📤 MockEmailAdapter: Sent email to {to}")
        return True

    def delete_email(self, email_id: str) -> bool:
        """Mock delete email."""
        print(f"🗑️  MockEmailAdapter: Deleted email {email_id}")
        return True

    def archive_email(self, email_id: str) -> bool:
        """Mock archive email."""
        print(f"📁 MockEmailAdapter: Archived email {email_id}")
        return True

    def label_email(self, email_id: str, label: str) -> bool:
        """Mock label email."""
        print(f"🏷️  MockEmailAdapter: Labeled email {email_id} as '{label}'")
        return True


class GmailAdapter(EmailAdapter):
    """Gmail adapter for reading and managing Gmail messages."""

    def __init__(self, client_id: str, client_secret: str, refresh_token: str):
        """Initialize Gmail adapter with OAuth credentials."""
        from datetime import timedelta

        from ..config.constants import CacheConfig

        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.service = None
        self.people_service = None  # Google People API for contacts
        self.connected = False

        # Contact cache with TTL (#3) - format: email -> (contact_info, expiry_time)
        self._contacts_cache = {}
        self._cache_ttl = timedelta(hours=CacheConfig.CONTACT_CACHE_TTL_HOURS)
        self._max_cache_size = CacheConfig.CONTACT_CACHE_MAX_SIZE

    @staticmethod
    def parse_email_address(email_field: str) -> Dict[str, str]:
        """
        Parse email address from various formats.

        Examples:
            "Ben Fan <benfan87@gmail.com>" → {name: "Ben Fan", email: "benfan87@gmail.com"}
            "benfan87@gmail.com" → {name: "", email: "benfan87@gmail.com"}

        Returns:
            Dict with 'name' and 'email' keys
        """
        import re

        if not email_field:
            return {"name": "", "email": ""}

        # Try to match "Name <email@domain.com>" format
        match = re.match(r"^([^<]+?)\s*<([^>]+)>$", email_field.strip())
        if match:
            name = match.group(1).strip().strip('"').strip("'")
            email = match.group(2).strip()
            return {"name": name, "email": email}

        # If no angle brackets, assume it's just an email
        if "@" in email_field:
            return {"name": "", "email": email_field.strip()}

        # If it's just a name with no email (rare)
        return {"name": email_field.strip(), "email": ""}

    @staticmethod
    def parse_attachments(payload: Dict) -> List[Dict]:
        """
        Extract attachment metadata from email payload.

        Returns:
            List of attachment dicts with filename, mimeType, size
        """
        attachments = []

        def extract_attachments(parts):
            for part in parts:
                # Check if this part has a filename (attachment)
                filename = part.get("filename", "")
                if filename:
                    attachments.append(
                        {
                            "filename": filename,
                            "mimeType": part.get("mimeType", "application/octet-stream"),
                            "size": part.get("body", {}).get("size", 0),
                        }
                    )

                # Recursively check nested parts
                if "parts" in part:
                    extract_attachments(part["parts"])

        if "parts" in payload:
            extract_attachments(payload["parts"])

        return attachments

    def connect(self) -> bool:
        """Connect to Gmail API."""
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            # Create credentials object
            # IMPORTANT: Scopes must match what the refresh token was authorized for
            # Using minimal scopes that work with most refresh tokens
            creds = Credentials(
                token=None,
                refresh_token=self.refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=self.client_id,
                client_secret=self.client_secret,
                scopes=[
                    "https://www.googleapis.com/auth/gmail.modify",  # Covers read, send, modify
                ],
            )

            # CRITICAL FIX: Refresh credentials to get valid access token
            # This fixes "credentials do not contain necessary fields" error
            creds.refresh(Request())

            # Build Gmail service
            self.service = build("gmail", "v1", credentials=creds)

            # Build People API service (for contacts)
            try:
                self.people_service = build("people", "v1", credentials=creds)
                print("📧 GmailAdapter: Connected to Gmail API + People API (Contacts)")
            except Exception as e:
                print(f"⚠️  GmailAdapter: People API unavailable - {e}")
                print("📧 GmailAdapter: Connected to Gmail API (Contacts disabled)")

            self.connected = True
            return True

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to connect - {e}")
            return False

    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Fetch unread emails from Gmail with bulletproof retry logic."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected. Call connect() first.")
            return []

        # Exponential backoff retry for entire operation
        max_retries = 3
        base_delay = 1.0

        for attempt in range(max_retries):
            try:
                return self._fetch_emails_attempt(limit)
            except Exception as e:
                error_str = str(e)
                is_retryable = any(x in error_str for x in ["SSL", "socket", "Connection", "timeout", "IncompleteRead"])

                if attempt < max_retries - 1 and is_retryable:
                    import time

                    delay = base_delay * (2**attempt)  # Exponential backoff: 1s, 2s, 4s
                    print(f"⚠️  GmailAdapter: Retrying in {delay}s due to: {type(e).__name__}")
                    time.sleep(delay)
                    continue
                else:
                    print(f"❌ GmailAdapter: Error fetching emails - {e}")
                    return []  # Return empty list instead of crashing

        return []  # All retries exhausted

    def _fetch_emails_attempt(self, limit: int) -> List[Dict]:
        """
        Fast email loading with pagination support (#P0-5).
        Fetches ALL unread emails (up to limit) across multiple pages.
        Uses batch requests for maximum speed without overwhelming API.
        """
        import time

        start_time = time.time()

        # Fetch message IDs with pagination (#P0-5)
        all_messages = []
        page_token = None
        page_count = 0
        max_pages = 20  # Safety limit: 20 pages * 500/page = 10,000 emails max

        print(f"📧 GmailAdapter: Fetching unread emails (limit: {limit})...")

        while len(all_messages) < limit and page_count < max_pages:
            # Determine how many to fetch in this page
            remaining = limit - len(all_messages)
            page_size = min(remaining, 500)  # Gmail API max is 500 per page

            # Fetch this page
            request_params = {"userId": "me", "maxResults": page_size, "q": "is:unread"}
            if page_token:
                request_params["pageToken"] = page_token

            results = self.service.users().messages().list(**request_params).execute()

            page_messages = results.get("messages", [])
            all_messages.extend(page_messages)
            page_count += 1

            # Check for next page
            page_token = results.get("nextPageToken")

            print(
                f"📧 GmailAdapter: Page {page_count}: fetched {len(page_messages)} emails (total: {len(all_messages)})"
            )

            if not page_token:
                # No more pages
                print(f"📧 GmailAdapter: No more pages - fetched all available emails")
                break

        messages = all_messages[:limit]  # Trim to exact limit

        if not messages:
            print("📧 GmailAdapter: No unread messages found")
            return []

        print(f"📧 GmailAdapter: Found {len(messages)} unread emails across {page_count} page(s), fetching details...")

        # Use Gmail batch API for fast parallel fetching

        emails = []

        def callback(request_id, response, exception):
            if exception:
                print(f"⚠️  Error fetching email: {exception}")
                return

            try:
                headers = {h["name"]: h["value"] for h in response["payload"]["headers"]}
                labels = response.get("labelIds", [])

                # Parse sender info (name + email separately)
                from_parsed = self.parse_email_address(headers.get("From", "Unknown"))
                to_parsed = self.parse_email_address(headers.get("To", ""))

                # Extract attachments
                attachments = self.parse_attachments(response.get("payload", {}))

                # Check priority flags
                is_important = "IMPORTANT" in labels
                is_starred = "STARRED" in labels

                emails.append(
                    {
                        "id": response["id"],
                        "threadId": response.get("threadId", ""),
                        # Sender info (enhanced!)
                        "from": headers.get("From", "Unknown"),
                        "from_name": from_parsed["name"],
                        "from_email": from_parsed["email"],
                        # Recipient info (enhanced!)
                        "to": headers.get("To", ""),
                        "to_name": to_parsed["name"],
                        "to_email": to_parsed["email"],
                        "cc": headers.get("Cc", ""),
                        "bcc": headers.get("Bcc", ""),
                        # Content
                        "subject": headers.get("Subject", "(no subject)"),
                        "snippet": response.get("snippet", ""),
                        "body": response.get("snippet", ""),
                        # Timestamps (use internalDate for reliability!)
                        "internalDate": response.get("internalDate", ""),
                        "timestamp": headers.get("Date", ""),
                        # Labels & priority
                        "labels": labels,
                        "is_important": is_important,
                        "is_starred": is_starred,
                        # Attachments
                        "attachments": attachments,
                        "has_attachments": len(attachments) > 0,
                        # Size
                        "sizeEstimate": response.get("sizeEstimate", 0),
                    }
                )
            except Exception as e:
                print(f"⚠️  Error parsing email: {e}")

        # Process in batches of 10 (optimal for Gmail rate limits + production scalability)
        batch_size = 10
        for i in range(0, len(messages), batch_size):
            # Add delay between batch requests to respect rate limits (#14)
            # Reduced from 1.0s to 0.3s for 3.3x faster fetching while staying within quota
            if i > 0:
                from ..config.constants import EmailConfig

                time.sleep(EmailConfig.BATCH_DELAY_MS / 1000)  # 300ms delay

            batch = self.service.new_batch_http_request(callback=callback)

            for msg in messages[i : i + batch_size]:
                batch.add(
                    self.service.users()
                    .messages()
                    .get(
                        userId="me", id=msg["id"], format="metadata", metadataHeaders=["From", "To", "Subject", "Date"]
                    )
                )

            # Execute batch with retry for 429 and transient errors
            max_batch_retries = 3
            for retry_attempt in range(max_batch_retries):
                try:
                    batch.execute()
                    break  # Success, exit retry loop
                except Exception as e:
                    error_str = str(e)

                    # Check if it's a transient error (SSL, connection, timeout)
                    is_transient = any(
                        x in error_str
                        for x in [
                            "SSL",
                            "ssl",
                            "socket",
                            "Connection",
                            "timeout",
                            "IncompleteRead",
                            "BrokenPipe",
                            "ConnectionReset",
                            "ETIMEDOUT",
                            "record layer",
                        ]
                    )

                    # Check for 429 rate limit error
                    if "429" in error_str and retry_attempt < max_batch_retries - 1:
                        # Exponential backoff: 2s, 4s, 8s
                        backoff_delay = 2 ** (retry_attempt + 1)
                        print(f"⚠️  Rate limit hit (429), backing off {backoff_delay}s...")
                        time.sleep(backoff_delay)
                    else:
                        # Silently ignore transient errors (SSL, connection, etc.)
                        # Only log unexpected errors
                        if not is_transient and "429" not in error_str:
                            print(f"⚠️  Batch error: {type(e).__name__}")
                        break

        elapsed = time.time() - start_time
        print(f"📧 GmailAdapter: Fetched {len(emails)} emails in {elapsed:.2f}s ({len(emails)/elapsed:.1f} emails/sec)")
        return emails

    def _extract_body(self, payload: Dict) -> str:
        """Extract email body from message payload."""
        body = ""

        # Check if there's a body in the payload
        if "body" in payload and "data" in payload["body"]:
            import base64

            body = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8")

        # Check for parts (multipart messages)
        elif "parts" in payload:
            for part in payload["parts"]:
                if part["mimeType"] == "text/plain":
                    if "data" in part["body"]:
                        import base64

                        body = base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8")
                        break
                elif part["mimeType"] == "text/html":
                    # Use HTML if plain text not available
                    if "data" in part["body"] and not body:
                        import base64

                        body = base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8")

        # Truncate very long bodies
        if len(body) > 1000:
            body = body[:1000] + "... (truncated)"

        return body.strip()

    def get_sent_emails(self, max_results: int = 20) -> List[Dict]:
        """Fetch sent emails from Gmail for tone analysis."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected. Call connect() first.")
            return []

        try:
            # Query for sent emails
            results = (
                self.service.users()
                .messages()
                .list(userId="me", maxResults=max_results, q="in:sent")  # Get sent emails
                .execute()
            )

            messages = results.get("messages", [])

            if not messages:
                print("📧 GmailAdapter: No sent emails found")
                return []

            # Fetch full email details for each message
            emails = []
            for msg in messages:
                try:
                    message = self.service.users().messages().get(userId="me", id=msg["id"], format="full").execute()

                    # Parse headers
                    headers = message.get("payload", {}).get("headers", [])
                    from_header = next((h["value"] for h in headers if h["name"].lower() == "from"), "")
                    to_header = next((h["value"] for h in headers if h["name"].lower() == "to"), "")
                    subject = next((h["value"] for h in headers if h["name"].lower() == "subject"), "No subject")
                    date = next((h["value"] for h in headers if h["name"].lower() == "date"), "")

                    # Extract body
                    body = self._extract_body(message.get("payload", {}))
                    snippet = message.get("snippet", "")

                    emails.append(
                        {
                            "id": msg["id"],
                            "from": from_header,
                            "to": to_header,
                            "subject": subject,
                            "body": body,
                            "snippet": snippet,
                            "timestamp": date,
                        }
                    )

                except Exception as e:
                    print(f"⚠️  Error fetching sent email {msg['id']}: {e}")
                    continue

            print(f"📧 GmailAdapter: Fetched {len(emails)} sent emails")
            return emails

        except Exception as e:
            print(f"❌ GmailAdapter: Error fetching sent emails - {e}")
            return []

    @gmail_retry(max_retries=3, silent_on_ssl_fail=True)
    def get_gmail_signature(self) -> Optional[str]:
        """
        Fetch user's Gmail signature from settings.

        Returns:
            Signature text (HTML/plain) or None if not configured
        """
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return None

        try:
            # Fetch send-as settings (contains signature)
            send_as = self.service.users().settings().sendAs().list(userId="me").execute()

            # Get primary send-as (user's main email)
            for alias in send_as.get("sendAs", []):
                if alias.get("isPrimary", False):
                    signature = alias.get("signature", "")
                    if signature:
                        print(f"📝 GmailAdapter: Fetched signature ({len(signature)} chars)")
                        # Convert HTML to plain text with proper line breaks
                        import re

                        if "<" in signature and ">" in signature:
                            # Convert HTML line breaks and block elements to newlines
                            clean_sig = signature
                            # Replace <br> with newline
                            clean_sig = re.sub(r"<br\s*/?\s*>", "\n", clean_sig, flags=re.IGNORECASE)
                            # Replace closing block tags with newlines
                            clean_sig = re.sub(r"</(div|p)>", "\n", clean_sig, flags=re.IGNORECASE)
                            # Replace opening <div> and <p> with newlines (except the very first one)
                            # First, mark the first div/p
                            clean_sig = re.sub(r"^(<div[^>]*>)", r"FIRST_DIV\1", clean_sig, flags=re.IGNORECASE)
                            # Then convert remaining opening divs/ps to newlines
                            clean_sig = re.sub(r"<(div|p)[^>]*>", "\n", clean_sig, flags=re.IGNORECASE)
                            # Remove the FIRST_DIV marker
                            clean_sig = re.sub(r"FIRST_DIV", "", clean_sig)

                            # Remove all remaining HTML tags
                            clean_sig = re.sub(r"<[^>]+>", "", clean_sig)

                            # Clean up: remove leading/trailing whitespace per line, collapse multiple blank lines
                            lines = [line.strip() for line in clean_sig.split("\n")]
                            clean_sig = "\n".join(line for line in lines if line)

                            return clean_sig.strip()
                        return signature
                    else:
                        print("📝 GmailAdapter: No signature configured in Gmail")
                        return None

            print("📝 GmailAdapter: No primary send-as found")
            return None

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to fetch signature - {e}")
            return None

    @gmail_retry(max_retries=3, silent_on_ssl_fail=True)
    def get_user_email(self) -> Optional[str]:
        """
        Fetch user's email address from Gmail profile.

        Returns:
            User's email address (e.g., "user@gmail.com") or None if not available
        """
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return None

        try:
            profile = self.service.users().getProfile(userId="me").execute()
            user_email = profile.get("emailAddress", "")
            if user_email:
                print(f"📝 GmailAdapter: Fetched user email: {user_email}")
                return user_email
            return None
        except Exception as e:
            print(f"❌ GmailAdapter: Failed to fetch user email - {e}")
            return None

    @gmail_retry(max_retries=3, silent_on_ssl_fail=True)
    def get_user_name(self) -> Optional[str]:
        """
        Fetch user's actual name from Google account.

        Returns:
            User's full name (e.g., "Darryl Weng") or None if not available
        """
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return None

        try:
            # Use the Gmail profile endpoint which includes the user's email
            profile = self.service.users().getProfile(userId="me").execute()
            user_email = profile.get("emailAddress", "")

            # Use Google OAuth2 API to get actual user name
            # This uses the same credentials and doesn't require additional scopes
            import requests

            # Get the credentials from the service
            creds = self.service._http.credentials

            # Call Google's userinfo endpoint
            response = requests.get(
                "https://www.googleapis.com/oauth2/v2/userinfo", headers={"Authorization": f"Bearer {creds.token}"}
            )

            if response.status_code == 200:
                user_info = response.json()
                name = user_info.get("name")
                if name:
                    print(f"📝 GmailAdapter: Fetched user name: {name}")
                    return name
                else:
                    # Fallback: construct from given_name and family_name
                    given_name = user_info.get("given_name", "")
                    family_name = user_info.get("family_name", "")
                    if given_name or family_name:
                        full_name = f"{given_name} {family_name}".strip()
                        print(f"📝 GmailAdapter: Constructed user name: {full_name}")
                        return full_name

            # Better fallback: Get name from user's sent emails (From field usually has display name)
            try:
                results = (
                    self.service.users()
                    .messages()
                    .list(userId="me", q="in:sent", maxResults=5)  # Get a few recent sent emails
                    .execute()
                )

                messages = results.get("messages", [])
                for msg_ref in messages:
                    msg_id = msg_ref["id"]
                    msg = (
                        self.service.users()
                        .messages()
                        .get(userId="me", id=msg_id, format="metadata", metadataHeaders=["From"])
                        .execute()
                    )

                    headers = msg.get("payload", {}).get("headers", [])
                    for header in headers:
                        if header["name"].lower() == "from":
                            from_field = header["value"]
                            # Extract name from "Name <email>" format
                            import re

                            name_match = re.match(r"^([^<]+)\s*<", from_field)
                            if name_match:
                                full_name = name_match.group(1).strip().strip('"')
                                if full_name and not "@" in full_name:  # Ensure it's a name not an email
                                    print(f"📝 GmailAdapter: Extracted name from sent email: {full_name}")
                                    return full_name
            except Exception as e:
                print(f"⚠️  GmailAdapter: Could not extract name from sent emails: {e}")

            # Last resort: parse email address
            if user_email:
                name_part = user_email.split("@")[0]
                name_words = name_part.replace(".", " ").replace("_", " ").replace("-", " ").split()
                formatted_name = " ".join(word.capitalize() for word in name_words)
                print(f"📝 GmailAdapter: Parsed name from email: {formatted_name}")
                return formatted_name

            return None

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to fetch user name - {e}")
            return None

    def _enforce_cache_size(self):
        """Enforce maximum cache size with LRU eviction (#3)."""

        if len(self._contacts_cache) > self._max_cache_size:
            # Remove oldest entry (earliest expiry time)
            oldest_key = min(
                self._contacts_cache.keys(), key=lambda k: self._contacts_cache[k][1]  # Sort by expiry time
            )
            del self._contacts_cache[oldest_key]

    def get_contact_info(self, email_address: str) -> Optional[Dict]:
        """
        Fetch contact information from Google Contacts (People API).

        Args:
            email_address: Email address to look up

        Returns:
            Contact dict with name, job title, company, phone, etc. or None
        """
        from datetime import datetime

        if not email_address:
            return None

        # Check cache with TTL (#3)
        if email_address in self._contacts_cache:
            info, expiry = self._contacts_cache[email_address]
            if datetime.now() < expiry:
                return info
            else:
                # Expired - remove from cache
                del self._contacts_cache[email_address]

        if not self.people_service:
            return None  # People API not available

        try:
            # Search for contact by email address
            # Use searchContacts to find the person
            results = (
                self.people_service.people()
                .searchContacts(
                    query=email_address,
                    readMask="names,emailAddresses,organizations,phoneNumbers,birthdays,biographies",
                )
                .execute()
            )

            contacts = results.get("results", [])
            if not contacts:
                # Cache negative result to avoid repeated API calls (with TTL)
                self._contacts_cache[email_address] = (None, datetime.now() + self._cache_ttl)
                self._enforce_cache_size()
                return None

            # Get the first matching contact
            person = contacts[0].get("person", {})

            # Extract contact information
            contact_info = {
                "email": email_address,
                "name": "",
                "job_title": "",
                "company": "",
                "phone": "",
                "birthday": "",
                "notes": "",
            }

            # Extract name
            names = person.get("names", [])
            if names:
                contact_info["name"] = names[0].get("displayName", "")

            # Extract job title and company
            organizations = person.get("organizations", [])
            if organizations:
                org = organizations[0]
                contact_info["job_title"] = org.get("title", "")
                contact_info["company"] = org.get("name", "")

            # Extract phone number
            phones = person.get("phoneNumbers", [])
            if phones:
                contact_info["phone"] = phones[0].get("value", "")

            # Extract birthday
            birthdays = person.get("birthdays", [])
            if birthdays:
                bday = birthdays[0].get("date", {})
                if bday:
                    month = bday.get("month", "")
                    day = bday.get("day", "")
                    if month and day:
                        contact_info["birthday"] = f"{month}/{day}"

            # Extract notes/biography
            biographies = person.get("biographies", [])
            if biographies:
                contact_info["notes"] = biographies[0].get("value", "")[:200]  # Limit to 200 chars

            # Cache the result with expiry time (#3)
            self._contacts_cache[email_address] = (contact_info, datetime.now() + self._cache_ttl)
            self._enforce_cache_size()

            print(f"📇 GmailAdapter: Fetched contact info for {email_address}: {contact_info.get('name', 'No name')}")
            return contact_info

        except Exception as e:
            # Common case: contact not found, don't spam logs
            if "not found" not in str(e).lower():
                print(f"⚠️  GmailAdapter: Could not fetch contact for {email_address} - {e}")

            # Cache negative result with TTL (#3)
            self._contacts_cache[email_address] = (None, datetime.now() + self._cache_ttl)
            self._enforce_cache_size()
            return None

    def batch_get_contacts(self, email_addresses: List[str]) -> Dict[str, Optional[Dict]]:
        """
        Fetch contact information for multiple email addresses.

        Args:
            email_addresses: List of email addresses to look up

        Returns:
            Dict mapping email -> contact info (or None if not found)
        """
        results = {}

        for email in email_addresses:
            if email:
                results[email] = self.get_contact_info(email)

        return results

    @gmail_retry(max_retries=3, base_delay=1.0)
    def get_message_headers(self, email_id: str) -> Optional[Dict[str, str]]:
        """
        Fetch email headers needed for threading (Message-ID, References).

        Args:
            email_id: Gmail message ID

        Returns:
            Dict with 'message_id', 'references', 'thread_id' or None if not found
        """
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return None

        try:
            message = self.service.users().messages().get(
                userId="me",
                id=email_id,
                format="full"
            ).execute()

            headers = message.get("payload", {}).get("headers", [])
            message_id = next((h["value"] for h in headers if h["name"].lower() == "message-id"), None)
            references = next((h["value"] for h in headers if h["name"].lower() == "references"), "")
            thread_id = message.get("threadId")

            return {
                "message_id": message_id,
                "references": references,
                "thread_id": thread_id
            }
        except Exception as e:
            print(f"❌ GmailAdapter: Error fetching message headers for {email_id}: {e}")
            return None

    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None,
                   in_reply_to_email_id: Optional[str] = None) -> bool:
        """
        Send an email via Gmail with proper threading support.

        Args:
            to: Recipient email address
            subject: Email subject
            body: Email body
            cc: Optional list of CC recipients
            in_reply_to_email_id: Gmail message ID to reply to (for threading)

        Returns:
            True if sent successfully
        """
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        import base64
        from email.mime.text import MIMEText

        # Create message
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject

        # Only add CC if it's a non-empty list with valid emails
        if cc:
            # Filter out empty strings and whitespace-only strings
            valid_cc = [email.strip() for email in cc if email and email.strip()]
            if valid_cc:
                message["cc"] = ", ".join(valid_cc)

        # CRITICAL: Add threading headers if this is a reply
        thread_id = None
        if in_reply_to_email_id:
            headers = self.get_message_headers(in_reply_to_email_id)
            if headers and headers.get("message_id"):
                # Set In-Reply-To header (REQUIRED for Gmail threading)
                message["In-Reply-To"] = headers["message_id"]

                # Set References header (maintains full conversation chain)
                references = headers.get("references", "")
                if references:
                    # Append original Message-ID to References chain
                    message["References"] = f"{references} {headers['message_id']}"
                else:
                    # Start References chain with original Message-ID
                    message["References"] = headers["message_id"]

                # Get thread ID for Gmail API
                thread_id = headers.get("thread_id")

                print(f"🔗 GmailAdapter: Threading reply to {in_reply_to_email_id} (thread: {thread_id})")

        # Encode message
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

        # Send with thread ID if replying
        send_body = {"raw": raw}
        if thread_id:
            send_body["threadId"] = thread_id

        self.service.users().messages().send(userId="me", body=send_body).execute()

        if thread_id:
            print(f"📤 GmailAdapter: Sent threaded reply to {to} (thread: {thread_id})")
        else:
            print(f"📤 GmailAdapter: Sent new email to {to}")
        return True

    @gmail_retry(max_retries=5, base_delay=1.0, silent_on_ssl_fail=True)
    def delete_email(self, email_id: str) -> bool:
        """Delete an email (move to trash) with auto-retry. Silently handles SSL errors."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        self.service.users().messages().trash(userId="me", id=email_id).execute()

        print(f"🗑️  GmailAdapter: Deleted email {email_id}")
        return True

    def trash_email(self, email_id: str) -> bool:
        """Alias for delete_email - moves email to trash."""
        return self.delete_email(email_id)

    @gmail_retry(max_retries=3, base_delay=1.0)
    def archive_email(self, email_id: str, mark_read: bool = True) -> bool:
        """Archive an email (remove INBOX label) and optionally mark as read."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        body = {"removeLabelIds": ["INBOX"]}
        if mark_read:
            body["removeLabelIds"].append("UNREAD")

        self.service.users().messages().modify(userId="me", id=email_id, body=body).execute()

        action = "Archived and marked as read" if mark_read else "Archived"
        print(f"📁 GmailAdapter: {action} email {email_id}")
        return True

    @gmail_retry(max_retries=3, base_delay=1.0)
    def mark_as_read(self, email_id: str) -> bool:
        """Mark an email as read."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        self.service.users().messages().modify(userId="me", id=email_id, body={"removeLabelIds": ["UNREAD"]}).execute()

        print(f"✓ GmailAdapter: Marked email {email_id} as read")
        return True

    @gmail_retry(max_retries=3, base_delay=1.0)
    def label_email(self, email_id: str, label: str) -> bool:
        """Apply a label to an email with auto-retry."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        # First, get or create the label
        label_id = self._get_or_create_label(label)

        if not label_id:
            return False

        # Apply the label
        self.service.users().messages().modify(userId="me", id=email_id, body={"addLabelIds": [label_id]}).execute()

        print(f"🏷️  GmailAdapter: Labeled email {email_id} as '{label}'")
        return True

    def _get_or_create_label(self, label_name: str) -> Optional[str]:
        """Get label ID or create if it doesn't exist."""
        try:
            # Get all labels
            results = self.service.users().labels().list(userId="me").execute()
            labels = results.get("labels", [])

            # Check if label exists
            for label in labels:
                if label["name"] == label_name:
                    return label["id"]

            # Create new label
            label_object = {"name": label_name, "labelListVisibility": "labelShow", "messageListVisibility": "show"}

            created_label = self.service.users().labels().create(userId="me", body=label_object).execute()

            print(f"🏷️  GmailAdapter: Created new label '{label_name}'")
            return created_label["id"]

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to get/create label - {e}")
            return None


# TODO: Implement Office365Adapter
