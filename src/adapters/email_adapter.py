"""
Email Adapter - Abstract interface for email providers

Supports Gmail/Google Workspace and Office 365.
Implements: read, send, delete, archive, label, categorize
"""

from typing import List, Dict, Optional
from abc import ABC, abstractmethod


class EmailAdapter(ABC):
    """Abstract base class for email adapters."""

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the email service."""
        pass

    @abstractmethod
    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Fetch unread emails."""
        pass

    @abstractmethod
    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None) -> bool:
        """Send an email."""
        pass

    @abstractmethod
    def delete_email(self, email_id: str) -> bool:
        """Delete an email."""
        pass

    @abstractmethod
    def archive_email(self, email_id: str) -> bool:
        """Archive an email."""
        pass

    @abstractmethod
    def label_email(self, email_id: str, label: str) -> bool:
        """Apply a label to an email."""
        pass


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
                "priority": "high"
            },
            {
                "id": "mock-2",
                "from": "newsletter@marketing.com",
                "subject": "Weekly digest",
                "body": "Here's what happened this week...",
                "timestamp": "2025-10-25T09:00:00Z",
                "priority": "low"
            }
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
        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.service = None
        self.connected = False

    def connect(self) -> bool:
        """Connect to Gmail API."""
        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build

            # Create credentials object
            creds = Credentials(
                token=None,
                refresh_token=self.refresh_token,
                token_uri='https://oauth2.googleapis.com/token',
                client_id=self.client_id,
                client_secret=self.client_secret,
                scopes=[
                    'https://www.googleapis.com/auth/gmail.readonly',
                    'https://www.googleapis.com/auth/gmail.send',
                    'https://www.googleapis.com/auth/gmail.modify',
                ]
            )

            # Build Gmail service
            self.service = build('gmail', 'v1', credentials=creds)
            self.connected = True
            print("📧 GmailAdapter: Connected to Gmail API")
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
                is_retryable = any(x in error_str for x in ['SSL', 'socket', 'Connection', 'timeout', 'IncompleteRead'])

                if attempt < max_retries - 1 and is_retryable:
                    import time
                    delay = base_delay * (2 ** attempt)  # Exponential backoff: 1s, 2s, 4s
                    print(f"⚠️  GmailAdapter: Retrying in {delay}s due to: {type(e).__name__}")
                    time.sleep(delay)
                    continue
                else:
                    print(f"❌ GmailAdapter: Error fetching emails - {e}")
                    return []  # Return empty list instead of crashing

        return []  # All retries exhausted

    def _fetch_emails_attempt(self, limit: int) -> List[Dict]:
        """Single attempt to fetch emails (called by retry wrapper)."""
        # Query for unread messages
        results = self.service.users().messages().list(
            userId='me',
            maxResults=limit,
            q='is:unread'  # Only unread messages
        ).execute()

        messages = results.get('messages', [])

        if not messages:
            print("📧 GmailAdapter: No unread messages found")
            return []

        # Fetch full details for each message
        emails = []
        for msg in messages:
            # Retry logic for transient SSL errors
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    msg_data = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()
                    break  # Success, exit retry loop
                except Exception as e:
                    if attempt < max_retries - 1 and 'SSL' in str(e):
                        import time
                        time.sleep(0.5)  # Brief pause before retry
                        continue
                    raise  # Give up after retries

            try:
                # Parse email headers
                headers = {
                    h['name']: h['value']
                    for h in msg_data['payload'].get('headers', [])
                }

                # Extract body
                body = self._extract_body(msg_data['payload'])

                # Build email dict
                email = {
                    'id': msg['id'],
                    'from': headers.get('From', 'Unknown'),
                    'to': headers.get('To', ''),
                    'subject': headers.get('Subject', '(no subject)'),
                    'body': body,
                    'timestamp': headers.get('Date', ''),
                    'labels': msg_data.get('labelIds', []),
                    'snippet': msg_data.get('snippet', '')
                }

                emails.append(email)

            except Exception as e:
                print(f"⚠️  GmailAdapter: Error fetching message {msg['id']}: {e}")
                continue

        print(f"📧 GmailAdapter: Fetched {len(emails)} unread emails")
        return emails

    def _extract_body(self, payload: Dict) -> str:
        """Extract email body from message payload."""
        body = ""

        # Check if there's a body in the payload
        if 'body' in payload and 'data' in payload['body']:
            import base64
            body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')

        # Check for parts (multipart messages)
        elif 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        import base64
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html':
                    # Use HTML if plain text not available
                    if 'data' in part['body'] and not body:
                        import base64
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')

        # Truncate very long bodies
        if len(body) > 1000:
            body = body[:1000] + "... (truncated)"

        return body.strip()

    def send_email(self, to: str, subject: str, body: str, cc: Optional[List[str]] = None) -> bool:
        """Send an email via Gmail."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        try:
            import base64
            from email.mime.text import MIMEText

            # Create message
            message = MIMEText(body)
            message['to'] = to
            message['subject'] = subject

            if cc:
                message['cc'] = ', '.join(cc)

            # Encode message
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

            # Send
            self.service.users().messages().send(
                userId='me',
                body={'raw': raw}
            ).execute()

            print(f"📤 GmailAdapter: Sent email to {to}")
            return True

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to send email - {e}")
            return False

    def delete_email(self, email_id: str) -> bool:
        """Delete an email (move to trash)."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        try:
            self.service.users().messages().trash(
                userId='me',
                id=email_id
            ).execute()

            print(f"🗑️  GmailAdapter: Deleted email {email_id}")
            return True

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to delete email - {e}")
            return False

    def archive_email(self, email_id: str) -> bool:
        """Archive an email (remove INBOX label)."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        try:
            self.service.users().messages().modify(
                userId='me',
                id=email_id,
                body={'removeLabelIds': ['INBOX']}
            ).execute()

            print(f"📁 GmailAdapter: Archived email {email_id}")
            return True

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to archive email - {e}")
            return False

    def label_email(self, email_id: str, label: str) -> bool:
        """Apply a label to an email."""
        if not self.connected or not self.service:
            print("❌ GmailAdapter: Not connected")
            return False

        try:
            # First, get or create the label
            label_id = self._get_or_create_label(label)

            if not label_id:
                return False

            # Apply the label
            self.service.users().messages().modify(
                userId='me',
                id=email_id,
                body={'addLabelIds': [label_id]}
            ).execute()

            print(f"🏷️  GmailAdapter: Labeled email {email_id} as '{label}'")
            return True

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to label email - {e}")
            return False

    def _get_or_create_label(self, label_name: str) -> Optional[str]:
        """Get label ID or create if it doesn't exist."""
        try:
            # Get all labels
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])

            # Check if label exists
            for label in labels:
                if label['name'] == label_name:
                    return label['id']

            # Create new label
            label_object = {
                'name': label_name,
                'labelListVisibility': 'labelShow',
                'messageListVisibility': 'show'
            }

            created_label = self.service.users().labels().create(
                userId='me',
                body=label_object
            ).execute()

            print(f"🏷️  GmailAdapter: Created new label '{label_name}'")
            return created_label['id']

        except Exception as e:
            print(f"❌ GmailAdapter: Failed to get/create label - {e}")
            return None


# TODO: Implement Office365Adapter
