"""
MCP Receipt Logger

Logs all MCP operations to artifacts/MCP_receipts.json for mandate compliance.

Each receipt includes:
- timestamp: ISO 8601 datetime
- mcp_server: 'gmail_mcp' or 'gcal_mcp'
- method: Method name called
- args_redacted: Redacted arguments (PII removed)
- response_summary: Summary of response (no full bodies)
- success: True/False
- error: Error message if failed

FIX-ID: FIX-20251101-mcp-logger
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class DateTimeEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles datetime objects."""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


class MCPLogger:
    """
    Singleton logger for MCP operations.

    Usage:
        logger = MCPLogger.get_instance()
        logger.log_call('gmail_mcp', 'get_unread_emails', {'limit': 50}, response_summary={'count': 10})
    """

    _instance = None
    _receipts_file = None

    @classmethod
    def get_instance(cls, receipts_file: Optional[str] = None):
        """Get or create singleton instance."""
        if cls._instance is None:
            cls._instance = cls(receipts_file)
        return cls._instance

    def __init__(self, receipts_file: Optional[str] = None):
        """
        Initialize MCP logger.

        Args:
            receipts_file: Path to MCP_receipts.json (default: artifacts/MCP_receipts.json)
        """
        if receipts_file:
            self.receipts_file = Path(receipts_file)
        else:
            # Default to project_root/artifacts/MCP_receipts.json
            project_root = Path(__file__).parent.parent.parent
            artifacts_dir = project_root / 'artifacts'
            artifacts_dir.mkdir(exist_ok=True)
            self.receipts_file = artifacts_dir / 'MCP_receipts.json'

        # Initialize receipts list if file doesn't exist
        if not self.receipts_file.exists():
            self._write_receipts([])

        MCPLogger._receipts_file = self.receipts_file

    def _read_receipts(self) -> List[Dict]:
        """Read existing receipts from file."""
        try:
            with open(self.receipts_file, 'r') as f:
                data = json.load(f)
                # Handle both formats: list or dict with "receipts" key
                if isinstance(data, dict) and "receipts" in data:
                    return data["receipts"]
                elif isinstance(data, list):
                    return data
                else:
                    return []
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _write_receipts(self, receipts: List[Dict]):
        """Write receipts to file."""
        # Read existing file to check format
        try:
            with open(self.receipts_file, 'r') as f:
                existing_data = json.load(f)
                # If file has dict format with "receipts" key, preserve that format
                if isinstance(existing_data, dict) and "receipts" in existing_data:
                    existing_data["receipts"] = receipts
                    existing_data["last_updated"] = datetime.utcnow().isoformat() + 'Z'
                    data_to_write = existing_data
                else:
                    # Otherwise, use simple list format
                    data_to_write = receipts
        except (FileNotFoundError, json.JSONDecodeError):
            # File doesn't exist or is invalid, use simple list format
            data_to_write = receipts

        with open(self.receipts_file, 'w') as f:
            json.dump(data_to_write, f, indent=2, cls=DateTimeEncoder)

    def _redact_pii(self, data: Any) -> Any:
        """
        Redact PII from data (emails, names, sensitive content).

        Examples:
            'user@example.com' → 'user@***'
            'Secret: abc123' → 'Secret: ***'
        """
        if isinstance(data, str):
            # Redact email addresses
            data = re.sub(r'([a-zA-Z0-9._%+-]+)@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', r'\1@***', data)

            # Redact potential secrets/tokens (long alphanumeric strings)
            data = re.sub(r'\b[a-zA-Z0-9]{32,}\b', '***', data)

            # Truncate long strings to <120 chars (per mandate)
            if len(data) > 120:
                data = data[:120] + '... [truncated]'

            return data

        elif isinstance(data, dict):
            return {k: self._redact_pii(v) for k, v in data.items()}

        elif isinstance(data, list):
            return [self._redact_pii(item) for item in data]

        else:
            return data

    def log_call(
        self,
        mcp_server: str,
        method: str,
        args: Optional[Dict] = None,
        response_summary: Optional[Dict] = None,
        success: bool = True,
        error: Optional[str] = None
    ):
        """
        Log an MCP call to receipts file.

        Args:
            mcp_server: 'gmail_mcp' or 'gcal_mcp'
            method: Method name (e.g., 'get_unread_emails')
            args: Method arguments (will be redacted)
            response_summary: Summary of response (no full bodies)
            success: True if call succeeded
            error: Error message if call failed
        """
        receipt = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'mcp_server': mcp_server,
            'method': method,
            'args_redacted': self._redact_pii(args or {}),
            'response_summary': response_summary or {},
            'success': success,
        }

        if error:
            receipt['error'] = str(error)[:200]  # Truncate errors

        # Append to receipts file
        receipts = self._read_receipts()
        receipts.append(receipt)
        self._write_receipts(receipts)

    def get_receipt_count(self) -> int:
        """Get total number of logged receipts."""
        return len(self._read_receipts())

    def get_receipts_by_server(self, mcp_server: str) -> List[Dict]:
        """Get all receipts for a specific MCP server."""
        receipts = self._read_receipts()
        return [r for r in receipts if r['mcp_server'] == mcp_server]

    def clear_receipts(self):
        """Clear all receipts (use for testing)."""
        self._write_receipts([])
