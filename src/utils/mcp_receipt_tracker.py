#!/usr/bin/env python3
"""
MCP Receipt Tracker for Chat Console v2 (G6 requirement)

Tracks all MCP tool calls and generates receipts for inline display.
Receipts include: tool name, timestamp, truncated IDs, status.
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional, Any
import json
from pathlib import Path


@dataclass
class MCPReceipt:
    """Receipt for a single MCP tool call"""
    tool: str  # e.g., "gmail_mcp.draft.insert", "gcal_mcp.events.create"
    timestamp: str  # ISO format
    status: str  # "success", "error", "pending"
    result_id: Optional[str] = None  # Truncated ID (e.g., "draft_id:abc123...")
    full_id: Optional[str] = None  # Full ID (stored but not displayed)
    details: Optional[Dict[str, Any]] = None  # Additional context
    error: Optional[str] = None  # Error message if failed
    nonce: Optional[str] = None  # CLAUDE_NONCE for assurance (G1)

    def format_for_display(self) -> Dict:
        """Format receipt for frontend display"""
        display = {
            "tool": self.tool,
            "timestamp": self.timestamp,
            "status": self.status,
            "time_ago": self._format_time_ago()
        }

        if self.result_id:
            display["id"] = self.result_id

        if self.details:
            # Only include user-friendly details
            if "title" in self.details:
                display["title"] = self.details["title"]
            if "attendees" in self.details and self.details["attendees"] is not None:
                display["attendees_count"] = len(self.details["attendees"])
            if "start" in self.details:
                display["when"] = self.details["start"]

        if self.error:
            display["error"] = self.error

        return display

    def _format_time_ago(self) -> str:
        """Format timestamp as relative time"""
        try:
            ts = datetime.fromisoformat(self.timestamp.replace('Z', '+00:00'))
            now = datetime.now(ts.tzinfo)
            delta = now - ts

            if delta.total_seconds() < 60:
                return "just now"
            elif delta.total_seconds() < 3600:
                minutes = int(delta.total_seconds() / 60)
                return f"{minutes}m ago"
            elif delta.total_seconds() < 86400:
                hours = int(delta.total_seconds() / 3600)
                return f"{hours}h ago"
            else:
                days = int(delta.total_seconds() / 86400)
                return f"{days}d ago"
        except:
            return ""


class MCPReceiptTracker:
    """Global tracker for MCP tool calls"""

    def __init__(self, persist_path: Optional[str] = None, nonce: Optional[str] = None):
        self.receipts: List[MCPReceipt] = []
        self.persist_path = Path(persist_path) if persist_path else None
        self.nonce = nonce

        # Load existing receipts if persist_path exists
        if self.persist_path and self.persist_path.exists():
            try:
                with open(self.persist_path, 'r') as f:
                    data = json.load(f)
                    self.receipts = [MCPReceipt(**r) for r in data.get('receipts', [])]
            except:
                pass

    def track_gmail_draft_insert(
        self,
        draft_id: str,
        subject: str,
        status: str = "success",
        error: Optional[str] = None
    ) -> MCPReceipt:
        """Track Gmail draft insertion"""
        receipt = MCPReceipt(
            tool="gmail_mcp.draft.insert",
            timestamp=datetime.now().isoformat(),
            status=status,
            result_id=self._truncate_id(draft_id, "draft"),
            full_id=draft_id,
            details={"subject": subject},
            error=error,
            nonce=self.nonce
        )
        self.receipts.append(receipt)
        self._persist()
        return receipt

    def track_gcal_event_create(
        self,
        event_id: str,
        title: str,
        start: str,
        attendees: Optional[List[str]] = None,
        status: str = "success",
        error: Optional[str] = None
    ) -> MCPReceipt:
        """Track Google Calendar event creation"""
        receipt = MCPReceipt(
            tool="gcal_mcp.events.create",
            timestamp=datetime.now().isoformat(),
            status=status,
            result_id=self._truncate_id(event_id, "event"),
            full_id=event_id,
            details={
                "title": title,
                "start": start,
                "attendees": attendees or []  # Default to empty list if None
            },
            error=error,
            nonce=self.nonce
        )
        self.receipts.append(receipt)
        self._persist()
        return receipt

    def track_gcal_rsvp(
        self,
        event_id: str,
        event_title: str,
        rsvp_status: str,  # "accepted", "declined", "tentative"
        status: str = "success",
        error: Optional[str] = None
    ) -> MCPReceipt:
        """Track Google Calendar RSVP"""
        receipt = MCPReceipt(
            tool="gcal_mcp.events.rsvp",
            timestamp=datetime.now().isoformat(),
            status=status,
            result_id=self._truncate_id(event_id, "event"),
            full_id=event_id,
            details={
                "title": event_title,
                "rsvp": rsvp_status
            },
            error=error,
            nonce=self.nonce
        )
        self.receipts.append(receipt)
        self._persist()
        return receipt

    def track_custom(
        self,
        tool: str,
        result_id: Optional[str] = None,
        details: Optional[Dict] = None,
        status: str = "success",
        error: Optional[str] = None
    ) -> MCPReceipt:
        """Track a custom MCP tool call"""
        receipt = MCPReceipt(
            tool=tool,
            timestamp=datetime.now().isoformat(),
            status=status,
            result_id=self._truncate_id(result_id) if result_id else None,
            full_id=result_id,
            details=details,
            error=error,
            nonce=self.nonce
        )
        self.receipts.append(receipt)
        self._persist()
        return receipt

    def get_recent_receipts(self, limit: int = 10) -> List[MCPReceipt]:
        """Get most recent receipts"""
        return sorted(
            self.receipts,
            key=lambda r: r.timestamp,
            reverse=True
        )[:limit]

    def get_receipts_for_display(self, limit: int = 10) -> List[Dict]:
        """Get recent receipts formatted for frontend display"""
        recent = self.get_recent_receipts(limit)
        return [r.format_for_display() for r in recent]

    def clear_old_receipts(self, days: int = 7):
        """Clear receipts older than N days"""
        cutoff = datetime.now().timestamp() - (days * 86400)

        self.receipts = [
            r for r in self.receipts
            if datetime.fromisoformat(r.timestamp.replace('Z', '+00:00')).timestamp() >= cutoff
        ]
        self._persist()

    def _truncate_id(self, full_id: Optional[str], prefix: str = "id") -> str:
        """Truncate ID for display (first 8 chars)"""
        if not full_id:
            return f"{prefix}:unknown"

        # Keep first 8 chars after any prefix
        if ':' in full_id:
            parts = full_id.split(':')
            return f"{parts[0]}:{parts[1][:8]}..."
        else:
            return f"{prefix}:{full_id[:8]}..."

    def _persist(self):
        """Persist receipts to disk"""
        if not self.persist_path:
            return

        try:
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.persist_path, 'w') as f:
                json.dump({
                    "receipts": [asdict(r) for r in self.receipts],
                    "nonce": self.nonce,
                    "last_updated": datetime.now().isoformat()
                }, f, indent=2)
        except Exception as e:
            print(f"⚠️  Failed to persist MCP receipts: {e}")


# Global tracker instance
_global_tracker: Optional[MCPReceiptTracker] = None


def get_mcp_tracker() -> MCPReceiptTracker:
    """Get or create global MCP receipt tracker"""
    global _global_tracker

    if _global_tracker is None:
        import os
        nonce = os.getenv("CLAUDE_NONCE")
        _global_tracker = MCPReceiptTracker(
            persist_path="artifacts/MCP_receipts.json",
            nonce=nonce
        )

    return _global_tracker


def track_mcp_call(tool: str, **kwargs) -> MCPReceipt:
    """Convenience function to track an MCP call"""
    tracker = get_mcp_tracker()
    return tracker.track_custom(tool, **kwargs)
