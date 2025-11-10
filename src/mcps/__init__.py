"""
MCP Wrapper Layer

Wraps existing Gmail/Calendar adapters to generate MCP receipts.
All operations are logged to artifacts/MCP_receipts.json for mandate compliance.

FIX-ID: FIX-20251101-mcp-wrappers
"""

from .gmail_mcp_wrapper import GmailMCPWrapper
from .gcal_mcp_wrapper import GCalMCPWrapper
from .mcp_logger import MCPLogger

__all__ = ['GmailMCPWrapper', 'GCalMCPWrapper', 'MCPLogger']
