"""
Gmail MCP Wrapper

Wraps GmailAdapter to log all operations to MCP_receipts.json.
Drop-in replacement for GmailAdapter with automatic receipt logging.

FIX-ID: FIX-20251101-gmail-mcp-wrapper
"""

from functools import wraps
from typing import Any, Callable, Dict, List, Optional

from ..adapters.email_adapter import GmailAdapter
from .mcp_logger import MCPLogger


def log_mcp_call(method_name: str):
    """
    Decorator to log MCP calls.

    Wraps methods to automatically log to MCP_receipts.json.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            logger = MCPLogger.get_instance()

            # Prepare redacted args
            args_dict = {}
            if args:
                # Map positional args to param names (simplified)
                args_dict['args'] = str(args)[:100]
            if kwargs:
                args_dict.update(kwargs)

            try:
                # Call original method
                result = func(self, *args, **kwargs)

                # Log success with summary
                response_summary = self._summarize_response(method_name, result)
                logger.log_call(
                    mcp_server='gmail_mcp',
                    method=method_name,
                    args=args_dict,
                    response_summary=response_summary,
                    success=True
                )

                return result

            except Exception as e:
                # Log failure
                logger.log_call(
                    mcp_server='gmail_mcp',
                    method=method_name,
                    args=args_dict,
                    success=False,
                    error=str(e)
                )
                raise

        return wrapper
    return decorator


class GmailMCPWrapper(GmailAdapter):
    """
    Gmail MCP Wrapper - logs all operations to MCP_receipts.json.

    Drop-in replacement for GmailAdapter with automatic MCP receipt logging.

    Usage:
        gmail = GmailMCPWrapper(client_id, client_secret, refresh_token)
        gmail.connect()
        emails = gmail.get_unread_emails(limit=50)
        # -> Automatically logged to artifacts/MCP_receipts.json
    """

    def __init__(self, client_id: str, client_secret: str, refresh_token: str):
        """Initialize Gmail MCP wrapper."""
        super().__init__(client_id, client_secret, refresh_token)
        self.logger = MCPLogger.get_instance()

    def _summarize_response(self, method: str, result: Any) -> Dict:
        """
        Summarize response for logging (no full email bodies).

        Returns summary dict with counts, ids, success flags.
        """
        if result is None:
            return {}

        if isinstance(result, bool):
            return {'success': result}

        if isinstance(result, list):
            # Email list
            return {
                'count': len(result),
                'sample_ids': [item.get('id', '') for item in result[:3]] if result else []
            }

        if isinstance(result, dict):
            # Single email or response
            return {
                'id': result.get('id', ''),
                'has_subject': 'subject' in result,
                'has_body': 'body' in result
            }

        if isinstance(result, str):
            # String result (signature, email, etc.)
            return {'length': len(result), 'preview': result[:50] + '...' if len(result) > 50 else result}

        return {'type': str(type(result))}

    @log_mcp_call('connect')
    def connect(self) -> bool:
        """Connect to Gmail API (logged)."""
        return super().connect()

    @log_mcp_call('get_unread_emails')
    def get_unread_emails(self, limit: int = 50) -> List[Dict]:
        """Fetch unread emails (logged)."""
        return super().get_unread_emails(limit)

    @log_mcp_call('get_sent_emails')
    def get_sent_emails(self, max_results: int = 20) -> List[Dict]:
        """Fetch sent emails (logged)."""
        return super().get_sent_emails(max_results)

    @log_mcp_call('get_gmail_signature')
    def get_gmail_signature(self) -> Optional[str]:
        """Fetch Gmail signature (logged)."""
        return super().get_gmail_signature()

    @log_mcp_call('get_user_email')
    def get_user_email(self) -> Optional[str]:
        """Fetch user email address (logged)."""
        return super().get_user_email()

    @log_mcp_call('get_user_name')
    def get_user_name(self) -> Optional[str]:
        """Fetch user name (logged)."""
        return super().get_user_name()

    @log_mcp_call('get_contact_info')
    def get_contact_info(self, email_address: str) -> Optional[Dict]:
        """Fetch contact information (logged)."""
        return super().get_contact_info(email_address)

    @log_mcp_call('batch_get_contacts')
    def batch_get_contacts(self, email_addresses: List[str]) -> Dict[str, Optional[Dict]]:
        """Batch fetch contact information (logged)."""
        return super().batch_get_contacts(email_addresses)

    @log_mcp_call('get_message_headers')
    def get_message_headers(self, email_id: str) -> Optional[Dict[str, str]]:
        """Fetch email headers (logged)."""
        return super().get_message_headers(email_id)

    @log_mcp_call('send_email')
    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        cc: Optional[List[str]] = None,
        in_reply_to_email_id: Optional[str] = None
    ) -> bool:
        """Send email (logged)."""
        return super().send_email(to, subject, body, cc, in_reply_to_email_id)

    @log_mcp_call('delete_email')
    def delete_email(self, email_id: str) -> bool:
        """Delete email (logged)."""
        return super().delete_email(email_id)

    @log_mcp_call('trash_email')
    def trash_email(self, email_id: str) -> bool:
        """Trash email (logged)."""
        return super().trash_email(email_id)

    @log_mcp_call('archive_email')
    def archive_email(self, email_id: str, mark_read: bool = True) -> bool:
        """Archive email (logged)."""
        return super().archive_email(email_id, mark_read)

    @log_mcp_call('mark_as_read')
    def mark_as_read(self, email_id: str) -> bool:
        """Mark email as read (logged)."""
        return super().mark_as_read(email_id)

    @log_mcp_call('label_email')
    def label_email(self, email_id: str, label: str) -> bool:
        """Apply label to email (logged)."""
        return super().label_email(email_id, label)
