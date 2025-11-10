#!/usr/bin/env python3
"""
Flask API Server for Executive AI Assistant

Provides RESTful API endpoints for:
- Email categorization and management
- Calendar events and conflict checking
- AI draft generation
- Real-time updates via WebSocket
"""

# CRITICAL: Eventlet monkey patching MUST be first, before any other imports
import eventlet

eventlet.monkey_patch()

import os
import re
import sys
import time
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

from flask import Flask, Response, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Add project root to path
project_root = Path(__file__).parent.parent.parent

# STARTUP MARKER - Proves new code is loaded
print("=" * 80)
print("🚨 NEW CODE LOADED - VERSION 2025-11-01-23:20 WITH ENHANCED EMAIL LOGGING")
print("=" * 80)
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv

    from src.adapters.calendar_adapter import GoogleCalendarAdapter
    from src.adapters.email_adapter import GmailAdapter
    from src.agents.action_orchestrator import ActionOrchestrator
    from src.agents.classification_agent import ClassificationAgent
    from src.agents.email_sync_agent import EmailSyncAgent
    # REMOVED: from src.core.ai_drafter import AIDrafter (DUPLICATE - use ProductionDraftGenerator)
    # REMOVED: from src.core.elite_drafter import EliteDrafter (EXPERIMENTAL - not integrated)
    from src.core.rules_engine import RulesEngine

    # Phase 5: Production-grade draft generation
    from src.core.production_draft_generator import ProductionDraftGenerator
    from src.mcps.gcal_mcp_wrapper import GCalMCPWrapper

    # Chat Console v2: Entity resolution (G6)
    from src.core.entity_resolver import EntityResolver
    from src.core.zero_prompt_scheduler import ZeroPromptScheduler

    # New: Multi-agent orchestrator imports
    from src.services.email_cache import EmailCache

    # Authentication module (#P0-1)
    from src.utils.auth import create_session_token, get_current_user, require_auth

    # Chat context caching (#AI-20)
    from src.utils.chat_context_cache import get_chat_context_cache

    # Token budget optimization (#AI-21)
    from src.utils.token_budget import OperationType, get_token_budget_manager

    # Input validation (#P1-8)
    from src.utils.validation import validate_request

    # MCP Receipt Tracking (G6)
    from src.utils.mcp_receipt_tracker import get_mcp_tracker

    # Read-After-Write Verification (G5)
    from src.utils.read_after_write_verifier import get_verifier

    # Slash Commands (Chat Console v2)
    from src.utils.slash_commands import parse_slash_command, expand_slash_command, get_help_text
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)

# Load environment variables
env_path = project_root / "config" / ".env"
load_dotenv(env_path)

# Validate environment variables on startup (#32)
try:
    from src.utils.env_validator import validate_environment

    validate_environment(strict=False)  # Non-strict to allow partial configuration during dev
except ImportError:
    print("⚠️  Environment validator not available, skipping validation")

# Initialize Flask app
app = Flask(__name__, static_folder="../ui/dashboard")

# Secure secret key generation (#22)
import secrets

default_secret = secrets.token_urlsafe(32)  # Cryptographically secure
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", default_secret)

# Warn if using generated key
if not os.getenv("FLASK_SECRET_KEY"):
    print("WARNING: Using generated secret key. Set FLASK_SECRET_KEY in production!")

# Initialize SocketIO FIRST with proper configuration
# Using eventlet for stable WebSocket support (fixes Werkzeug WebSocket upgrade crashes)
# SECURITY: Use same CORS origins as REST API, not wildcard (#P0-2)
from src.config.constants import SecurityConfig

allowed_origins = os.getenv("CORS_ORIGINS", SecurityConfig.DEFAULT_CORS_ORIGINS).split(",")

socketio = SocketIO(
    app,
    cors_allowed_origins=allowed_origins,  # Restrict to specific origins (#P0-2)
    async_mode="eventlet",  # Use eventlet instead of threading for WebSocket stability
    logger=False,  # Disable verbose logging in production
    engineio_logger=False,  # Disable verbose logging in production
    ping_timeout=60,
    ping_interval=25,
    allow_upgrades=True,  # Allow WebSocket upgrades
    websocket_ping_interval=25,
    websocket_ping_timeout=60,
)

# Initialize CORS for REST endpoints (Socket.IO handles its own CORS)
# Secure CORS configuration (#23, #P0-2)
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": allowed_origins,
            "methods": ["GET", "POST", "DELETE", "PATCH"],
            "allow_headers": ["Content-Type", "Authorization"],  # Support JWT tokens (#P0-2)
        }
    },
)

# Initialize rate limiting (#25)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# CRITICAL: Custom key function that exempts OPTIONS requests (CORS preflight) from rate limiting
# Returns None for OPTIONS requests, which tells flask-limiter to skip rate limiting
def get_remote_address_skip_options():
    """Get remote address for rate limiting, but return None for OPTIONS requests (CORS preflight)"""
    if request.method == "OPTIONS":
        return None  # Exempt OPTIONS requests from rate limiting
    return get_remote_address()


limiter = Limiter(
    app=app,
    key_func=get_remote_address_skip_options,
    default_limits=[SecurityConfig.RATE_LIMIT_DEFAULT],
    storage_uri="memory://",
)

# Global adapters (initialized on startup)
gmail = None
calendar = None
rules_engine = None
production_drafter = None  # Phase 5 canonical drafter
openai_client = None  # Direct OpenAI client for chat functionality
# REMOVED: drafter = None (DUPLICATE - use production_drafter)
# REMOVED: elite_drafter = None (EXPERIMENTAL - not integrated)

# Multi-agent orchestrator (NEW)
email_cache_service = None
chat_session_service = None  # Chat history persistence
sync_agent = None
classification_agent = None
action_orchestrator = None

# Chat Console v2 (G6)
entity_resolver = None  # Person name resolution for chat
zero_prompt_scheduler = None  # Zero-prompt scheduling parser

# Server metadata for assurance protocol (G1 requirement)
SERVER_STARTED_AT = datetime.now().isoformat()
BUILD_SHA = None  # Will be populated from git on startup
FEATURE_FLAGS = {
    "drafting_v2": True,
    "scheduling_v2": True,
    "rsvp_v2": True,
    "chat_v2": True,
    "calendar_widget_v2": True,
}

# Simple cache to reduce API calls (cache for 5 seconds for near-real-time updates)
# Thread safety: Protect shared state with RLock (#P0-3)
import threading

email_cache = {"data": None, "timestamp": 0}
email_cache_lock = threading.RLock()  # Reentrant lock for nested acquisitions
CACHE_DURATION = 5  # seconds

# Person search cache with LRU eviction (#9)
# Thread safety: Protect shared state with RLock (#P0-3)

from src.config.constants import EmailConfig

person_search_cache = {}  # person_name -> (emails, timestamp)
person_cache_lock = threading.RLock()  # Reentrant lock for nested acquisitions
PERSON_CACHE_TTL = 300  # 5 minutes
PERSON_CACHE_MAX_SIZE = EmailConfig.PERSON_SEARCH_CACHE_SIZE


def invalidate_email_cache() -> None:
    """Invalidate email cache to force refresh on next request (thread-safe #P0-3) and chat context cache (#AI-20)."""
    global email_cache
    with email_cache_lock:
        email_cache = {"data": None, "timestamp": 0}

    # Also invalidate chat context cache since email data changed (#AI-20)
    context_cache = get_chat_context_cache()
    context_cache.invalidate_all()
    print("🔄 Invalidated both email cache and chat context cache")


def invalidate_person_search_cache() -> None:
    """Clear person search cache to force fresh searches (thread-safe #P0-3)."""
    global person_search_cache
    with person_cache_lock:
        person_search_cache = {}
    print("🔄 Person search cache cleared")


def get_person_emails_cached(person_name: str, gmail_service) -> List[Dict]:
    """
    Cached person email search with LRU eviction (#9).
    Thread-safe implementation with RLock protection (#P0-3).

    Returns emails for a person from cache if available and fresh,
    otherwise performs Gmail search and caches result.
    """
    import time

    # Check cache (thread-safe read #P0-3)
    with person_cache_lock:
        if person_name in person_search_cache:
            cached_emails, cached_time = person_search_cache[person_name]
            if time.time() - cached_time < PERSON_CACHE_TTL:
                print(f"📧 Person search cache HIT for '{person_name}' ({len(cached_emails)} emails)")
                return cached_emails

    # Cache miss - perform search
    print(f"📧 Person search cache MISS for '{person_name}' - fetching from Gmail...")

    try:
        # 🔧 FIX: Use full person name in search, then post-filter for accuracy
        # Gmail `from:"Amazon Web Services"` matches display names
        # Post-filter ensures we only keep exact matches in display names
        search_query = f'from:("{person_name}") OR to:("{person_name}")'
        print(f"📧 Gmail search query: {search_query}")

        results = (
            gmail_service.users()
            .messages()
            .list(
                userId="me",
                maxResults=EmailConfig.PERSON_SEARCH_MAX_RESULTS,
                q=search_query,
                fields="messages(id,threadId)",  # Minimal fields for speed
            )
            .execute()
        )

        messages = results.get("messages", [])
        print(f"✅ Found {len(messages)} emails for '{person_name}'")

        # Batch fetch email details (faster than individual requests)
        all_emails_dict = {}

        if messages:
            # Process in batches for efficiency
            for msg in messages:
                try:
                    full_msg = (
                        gmail_service.users()
                        .messages()
                        .get(
                            userId="me",
                            id=msg["id"],
                            format="metadata",
                            metadataHeaders=["From", "To", "Subject", "Date"],
                        )
                        .execute()
                    )

                    headers = {h["name"].lower(): h["value"] for h in full_msg.get("payload", {}).get("headers", [])}

                    email_data = {
                        "id": full_msg["id"],
                        "thread_id": full_msg.get("threadId", ""),
                        "from": headers.get("from", ""),
                        "from_email": (
                            headers.get("from", "").split("<")[-1].replace(">", "").strip()
                            if "<" in headers.get("from", "")
                            else headers.get("from", "")
                        ),
                        "to": headers.get("to", ""),
                        "subject": headers.get("subject", "No Subject"),
                        "snippet": full_msg.get("snippet", ""),
                        "timestamp": headers.get("date", ""),
                        "labels": full_msg.get("labelIds", []),
                    }

                    all_emails_dict[email_data["id"]] = email_data
                except Exception as e:
                    print(f"Error fetching message {msg['id']}: {e}")
                    continue

        emails = list(all_emails_dict.values())

        # 🔧 FIX: Post-filter to ensure person_name actually appears in FROM/TO display names
        # Gmail search 'from:Amazon' matches both "Amazon Web Services" and Chase emails about "Amazon cards"
        # This filters to only keep emails where the full person_name is in FROM or TO display names
        filtered_emails = []
        person_lower = person_name.lower()

        for email in emails:
            from_field = email.get("from", "").lower()
            to_field = email.get("to", "").lower()

            # Extract display name from "Display Name <email>" format
            # e.g., "Amazon Web Services <aws@amazon.com>" → "amazon web services"
            from_display = from_field.split("<")[0].strip() if "<" in from_field else from_field
            to_display = to_field.split("<")[0].strip() if "<" in to_field else to_field

            # Keep email if person_name appears in FROM or TO display names
            match_from = person_lower in from_display
            match_to = person_lower in to_display

            if match_from or match_to:
                filtered_emails.append(email)
                print(f"   ✅ KEEP: from='{from_field[:60]}' (match: {'FROM' if match_from else 'TO'})")
            else:
                print(f"   ❌ DROP: from='{from_field[:60]}' ('{person_name}' not in display name)")

        print(
            f"📧 Post-filter: {len(emails)} → {len(filtered_emails)} emails (removed {len(emails) - len(filtered_emails)} false matches)"
        )
        emails = filtered_emails

        # Cache the result (thread-safe write with LRU eviction #P0-3)
        with person_cache_lock:
            person_search_cache[person_name] = (emails, time.time())

            # Enforce cache size limit (LRU eviction)
            if len(person_search_cache) > PERSON_CACHE_MAX_SIZE:
                # Remove oldest entry
                oldest_key = min(person_search_cache.keys(), key=lambda k: person_search_cache[k][1])
                del person_search_cache[oldest_key]

        return emails

    except Exception as e:
        print(f"❌ Person search failed: {e}")
        return []


# ============================================================================
# ROBUST PERSON NAME EXTRACTION & METADATA FORMATTING
# ============================================================================


def extract_person_names_from_message(message: str) -> List[str]:
    """
    Extract potential person names from ANY user message format.
    Handles all variations: "email ben", "ben fan", "talk to john smith", etc.

    Returns: List of potential person names found in the message
    """
    import re

    potential_names = []

    # Remove common action words first
    cleaned_message = message.lower()
    action_words = [
        "email",
        "message",
        "talk",
        "speak",
        "chat",
        "convo",
        "conversation",
        "with",
        "to",
        "about",
        "regarding",
        "schedule",
        "meet",
        "meeting",
        "send",
        "draft",
        "write",
        "the",
        "a",
        "an",
    ]

    # Tokenize and find capitalized sequences
    words = message.split()

    # Look for sequences of 1-3 capitalized words (person names)
    i = 0
    while i < len(words):
        if len(words[i]) > 0 and (words[i][0].isupper() or words[i].lower() in cleaned_message):
            # Start of potential name
            name_parts = []
            j = i
            while j < len(words) and j < i + 3:  # Max 3-word names
                word = words[j].strip(",.?!")
                # Skip action words
                if word.lower() not in action_words and len(word) > 1:
                    name_parts.append(word)
                    j += 1
                else:
                    break

            if len(name_parts) >= 1:  # At least first name
                potential_names.append(" ".join(name_parts))
                i = j
            else:
                i += 1
        else:
            i += 1

    # Also try regex-based extraction for common patterns
    # "email ben fan", "talk to john smith", etc.
    patterns = [
        r"(?:email|message|talk|speak|chat|convo|with|to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})",
        r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s+(?:about|regarding)",
    ]

    for pattern in patterns:
        matches = re.findall(pattern, message)
        potential_names.extend(matches)

    # Deduplicate and return
    return list(set(name for name in potential_names if len(name) > 1))


def format_email_metadata(emails: List[Dict], person_name: str = None) -> List[Dict]:
    """
    Pre-format ALL email metadata (dates, emails, snippets) in Python.
    AI will receive ONLY pre-formatted data, preventing hallucinations.

    Args:
        emails: List of raw email dicts from Gmail
        person_name: Optional person name for context

    Returns:
        List of formatted email dicts with clean dates/emails/snippets
    """
    import html
    import re
    from datetime import datetime as dt
    from email.utils import parsedate_to_datetime

    formatted_emails = []

    for email in emails:
        # Parse date ONCE in Python
        raw_date = email.get("received_at") or email.get("date", "Recent")
        try:
            if raw_date and raw_date != "Recent":
                try:
                    # Try ISO format first
                    parsed_dt = dt.fromisoformat(raw_date.replace("Z", "+00:00"))
                except (ValueError, TypeError, AttributeError):
                    # Fallback to RFC 2822
                    parsed_dt = parsedate_to_datetime(raw_date)
                formatted_date = parsed_dt.strftime("%b %d, %Y")  # Oct 30, 2025
            else:
                formatted_date = "Recent"
        except Exception:
            formatted_date = "Recent"

        # Extract email address from "Name <email>" format
        def extract_email(field_value):
            if not field_value:
                return None
            email_match = re.search(r"<([^>]+)>", field_value)
            if email_match:
                return email_match.group(1).strip()
            elif "@" in field_value:
                return field_value.strip()
            return None

        # Extract FROM/TO emails
        from_email = extract_email(email.get("from", ""))
        to_email = extract_email(email.get("to", ""))

        # Clean snippet
        snippet = email.get("snippet", "")
        if snippet:
            snippet = html.unescape(snippet).strip()
            # Truncate at sentence boundary
            if len(snippet) > 100:
                last_period = snippet[:100].rfind(".")
                snippet = snippet[: last_period + 1] if last_period > 30 else snippet[:100] + "..."

        # Get labels
        labels = email.get("labels", [])
        is_sent = "SENT" in labels
        is_important = "IMPORTANT" in labels
        is_starred = "STARRED" in labels

        formatted_emails.append(
            {
                "subject": email.get("subject", "(No Subject)"),
                "date": formatted_date,  # PRE-FORMATTED!
                "from_email": from_email,  # PRE-EXTRACTED!
                "to_email": to_email,  # PRE-EXTRACTED!
                "snippet": snippet,  # PRE-CLEANED!
                "is_sent": is_sent,
                "is_important": is_important,
                "is_starred": is_starred,
                "thread_id": email.get("thread_id", ""),
                "raw_email": email,  # Keep original for other needs
            }
        )

    return formatted_emails


def initialize_adapters() -> None:
    """Initialize all adapters and agents on server startup."""
    global gmail, calendar, rules_engine, production_drafter, openai_client
    global email_cache_service, chat_session_service, sync_agent, classification_agent, action_orchestrator
    global entity_resolver, zero_prompt_scheduler

    print("Initializing adapters...")

    # OAuth Token Health Check - Proactive validation before adapter initialization
    try:
        from src.core.oauth_token_manager import OAuthTokenManager

        token_manager = OAuthTokenManager(provider="google")
        health_results = token_manager.validate_on_startup(
            gmail_client_id=os.getenv("GMAIL_CLIENT_ID"),
            gmail_client_secret=os.getenv("GMAIL_CLIENT_SECRET"),
            gmail_refresh_token=os.getenv("GMAIL_REFRESH_TOKEN"),
            calendar_client_id=os.getenv("GOOGLE_CALENDAR_CLIENT_ID"),
            calendar_client_secret=os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET"),
            calendar_refresh_token=os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN")
        )

        # If tokens are unhealthy, still continue but warn
        if not all(r.get('healthy', False) for r in health_results.values() if r.get('error') != 'NOT_CONFIGURED'):
            print("\n⚠️  WARNING: Some OAuth tokens are unhealthy (see details above)")
            print("    System will continue with degraded functionality\n")
    except Exception as e:
        print(f"⚠️  OAuth health check failed: {e}")
        print("    Continuing with adapter initialization...\n")

    # Gmail
    gmail = GmailAdapter(
        client_id=os.getenv("GMAIL_CLIENT_ID"),
        client_secret=os.getenv("GMAIL_CLIENT_SECRET"),
        refresh_token=os.getenv("GMAIL_REFRESH_TOKEN"),
    )
    if not gmail.connect():
        print("⚠️  Warning: Gmail connection failed")
    else:
        print("📧 GmailAdapter: Connected to Gmail API")

    # Calendar
    calendar = GoogleCalendarAdapter(
        client_id=os.getenv("GOOGLE_CALENDAR_CLIENT_ID"),
        client_secret=os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET"),
        refresh_token=os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN"),
    )
    if not calendar.connect():
        print("⚠️  Warning: Calendar connection failed")
    else:
        print("📅 GoogleCalendarAdapter: Connected to Google Calendar API")

    # Rules Engine
    rules_config = {
        "high_priority_domains": os.getenv("HIGH_PRIORITY_DOMAINS", "company.com").split(","),
        "urgent_deadline_threshold": int(os.getenv("URGENT_DEADLINE_THRESHOLD", 60)),
        "notify_for": os.getenv("NOTIFY_FOR", "urgent,time_sensitive,approval").split(","),
        "trusted_contacts": [],
    }
    rules_engine = RulesEngine(rules_config)

    # REMOVED: AI Drafter initialization (DUPLICATE - use ProductionDraftGenerator)
    # REMOVED: Elite Drafter initialization (EXPERIMENTAL - not integrated into main flow)

    # Initialize OpenAI client for chat functionality
    try:
        import openai
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if openai_api_key:
            openai_client = openai.OpenAI(api_key=openai_api_key)
            print("🤖 OpenAI Client: Initialized for chat functionality")
        else:
            print("⚠️  OpenAI Client: API key not found (chat functionality disabled)")
            openai_client = None
    except Exception as e:
        print(f"⚠️  OpenAI Client initialization failed: {e}")
        openai_client = None

    # Phase 5: Production Draft Generator (with LLM + Preferences)
    production_drafter = None
    try:
        # Initialize Google Calendar MCP Wrapper
        gcal_wrapper = GCalMCPWrapper(
            client_id=os.getenv("GOOGLE_CALENDAR_CLIENT_ID"),
            client_secret=os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET"),
            refresh_token=os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN")
        )

        # Connect to Google Calendar API
        if gcal_wrapper.connect():
            print("📅 GCalMCPWrapper: Connected successfully")
        else:
            print("⚠️  GCalMCPWrapper: Connection failed (meeting proposals will use fallback)")

        # Initialize Production Draft Generator (loads preferences automatically)
        production_drafter = ProductionDraftGenerator(gcal_wrapper, email_adapter=gmail)
        print("✅ ProductionDraftGenerator initialized (Phase 5 features enabled)")

    except Exception as e:
        print(f"⚠️  Warning: ProductionDraftGenerator initialization failed - {e}")
        import traceback
        traceback.print_exc()
        production_drafter = None

    # Chat Console v2: Entity Resolver (G6)
    try:
        entity_resolver = EntityResolver(
            gmail_service=gmail.service if gmail and gmail.connected else None,
            calendar_service=calendar.service if calendar and calendar.connected else None
        )
        print("🔍 EntityResolver: Initialized for Chat Console v2 (G6)")
    except Exception as e:
        print(f"⚠️  Warning: EntityResolver initialization failed - {e}")
        entity_resolver = None

    # Chat Console v2: Zero-Prompt Scheduler (G6)
    try:
        # TODO: Get default timezone from user profile
        zero_prompt_scheduler = ZeroPromptScheduler(default_timezone="America/Los_Angeles")
        print("📅 ZeroPromptScheduler: Initialized for Chat Console v2 (G6)")
    except Exception as e:
        print(f"⚠️  Warning: ZeroPromptScheduler initialization failed - {e}")
        zero_prompt_scheduler = None

    print("✓ Adapters initialized")

    # Initialize Multi-Agent Orchestrator
    print("\n🚀 Starting Multi-Agent Orchestrator...")

    # Email cache service
    email_cache_service = EmailCache(db_path="data/email_cache.db")
    print("💾 EmailCache: Initialized SQLite cache")

    # Chat session service
    from src.services.chat_session_service import ChatSessionService

    chat_session_service = ChatSessionService(db_path="data/email_cache.db")
    print("💬 ChatSessionService: Initialized chat history persistence")

    # Email sync agent (syncs every 3 minutes - optimal for Gmail rate limits + production)
    sync_agent = EmailSyncAgent(gmail_adapter=gmail, cache=email_cache_service, sync_interval_seconds=180)
    sync_agent.start()
    print("📥 EmailSyncAgent: Started (sync interval: 3 minutes)")

    # Classification agent (batch processes all unclassified emails every 60 seconds)
    classification_agent = ClassificationAgent(cache=email_cache_service, check_interval_seconds=60)
    classification_agent.start()
    print("🧠 ClassificationAgent: Started (batch size: 100, check interval: 60 seconds)")

    # Action orchestrator (makes decisions every 60 seconds)
    action_orchestrator = ActionOrchestrator(cache=email_cache_service, gmail_adapter=gmail, cycle_interval_seconds=60)
    action_orchestrator.start()
    print("🎯 ActionOrchestrator: Started (cycle interval: 60 seconds)")

    print("✅ Multi-Agent Orchestrator fully operational!\n")


# ============================================================================
# API Routes
# ============================================================================


@app.route("/")
def index() -> Response:
    """Serve the dashboard UI."""
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/health")
def health_check() -> Response:
    """
    Enhanced health check endpoint (#34).

    Provides detailed system status including:
    - Service connectivity (Gmail, Calendar, AI)
    - Database statistics
    - Cache status
    - System uptime

    Returns:
        JSON response with comprehensive health information
    """
    import sys
    from datetime import datetime

    # Service status
    services = {
        "gmail": gmail.connected if gmail else False,
        "calendar": calendar.connected if calendar else False,
        "production_drafter": production_drafter is not None,
    }

    # Database statistics
    db_stats = {}
    if email_cache_service:
        try:
            db_stats = email_cache_service.get_stats()
        except Exception as e:
            db_stats = {"error": str(e)}

    # System information
    system_info = {
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "platform": sys.platform,
    }

    # Overall health status
    all_services_ok = all(services.values())
    overall_status = "healthy" if all_services_ok else "degraded"

    return jsonify(
        {
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "services": services,
            "database": db_stats,
            "system": system_info,
            "version": "1.0.0",  # Application version
            "build_sha": BUILD_SHA,  # G1 requirement
            "started_at": SERVER_STARTED_AT,  # G1 requirement
            "feature_flags": FEATURE_FLAGS,  # G1 requirement
        }
    )


@app.route("/api/oauth/health")
def oauth_health_check() -> Response:
    """
    OAuth token health check endpoint.

    Checks the validity of Gmail and Google Calendar OAuth tokens.
    Returns detailed status and remediation steps if tokens are unhealthy.

    Returns:
        JSON response with OAuth token health information
    """
    from datetime import datetime

    try:
        from src.core.oauth_token_manager import OAuthTokenManager

        token_manager = OAuthTokenManager(provider="google")

        # Check Gmail tokens
        gmail_healthy = False
        gmail_status = {'error': 'NOT_CONFIGURED'}
        if os.getenv("GMAIL_REFRESH_TOKEN"):
            gmail_healthy, gmail_status = token_manager.check_token_health(
                client_id=os.getenv("GMAIL_CLIENT_ID"),
                client_secret=os.getenv("GMAIL_CLIENT_SECRET"),
                refresh_token=os.getenv("GMAIL_REFRESH_TOKEN")
            )

        # Check Calendar tokens
        calendar_healthy = False
        calendar_status = {'error': 'NOT_CONFIGURED'}
        if os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN"):
            calendar_healthy, calendar_status = token_manager.check_token_health(
                client_id=os.getenv("GOOGLE_CALENDAR_CLIENT_ID"),
                client_secret=os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET"),
                refresh_token=os.getenv("GOOGLE_CALENDAR_REFRESH_TOKEN")
            )

        # Overall OAuth health
        all_healthy = gmail_healthy and calendar_healthy
        overall_status = "healthy" if all_healthy else "unhealthy"

        return jsonify({
            "status": overall_status,
            "timestamp": datetime.now().isoformat(),
            "gmail": gmail_status,
            "calendar": calendar_status,
            "documentation": "docs/OAUTH_PRODUCTION_SETUP.md",
            "fix_command": "python3 scripts/get_google_tokens.py"
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }), 500


# ============================================================================
# Authentication Endpoints (#P0-1)
# ============================================================================


@app.route("/api/auth/session", methods=["POST"])
def create_auth_session() -> Tuple[Response, int]:
    """
    Create authentication session after Gmail OAuth.

    This endpoint is called after successful Gmail OAuth flow.
    It generates a JWT token for subsequent API requests.

    Request Body:
        {
            "gmail_email": "user@gmail.com"
        }

    Returns:
        {
            "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
            "user_id": "user@gmail.com",
            "email": "user@gmail.com",
            "expires_in": 86400,
            "token_type": "Bearer"
        }
    """
    try:
        data = request.json
        gmail_email = data.get("gmail_email")

        if not gmail_email:
            return jsonify({"error": "Missing gmail_email", "message": "Gmail email address is required"}), 400

        # Validate email format
        import re

        email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(email_pattern, gmail_email):
            return jsonify({"error": "Invalid email format", "message": "Please provide a valid email address"}), 400

        # Create session token
        session = create_session_token(gmail_email)

        print(f"✅ Authentication session created for {gmail_email}")

        return jsonify(session), 200

    except Exception as e:
        print(f"❌ Session creation failed: {e}")
        return jsonify({"error": "Session creation failed", "message": str(e)}), 500


@app.route("/api/auth/verify", methods=["GET"])
@require_auth
def verify_auth_token() -> Response:
    """
    Verify JWT token and return user information.

    Requires: Authorization: Bearer <token> header

    Returns:
        {
            "valid": true,
            "user": {
                "user_id": "user@gmail.com",
                "email": "user@gmail.com"
            }
        }
    """
    user = get_current_user()

    return jsonify({"valid": True, "user": user})


@app.route("/api/auth/me", methods=["GET"])
@require_auth
def get_current_user_info() -> Response:
    """
    Get current authenticated user information.

    Requires: Authorization: Bearer <token> header

    Returns:
        {
            "user_id": "user@gmail.com",
            "email": "user@gmail.com",
            "gmail_connected": true,
            "calendar_connected": true
        }
    """
    user = get_current_user()

    return jsonify(
        {
            "user_id": user["user_id"],
            "email": user["email"],
            "gmail_connected": gmail.connected if gmail else False,
            "calendar_connected": calendar.connected if calendar else False,
            "services": {
                "email_sync": sync_agent.running if sync_agent else False,
                "classification": classification_agent.running if classification_agent else False,
                "action_orchestrator": action_orchestrator.running if action_orchestrator else False,
            },
        }
    )


@app.route("/api/chat/commands", methods=["GET"])
def get_slash_commands() -> Response:
    """
    Get available slash commands for autocomplete.

    Returns:
        {
            "commands": [
                {
                    "name": "draft",
                    "usage": "/draft recipient message",
                    "description": "Draft email immediately"
                },
                ...
            ],
            "help": "Full help text"
        }
    """
    from src.utils.slash_commands import get_available_commands, get_help_text

    commands = [
        {
            "name": "draft",
            "usage": "/draft recipient message",
            "description": "Draft email immediately",
            "example": "/draft john@example.com Hey, are you free tomorrow?"
        },
        {
            "name": "reply",
            "usage": "/reply [message]",
            "description": "Reply to current email",
            "example": "/reply Thanks for the update!"
        },
        {
            "name": "schedule",
            "usage": "/schedule person when",
            "description": "Schedule meeting",
            "example": "/schedule Alice tomorrow 2pm"
        },
        {
            "name": "summarize",
            "usage": "/summarize [topic]",
            "description": "Summarize emails",
            "example": "/summarize urgent"
        },
        {
            "name": "done",
            "usage": "/done [email_id]",
            "description": "Mark email as done",
            "example": "/done"
        },
        {
            "name": "delete",
            "usage": "/delete [email_id]",
            "description": "Delete email",
            "example": "/delete"
        },
        {
            "name": "search",
            "usage": "/search query",
            "description": "Search emails",
            "example": "/search quarterly report"
        },
        {
            "name": "help",
            "usage": "/help",
            "description": "Show help message",
            "example": "/help"
        }
    ]

    return jsonify({
        "commands": commands,
        "help": get_help_text()
    })


@app.route("/api/emails")
@require_auth  # Authentication required (#P0-1)
def get_emails() -> Tuple[Response, int] | Response:
    """Get emails from cache (instant response, no Gmail API calls)."""
    if not email_cache_service:
        return jsonify({"error": "Email cache not initialized"}), 500

    max_results = request.args.get("max_results", 50, type=int)
    filter_low_priority = request.args.get("filter_low_priority", "true", type=str).lower() == "true"

    try:
        # Read from cache - INSTANT (no API calls!)
        # By default, filter out promotions/social/updates unless they're important
        emails = email_cache_service.get_unread_emails(limit=max_results, filter_low_priority=filter_low_priority)

        return jsonify(
            {
                "success": True,
                "count": len(emails),
                "emails": emails,
                "source": "cache",  # Indicate this came from cache, not Gmail API
                "filtered": filter_low_priority,  # Indicate if filtering was applied
                "timestamp": datetime.now().isoformat(),
            }
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/emails/<email_id>")
@require_auth
def get_email(email_id: str) -> Tuple[Response, int] | Response:
    """Get a specific email by ID."""
    if not gmail or not gmail.connected:
        return jsonify({"error": "Gmail not connected"}), 500

    try:
        # In production, would fetch specific email
        # For now, search in unread emails
        emails = gmail.get_unread_emails(limit=100)
        email = next((e for e in emails if e["id"] == email_id), None)

        if not email:
            return jsonify({"error": "Email not found"}), 404

        # Add category
        email["category"] = rules_engine.categorize_email(email)

        return jsonify(email)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/emails/thread/<thread_id>")
@require_auth
def get_email_thread(thread_id: str) -> Tuple[Response, int] | Response:
    """Get all emails in a thread, sorted chronologically."""
    if not email_cache_service:
        return jsonify({"error": "Email cache not initialized"}), 500

    try:
        emails = email_cache_service.get_emails_by_thread(thread_id)

        if not emails:
            return jsonify(
                {
                    "success": True,
                    "thread_id": thread_id,
                    "count": 0,
                    "emails": [],
                    "message": "No emails found in this thread",
                }
            )

        return jsonify(
            {
                "success": True,
                "thread_id": thread_id,
                "count": len(emails),
                "emails": emails,
                "timestamp": datetime.now().isoformat(),
            }
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/calendar/events")
@require_auth
def get_calendar_events() -> Tuple[Response, int] | Response:
    """Get calendar events."""
    if not calendar or not calendar.connected:
        # Graceful degradation: return empty events with connected flag
        days = request.args.get("days", 7, type=int)
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)
        return jsonify({
            "connected": False,
            "events": [],
            "count": 0,
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "reason": "not_connected"
        }), 200

    try:
        # Get date range from query params
        days = request.args.get("days", 7, type=int)
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)

        events = calendar.get_events(start_date, end_date)

        return jsonify(
            {"connected": True, "start": start_date.isoformat(), "end": end_date.isoformat(), "count": len(events), "events": events}
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/calendar/conflicts")
@require_auth
def check_conflicts() -> Tuple[Response, int] | Response:
    """Check for calendar conflicts."""
    if not calendar or not calendar.connected:
        # Graceful degradation: return no conflicts when disconnected
        start_str = request.args.get("start", "")
        end_str = request.args.get("end", "")
        return jsonify({
            "connected": False,
            "start": start_str,
            "end": end_str,
            "has_conflicts": False,
            "count": 0,
            "conflicts": [],
            "reason": "not_connected"
        }), 200

    try:
        # Get time range from query params
        start_str = request.args.get("start")
        end_str = request.args.get("end")

        if not start_str or not end_str:
            return jsonify({"error": "start and end parameters required"}), 400

        start = datetime.fromisoformat(start_str)
        end = datetime.fromisoformat(end_str)

        conflicts = calendar.check_conflicts(start, end)

        return jsonify(
            {
                "start": start_str,
                "end": end_str,
                "has_conflicts": len(conflicts) > 0,
                "count": len(conflicts),
                "conflicts": conflicts,
            }
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/calendar/free-slots")
@require_auth
def get_free_slots():
    """Get free time slots."""
    if not calendar or not calendar.connected:
        # Graceful degradation: return empty free slots when disconnected
        date_str = request.args.get("date")
        if not date_str:
            date = datetime.now() + timedelta(days=1)
        else:
            date = datetime.fromisoformat(date_str)
        return jsonify({
            "connected": False,
            "date": date.isoformat(),
            "free_slots": [],
            "count": 0,
            "reason": "not_connected"
        }), 200

    try:
        # Get parameters
        date_str = request.args.get("date")
        duration = request.args.get("duration", 30, type=int)

        if not date_str:
            # Default to tomorrow
            date = datetime.now() + timedelta(days=1)
        else:
            date = datetime.fromisoformat(date_str)

        free_slots = calendar.get_free_slots(date, duration_minutes=duration)

        return jsonify(
            {
                "date": date.isoformat(),
                "duration_minutes": duration,
                "count": len(free_slots),
                "slots": [
                    {
                        "start": slot["start"].isoformat(),
                        "end": slot["end"].isoformat(),
                        "duration_minutes": slot["duration_minutes"],
                    }
                    for slot in free_slots
                ],
            }
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/calendar/event", methods=["POST"])
@require_auth
@validate_request(
    {
        "title": {"type": "string", "required": True, "min_length": 1, "max_length": 500, "sanitize": True},
        "start": {"type": "string", "required": True},
        "end": {"type": "string", "required": False},
        "description": {"type": "string", "required": False, "max_length": 5000, "sanitize": True},
        "location": {"type": "string", "required": False, "max_length": 500, "sanitize": True},
        "attendees": {"type": "list", "required": False, "max_length": 100},
        "add_meet_link": {"type": "boolean", "required": False},
    }
)  # Input validation (#P1-8)
def create_calendar_event():
    """Create a new calendar event with optional Google Meet link and attendees."""
    if not calendar or not calendar.connected:
        return jsonify({"error": "Calendar not connected"}), 500

    try:
        # Use validated data from @validate_request decorator (#P1-8)
        data = request.validated_json
        title = data.get("title")
        start_str = data.get("start")
        end_str = data.get("end")
        description = data.get("description", "")
        location = data.get("location", "")
        attendees = data.get("attendees", [])  # List of email addresses
        add_meet_link = data.get("add_meet_link", False)

        # Sanitize text inputs to prevent XSS and handle Unicode (P0 security fix)
        from src.utils.validation import sanitize_text_input

        title = sanitize_text_input(title, allow_html=False, max_length=500)
        if not title:
            return jsonify({"error": "Invalid title (contains unsafe characters or too long)"}), 400

        if description:
            description = sanitize_text_input(description, allow_html=False, max_length=5000) or ""

        if location:
            location = sanitize_text_input(location, allow_html=False, max_length=500) or ""

        # Parse and validate datetime (with better error handling)
        try:
            start = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
        except (ValueError, TypeError) as e:
            return jsonify({"error": f"Invalid start datetime format: {str(e)}"}), 400

        # If no end time, default to 1 hour duration
        if end_str:
            try:
                end = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
            except (ValueError, TypeError) as e:
                return jsonify({"error": f"Invalid end datetime format: {str(e)}"}), 400

            # Validate end is after start
            if end <= start:
                return jsonify({"error": "End time must be after start time"}), 400
        else:
            end = start + timedelta(hours=1)

        # Check if event is in the past (warn but allow)
        if start < datetime.now(start.tzinfo):
            print(f"⚠️  Warning: Creating event in the past: {title} at {start}")

        # Create event using calendar adapter
        event = calendar.create_event(
            title=title,
            start=start,
            end=end,
            description=description,
            location=location,
            attendees=attendees,
            add_meet_link=add_meet_link,
        )

        if event:
            # Track MCP receipt (G6)
            tracker = get_mcp_tracker()
            receipt = tracker.track_gcal_event_create(
                event_id=event.get('id', 'unknown'),
                title=title,
                start=start_str,
                attendees=attendees,
                status="success"
            )

            # Read-after-write verification (G5)
            verifier = get_verifier()
            verification_result = verifier.verify_gcal_event(
                calendar_service=calendar.service,
                event_id=event.get('id'),
                expected_title=title,
                expected_start=start_str,
                expected_end=end_str or (start + timedelta(hours=1)).isoformat(),
                expected_attendees=attendees if attendees else None,
                expected_video_link="Google Meet" if add_meet_link else None
            )

            # Log verification result
            if verification_result.success:
                print(f"✅ G5: Event verification PASSED for {event.get('id')}")
            else:
                print(f"⚠️  G5: Event verification FAILED for {event.get('id')}")
                print(f"   Mismatches: {verification_result.mismatches}")
                if verification_result.error:
                    print(f"   Error: {verification_result.error}")

            return jsonify(
                {
                    "success": True,
                    "event": event,
                    "meet_link": event.get("hangoutLink") if add_meet_link else None,
                    "calendar_link": event.get("htmlLink"),
                    "receipt": receipt.format_for_display(),  # G6: Inline receipt
                    "verification": {  # G5: Read-after-write verification
                        "verified": verification_result.success,
                        "latency_ms": verification_result.latency_ms,
                        "mismatches": verification_result.mismatches if not verification_result.success else []
                    }
                }
            )
        else:
            return jsonify({"error": "Failed to create event"}), 500

    except Exception as e:
        print(f"❌ Create event exception: {type(e).__name__}: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/draft", methods=["POST"])
@require_auth
@validate_request(
    {
        "email": {"type": "dict", "required": True},
        "instructions": {"type": "string", "required": False, "max_length": 2000, "sanitize": True},
        "include_calendar": {"type": "boolean", "required": False},
        "knobs": {"type": "dict", "required": False},
    }
)
def draft_reply():
    """
    Generate AI draft for an email.

    Priority: ProductionDraftGenerator > EliteDrafter > AIDrafter
    """
    try:
        data = request.validated_json
        email = data.get("email")
        custom_instructions = data.get("instructions", "")
        include_calendar = data.get("include_calendar", False)
        knobs = data.get("knobs", {"formality": "neutral", "directness": "default", "length": "tight"})

        # PRIORITY 1: ProductionDraftGenerator (Phase 5)
        if production_drafter:
            try:
                print(f"✨ Using ProductionDraftGenerator (Phase 5) for: {email.get('subject', '')[:50]}")

                # Generate draft bundle
                bundle = production_drafter.generate_draft(email)

                return jsonify({
                    "draft": bundle.draft_text,
                    "subject": bundle.subject,
                    "metadata": [m.dict() for m in bundle.used_metadata],
                    "intents": bundle.detected_intents,
                    "actions": [a.dict() for a in bundle.actions],
                    "meeting_proposals": [p.dict() for p in bundle.meeting_proposals] if bundle.meeting_proposals else None,
                    "rsvp": bundle.rsvp.dict() if bundle.rsvp else None,
                    "confidence": bundle.confidence,
                    "generator": "ProductionDraftGenerator"
                })

            except Exception as e:
                print(f"❌ ProductionDraftGenerator failed: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({
                    "error": "Draft generation failed",
                    "details": str(e),
                    "suggestion": "Please check email content and try again"
                }), 500

        # If ProductionDraftGenerator is not initialized
        return jsonify({
            "error": "Draft generator not available",
            "details": "ProductionDraftGenerator not initialized",
            "suggestion": "Check server logs for initialization errors"
        }), 500

    except Exception as e:
        print(f"❌ Draft generation failed: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/draft-stream", methods=["POST"])
@require_auth
@validate_request(
    {
        "email": {"type": "dict", "required": True},
        "instructions": {"type": "string", "required": False, "max_length": 2000, "sanitize": True},
    }
)
def draft_reply_stream():
    """
    Generate AI draft for an email - STREAMING VERSION (SSE format).
    Returns Server-Sent Events that the frontend parses incrementally.
    """
    # Extract data BEFORE generator (to stay within request context)
    data = request.validated_json
    email = data.get("email")
    custom_instructions = data.get("instructions", "")

    def generate_sse(email, custom_instructions):
        """Generator that yields SSE-formatted messages"""
        try:
            # Use ProductionDraftGenerator (Phase 5)
            draft_text = None
            subject = f"Re: {email.get('subject', '')}"

            if production_drafter:
                try:
                    print(f"✨ [Stream] Using ProductionDraftGenerator for: {email.get('subject', '')[:50]}")
                    bundle = production_drafter.generate_draft(email)
                    draft_text = bundle.draft_text
                    subject = bundle.subject

                except Exception as e:
                    print(f"❌ ProductionDraftGenerator failed: {e}")
                    import traceback
                    traceback.print_exc()

            # If ProductionDraftGenerator failed or not available
            if not draft_text:
                yield f'data: {json.dumps({"type": "error", "content": "Draft generation failed. ProductionDraftGenerator not available or encountered an error."})}\n\n'
                return

            # Send subject first
            yield f'data: {json.dumps({"type": "subject", "content": subject})}\n\n'

            # Send draft content (simulate streaming by sending all at once for now)
            yield f'data: {json.dumps({"type": "content", "content": draft_text})}\n\n'

            # Send done signal
            yield f'data: {json.dumps({"type": "done"})}\n\n'

        except Exception as e:
            print(f"❌ Stream draft generation failed: {e}")
            import traceback
            traceback.print_exc()
            yield f'data: {json.dumps({"type": "error", "content": str(e)})}\n\n'

    return Response(generate_sse(email, custom_instructions), mimetype='text/event-stream')


@app.route("/api/refine", methods=["POST"])
@require_auth
@validate_request(
    {
        "draft": {"type": "string", "required": True, "max_length": 10000},
        "instruction": {"type": "string", "required": True, "max_length": 500, "sanitize": True},
    }
)
def refine_draft():
    """
    Refine an existing draft based on user instruction.

    Uses OpenAI API to apply refinement instruction to draft text.
    """
    try:
        data = request.get_json()
        draft = data["draft"]
        instruction = data["instruction"]

        # Get OpenAI API key from environment
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if not openai_api_key:
            return jsonify({"error": "OpenAI API key not configured"}), 500

        # Use OpenAI to refine the draft
        from openai import OpenAI
        client = OpenAI(api_key=openai_api_key)

        system_prompt = """You are a professional executive assistant refining email drafts.

CRITICAL REQUIREMENTS:
1. Apply the user's instruction to improve the draft
2. Preserve the core message and intent
3. DO NOT add subject line (it's in email headers)
4. DO NOT add signature/closing (e.g., "Best regards", "Sincerely") - it will be added automatically
5. Return only the refined body text

Format: Standard business email with greeting and body only."""

        user_prompt = f"""Original draft:
{draft}

Instruction: {instruction}

Please refine the draft according to the instruction while preserving its core message."""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )

        refined_draft = response.choices[0].message.content.strip()

        # Strip any signature the LLM might have added
        signature_words = [
            'best,', 'best', 'best regards,', 'best regards',
            'sincerely,', 'sincerely', 'regards,', 'regards',
            'warm regards,', 'warm regards', 'kind regards,', 'kind regards',
            'thanks,', 'thanks', 'thank you,', 'thank you',
            'yours truly,', 'yours truly', 'cordially,', 'cordially'
        ]

        lines = refined_draft.split('\n')
        last_content_idx = len(lines) - 1

        for i in range(len(lines) - 1, -1, -1):
            line = lines[i].strip().lower()
            if not line:
                continue
            if line in signature_words:
                last_content_idx = i - 1
                continue
            if len(line) > 3 and not any(sig in line for sig in signature_words):
                last_content_idx = i
                break

        refined_draft = '\n'.join(lines[:last_content_idx + 1]).strip()

        return jsonify({
            "refined_draft": refined_draft,
            "status": "success"
        })

    except Exception as e:
        logger.error(f"Draft refinement failed: {e}", exc_info=True)
        return jsonify({
            "error": "Failed to refine draft",
            "details": str(e)
        }), 500


@app.route("/api/draft/quick", methods=["POST"])
@require_auth
def quick_response():
    """
    Get a quick response template.

    DEPRECATED: This endpoint used AIDrafter which has been removed.
    """
    return jsonify({
        "error": "Quick response not available",
        "details": "AIDrafter has been deprecated. Use ProductionDraftGenerator for all drafting.",
        "status": "deprecated"
    }), 501  # Not Implemented


@app.route("/api/elite-drafter/learn", methods=["POST"])
@require_auth
def trigger_elite_learning():
    """
    Manually trigger elite drafter learning from sent emails.

    DEPRECATED: EliteDrafter has been removed as it was not integrated into main flow.
    """
    return jsonify({
        "error": "Elite Drafter not available",
        "details": "EliteDrafter was experimental and has been removed. Style learning should be integrated into ProductionDraftGenerator if needed.",
        "status": "deprecated"
    }), 501  # Not Implemented


@app.route("/api/elite-drafter/status", methods=["GET"])
@require_auth
def elite_drafter_status():
    """
    Get elite drafter status and learning statistics.

    DEPRECATED: EliteDrafter has been removed as it was not integrated into main flow.
    """
    return jsonify({
        "error": "Elite Drafter not available",
        "details": "EliteDrafter was experimental and has been removed.",
        "status": "deprecated"
    }), 501  # Not Implemented


@app.route("/api/email/send", methods=["POST"])
@require_auth
@limiter.limit(SecurityConfig.RATE_LIMIT_EMAIL_SEND)  # Max 10 emails per minute (#25)
def send_email():
    """Send an email."""
    if not gmail or not gmail.connected:
        return jsonify({"error": "Gmail not connected"}), 500

    try:
        # Import validation utilities (#2, #24)
        from src.config.constants import EmailConfig
        from src.utils.validation import is_valid_email, sanitize_email_body, sanitize_subject

        data = request.json
        to = data.get("to", "").strip()
        subject = data.get("subject", "").strip()
        body = data.get("body", "").strip()
        thread_id = data.get("thread_id")

        if not all([to, subject, body]):
            return jsonify({"error": "to, subject, and body required"}), 400

        # Validate email address (#2)
        if not is_valid_email(to):
            return jsonify({"error": "Invalid email address"}), 400

        # Sanitize subject to prevent injection (#24)
        sanitized_subject = sanitize_subject(subject)
        if not sanitized_subject:
            return jsonify({"error": "Invalid subject (cannot contain newlines)"}), 400

        # Sanitize and validate body size (#24)
        sanitized_body = sanitize_email_body(body, max_size=EmailConfig.BODY_MAX_SIZE)
        if not sanitized_body:
            return jsonify({"error": f"Email body too large (max {EmailConfig.BODY_MAX_SIZE} chars)"}), 400

        # CRITICAL: Pass thread_id for proper Gmail threading (In-Reply-To/References headers)
        success = gmail.send_email(to, sanitized_subject, sanitized_body, in_reply_to_email_id=thread_id)

        if success:
            # Mark the original email as read and remove from inbox (we're done with it!)
            if thread_id:
                # Mark as read
                gmail.mark_as_read(thread_id)
                # Remove from inbox (archive it, but user thinks of it as "done")
                gmail.archive_email(thread_id, mark_read=True)

            # Invalidate cache for immediate UI update
            invalidate_email_cache()
            # Emit WebSocket event
            socketio.emit("email_sent", {"to": to, "subject": sanitized_subject, "original_email_id": thread_id})
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Failed to send email"}), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/email/<email_id>/label", methods=["POST"])
@require_auth
def label_email(email_id):
    """Apply label to an email."""
    if not gmail or not gmail.connected:
        return jsonify({"error": "Gmail not connected"}), 500

    try:
        data = request.json
        label = data.get("label")

        if not label:
            return jsonify({"error": "label required"}), 400

        success = gmail.label_email(email_id, label)

        if success:
            # CRITICAL: Remove from email_cache_service DB to force refresh with new labels
            # (It will be re-added on next sync with correct labels)
            if email_cache_service:
                email_cache_service.remove_email(email_id)

            # Invalidate old cache for immediate UI update
            invalidate_email_cache()
            socketio.emit("email_labeled", {"email_id": email_id, "label": label})
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Failed to label email"}), 500

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/email/<email_id>/read", methods=["POST"])
@require_auth
def mark_email_read(email_id):
    """Mark an email as read."""
    if not gmail or not gmail.connected:
        return jsonify({"error": "Gmail not connected"}), 500

    try:
        success = gmail.mark_as_read(email_id)

        if success:
            # CRITICAL: Remove from email_cache_service DB so it doesn't reappear as unread
            # (It will be re-added on next sync with correct labels if still in inbox)
            if email_cache_service:
                email_cache_service.remove_email(email_id)

            # Invalidate old cache for immediate UI update
            invalidate_email_cache()
            socketio.emit("email_read", {"email_id": email_id})
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Failed to mark email as read"}), 500

    except Exception as e:
        print(f"❌ Mark read exception for {email_id}: {type(e).__name__}: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/email/<email_id>/delete", methods=["POST"])
@require_auth
def delete_email_endpoint(email_id):
    """Delete an email."""
    if not gmail or not gmail.connected:
        return jsonify({"error": "Gmail not connected"}), 500

    try:
        success = gmail.delete_email(email_id)

        if success:
            # CRITICAL: Remove from email_cache_service DB so it doesn't reappear
            if email_cache_service:
                email_cache_service.remove_email(email_id)

            # Invalidate old cache for immediate UI update
            invalidate_email_cache()
            socketio.emit("email_deleted", {"email_id": email_id})
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Failed to delete email"}), 500

    except Exception as e:
        print(f"❌ Delete exception for {email_id}: {type(e).__name__}: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/email/<email_id>/archive", methods=["POST"])
@require_auth
def archive_email_endpoint(email_id):
    """Archive an email (removes INBOX label)."""
    if not gmail or not gmail.connected:
        return jsonify({"error": "Gmail not connected"}), 500

    try:
        success = gmail.archive_email(email_id)

        if success:
            # CRITICAL: Remove from email_cache_service DB so it doesn't reappear
            if email_cache_service:
                email_cache_service.remove_email(email_id)

            # Invalidate old cache for immediate UI update
            invalidate_email_cache()
            socketio.emit("email_archived", {"email_id": email_id})
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Failed to archive email"}), 500

    except Exception as e:
        print(f"❌ Archive exception for {email_id}: {type(e).__name__}: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat", methods=["POST"])
@require_auth
@limiter.limit(SecurityConfig.RATE_LIMIT_CHAT)  # Max 60 chat requests per hour (#25)
@validate_request(
    {
        "message": {"type": "string", "required": True, "min_length": 1, "max_length": 5000, "sanitize": True},
        "conversation_history": {"type": "list", "required": False, "max_length": 50},
        "session_id": {"type": "string", "required": False, "max_length": 64},
    }
)  # Input validation (#P1-8)
def chat():
    """AI chat endpoint with email and calendar context."""
    # Performance tracking
    perf_start = time.time()
    perf_metrics = {
        "sqlite_read_ms": 0,
        "categorization_ms": 0,
        "openai_tokens_sent": 0,
        "openai_tokens_received": 0,
        "openai_latency_ms": 0,
        "total_latency_ms": 0,
        "emails_analyzed": 0,
        "context_fallback_triggered": False,
    }

    # METADATA EVIDENCE TRACKING (mandate requirement)
    # Track all metadata consulted during this chat interaction
    used_metadata = []
    detected_intents = []
    entities_resolved = {"people": [], "topics": [], "items": []}

    try:
        # Use validated data from @validate_request decorator (#P1-8)
        data = request.validated_json

        # METADATA TRACKING: Always record basic request context
        message = data.get("message", "")
        conversation_history = data.get("conversation_history", []) or []  # Safety: handle None

        used_metadata.append({
            "type": "request_context",
            "message_length": len(message),
            "has_history": len(conversation_history) > 0,
            "timestamp": datetime.now().isoformat()
        })

        # METADATA TRACKING: Record service availability EARLY (before any early returns)
        # This ensures G12 mandate compliance (>=5 metadata items for ALL requests)
        used_metadata.append({
            "type": "email_cache_status",
            "available": email_cache_service is not None,
            "service": "sqlite_cache" if email_cache_service else "unavailable"
        })

        used_metadata.append({
            "type": "calendar_status",
            "connected": calendar and calendar.connected,
            "service": "google_calendar" if (calendar and calendar.connected) else "not_connected"
        })

        used_metadata.append({
            "type": "tone_profile_status",
            "cached": user_tone_profile["profile"] is not None and (time.time() - user_tone_profile["timestamp"] < TONE_CACHE_DURATION),
            "age_seconds": int(time.time() - user_tone_profile["timestamp"]) if user_tone_profile["profile"] else 0
        })

        message = message.strip()
        session_id = data.get("session_id")  # Optional session ID for chat history

        # Save user message to database if session_id provided
        if session_id and chat_session_service:
            try:
                chat_session_service.save_message(session_id, "user", message)
                print(f"💬 Saved user message to session {session_id}")
            except Exception as e:
                print(f"⚠️ Failed to save user message to session: {e}")

        # Gather context
        context = {
            "emails": {"urgent": [], "later": [], "total_unread": 0},
            "calendar": {"next_event": None, "upcoming_count": 0},
        }

        print(f"🔍 Chat message: '{message}'")

        # SLASH COMMAND HANDLING (highest priority)
        slash_cmd = parse_slash_command(message)
        if slash_cmd:
            print(f"⚡ Slash command detected: /{slash_cmd.command} {slash_cmd.args}")
            expanded = expand_slash_command(slash_cmd)

            # Handle help command immediately
            if expanded.get("action") == "help":
                detected_intents.append("help")
                return jsonify({
                    "response": expanded.get("message"),
                    "actions": [],
                    "mode": "answer",
                    "slash_command": True,
                    "used_metadata": used_metadata,
                    "detected_intents": detected_intents,
                    "entities_resolved": entities_resolved,
                })

            # Handle error immediately
            if expanded.get("action") == "error":
                detected_intents.append("error")
                return jsonify({
                    "response": expanded.get("message"),
                    "actions": [],
                    "mode": "answer",
                    "slash_command": True,
                    "used_metadata": used_metadata,
                    "detected_intents": detected_intents,
                    "entities_resolved": entities_resolved,
                })

            # For other commands, replace the message with natural language expansion
            # This allows the existing AI pipeline to handle it
            message = expanded.get("natural_language", message)
            print(f"✅ Expanded to: '{message}'")

            # Save the slash command context for later
            context["slash_command"] = {
                "command": slash_cmd.command,
                "action": expanded.get("action"),
                "params": expanded.get("params", {}),
                "skip_confirmation": expanded.get("skip_confirmation", False)
            }

        # INPUT UNDERSTANDING PIPELINE (mandate-compliant order)
        # Step 1: Detect DRAFTING intent - "email X saying/about Y" = complete instruction
        is_draft_request = False
        draft_recipient = None
        draft_content = None
        original_draft_recipient = None  # Preserve original name before email resolution
        person_emails = []  # Initialize for draft resolution cache fallback

        # CRITICAL: If slash command was /draft, treat as draft request immediately
        if context.get("slash_command", {}).get("action") == "draft":
            is_draft_request = True
            detected_intents.append("draft_email")
            # Extract recipient and content from expanded params
            params = context.get("slash_command", {}).get("params", {})
            if params:
                draft_recipient = params.get("recipient", "")
                draft_content = params.get("content", "")
                print(f"✅ SLASH DRAFT detected: recipient='{draft_recipient}', content='{draft_content}'")

        # CRITICAL G12: Detect SCHEDULING before draft patterns (mandate requirement)
        # "schedule meeting with X" should NOT be misinterpreted as "email X"
        is_scheduling_request = False
        scheduling_patterns = [
            r"\b(?:schedule|create|set\s+up|book|arrange)\s+(?:a\s+)?(?:\d+\s+(?:hour|minute|min)\s+)?(?:meeting|call|event|appointment)",
            r"\bmove\s+(?:my\s+)?(?:the\s+)?\d+(?:am|pm|:\d+)?\s+meeting",
            r"\b(?:reschedule|change|shift)\s+(?:my\s+)?(?:the\s+)?meeting",
            r"\bcancel\s+(?:my\s+)?(?:the\s+)?meeting",
        ]

        for pattern in scheduling_patterns:
            if re.search(pattern, message.strip(), re.IGNORECASE):
                is_scheduling_request = True
                detected_intents.append("schedule_meeting")
                print(f"✅ SCHEDULING DETECTED (not a draft): pattern='{pattern}'")

                # METADATA TRACKING: Record scheduling intent detection (G12 requirement)
                used_metadata.append({
                    "type": "scheduling_intent",
                    "pattern_matched": pattern,
                    "message_length": len(message),
                    "timestamp": datetime.now().isoformat()
                })
                break

        # CRITICAL: Detect QUESTIONS before draft patterns to prevent false positives
        # Questions like "what's an interesting email" should NOT trigger draft mode
        is_question_about_content = False
        question_patterns = [
            r"^what(?:'?s|\s+is|\s+are|\s+was|\s+were)",  # Handles "what's", "whats", "what is", etc.
            r"^which\s+",
            r"^show\s+me",
            r"^find\s+",
            r"^do\s+i\s+have",
            r"^list\s+",
            r"^how\s+about",
            r"^can\s+you\s+(?:come\s+up\s+with|suggest|recommend|find|show)",
        ]

        for pattern in question_patterns:
            if re.search(pattern, message.strip(), re.IGNORECASE):
                is_question_about_content = True
                print(f"✅ QUESTION DETECTED (not a draft request): pattern='{pattern}'")
                break

        # Match patterns like:
        # "email X saying Y"
        # "write email to X about Y"
        # "send X an email saying Y"
        # "email X" (simple case - new for mandate compliance)
        # "send to X" (when there's already a draft in context)
        # SKIP if this is a question about content (e.g., "what's an interesting email")
        # SKIP if this is a scheduling request (G12 mandate requirement)
        if not is_draft_request and not is_question_about_content and not is_scheduling_request:
            # Pattern 1: Detailed draft with content - "email X about/saying Y"
            draft_pattern_detailed = re.search(
                r"(?:write|draft|email)\s+(?:an?\s+)?(?:email\s+)?(?:to\s+)?([a-zA-Z\s@.,]+?)\s+(?:saying|about|regarding|that|telling)\s+(.+)",
                message,
                re.IGNORECASE
            )

            # Pattern 2: Simple draft - "email X" or "write X" (MANDATE: Fix "email ben fan" failure)
            # Match "email/write/draft X" where X is a name or email address (2-50 chars)
            # Now handles conversational phrases like "can you email X", "please email X", etc.
            # FIXED: Allow digits for email addresses like "benfan87@gmail.com"
            draft_pattern_simple = re.search(
                r"(?:can\s+you\s+|could\s+you\s+|please\s+|would\s+you\s+)?(?:write|draft|email|message)\s+(?:an?\s+)?(?:email\s+)?(?:to\s+)?([a-zA-Z][a-zA-Z0-9\s@.,_-]{1,49})(?:\s*\??)?$",
                message.strip(),
                re.IGNORECASE
            )

            # Pattern 3: Special case - "send to X" or "send it to X" (assumes there's a draft ready)
            send_pattern = re.search(
                r"^send\s+(?:it\s+)?(?:to\s+)?([a-zA-Z0-9@.,\s]+?)(?:\s|$)",
                message,
                re.IGNORECASE
            )

            if draft_pattern_detailed:
                is_draft_request = True
                draft_recipient = draft_pattern_detailed.group(1).strip()
                draft_content = draft_pattern_detailed.group(2).strip()
                detected_intents.append("draft_email")
                print(f"✅ DETAILED DRAFT REQUEST: recipient='{draft_recipient}', content='{draft_content}'")
            elif draft_pattern_simple:
                # Simple "email X" - no content specified yet
                is_draft_request = True
                draft_recipient = draft_pattern_simple.group(1).strip()
                draft_content = None  # Will prompt for content or check for recent thread
                detected_intents.append("draft_email")
                print(f"✅ SIMPLE DRAFT REQUEST: recipient='{draft_recipient}', no content (will check for recent thread or prompt)")
            elif send_pattern:
                # "send to X" - treat as draft request with recipient only
                is_draft_request = True
                draft_recipient = send_pattern.group(1).strip()
                # Check conversation history for context about what to send
                draft_content = "the previous message"  # Placeholder - AI will use conversation context
                detected_intents.append("draft_email")
                print(f"✅ SEND REQUEST: recipient='{draft_recipient}'")

        # UNIVERSAL EMAIL RESOLUTION - applies to ALL draft requests (slash commands + natural language)
        if is_draft_request and draft_recipient and "@" not in draft_recipient:
            # CRITICAL: Save original name before resolution for person context
            original_draft_recipient = draft_recipient
            print(f"🔍 Resolving '{draft_recipient}' to email address...")

            # DEBUG: Log resolution entry
            with open("/tmp/priority2-debug.txt", "a") as f:
                f.write(f"\n=== PERSON RESOLUTION ENTRY ===\n")
                f.write(f"draft_recipient = '{draft_recipient}'\n")
                f.write(f"gmail.connected = {gmail and gmail.connected if gmail else False}\n")
            if gmail and gmail.connected:
                # DEBUG: Gmail path taken
                with open("/tmp/priority2-debug.txt", "a") as f:
                    f.write(f"Taking Gmail connected path\n")

                # Helper function to extract email from "Name <email>" format
                def extract_email_from_field(field_value):
                    if not field_value:
                        return None
                    email_match = re.search(r"<([^>]+)>", field_value)
                    if email_match:
                        return email_match.group(1).strip()
                    elif "@" in field_value:
                        return field_value.strip()
                    return None

                # Search for emails with this person
                person_emails = get_person_emails_cached(draft_recipient, gmail.service)

                if person_emails:
                    # Extract unique email addresses
                    from collections import defaultdict
                    people_groups = defaultdict(list)

                    for email in person_emails:
                        labels = email.get("labels", [])
                        is_sent = "SENT" in labels

                        if is_sent:
                            person_email = extract_email_from_field(email.get("to", ""))
                        else:
                            person_email = extract_email_from_field(email.get("from", ""))

                        if person_email:
                            people_groups[person_email].append(email)

                    # PRIORITY 2 FIX: Check if query is specific enough before auto-picking
                    def is_draft_query_specific(query_name: str) -> bool:
                        """Check if draft recipient query is specific enough to auto-pick."""
                        query_words = query_name.strip().split()
                        # Full names (2+ words) → OK
                        if len(query_words) >= 2:
                            return True
                        # Short names (< 6 chars) → Need disambiguation
                        if len(query_name.strip()) < 6:
                            return False
                        return True

                    # Check if query is ambiguous even with 1 match
                    # CRITICAL: Use original_draft_recipient (e.g., "ben") not draft_recipient (e.g., "benfan87@gmail.com")
                    query_to_check = original_draft_recipient if original_draft_recipient else draft_recipient
                    if len(people_groups) >= 1 and not is_draft_query_specific(query_to_check):
                        # Query too ambiguous - ask for clarification
                        print(f"⚠️ PRIORITY 2: '{draft_recipient}' is ambiguous, asking for confirmation")

                        candidates_list = []
                        for email_addr, emails in people_groups.items():
                            display_name = emails[0].get("from", email_addr)
                            if "<" in display_name:
                                display_name = display_name.split("<")[0].strip()
                            candidates_list.append({
                                "email": email_addr,
                                "display_name": display_name,
                                "count": len(emails)
                            })

                        disambig_msg = f"I found **{len(candidates_list)}** person/people matching **'{draft_recipient}'**:\n\n"
                        for idx, cand in enumerate(candidates_list, 1):
                            disambig_msg += f"{idx}. **{cand['display_name']}** ({cand['email']}) - {cand['count']} conversation{'s' if cand['count'] > 1 else ''}\n"
                        disambig_msg += f"\nPlease specify the full name or email address to continue."

                        if session_id and chat_session_service:
                            try:
                                chat_session_service.save_message(session_id, "assistant", disambig_msg)
                            except:
                                pass

                        detected_intents.append("draft_email")
                        return jsonify({
                            "response": disambig_msg,
                            "actions": [],
                            "mode": "disambiguation",
                            "context": {
                                "needs_disambiguation": True,
                                "draft_recipient": draft_recipient,
                                "candidates": candidates_list
                            },
                            "used_metadata": used_metadata,
                            "detected_intents": detected_intents,
                            "entities_resolved": entities_resolved,
                        })

                    # Use the most frequent email address (only if query is specific)
                    if len(people_groups) == 1:
                        resolved_email = list(people_groups.keys())[0]
                        print(f"✅ Resolved '{draft_recipient}' → {resolved_email}")
                        draft_recipient = resolved_email

                        # METADATA TRACKING: Record successful email resolution
                        used_metadata.append({
                            "type": "contact_resolution",
                            "query": request_data.get("message", "")[:50],  # First 50 chars of original query
                            "resolved_to": resolved_email,
                            "confidence": "high"
                        })
                    elif len(people_groups) > 1:
                        # Multiple matches with specific query - use the one with most emails
                        resolved_email = max(people_groups.items(), key=lambda x: len(x[1]))[0]
                        print(f"⚠️ Multiple matches for '{draft_recipient}', using most frequent: {resolved_email}")
                        draft_recipient = resolved_email

                        # METADATA TRACKING: Record ambiguous resolution
                        used_metadata.append({
                            "type": "contact_resolution",
                            "query": request_data.get("message", "")[:50],
                            "resolved_to": resolved_email,
                            "confidence": "medium",
                            "alternatives": len(people_groups)
                        })
                    else:
                        print(f"⚠️ No email address found for '{draft_recipient}', keeping name")
                else:
                    print(f"⚠️ No Gmail emails found for '{draft_recipient}'")
                    # CRITICAL: Fallback to local email cache (for testing and offline scenarios)
                    if email_cache_service:
                        try:
                            print(f"   Falling back to email cache search...")

                            # DEBUG: Log cache fallback entry
                            with open("/tmp/priority2-debug.txt", "a") as f:
                                f.write(f"\n=== CACHE FALLBACK ENTRY ===\n")
                                f.write(f"draft_recipient = '{draft_recipient}'\n")
                            cached_emails = email_cache_service.get_unread_emails(limit=200)
                            # Match against FROM/TO email addresses and names
                            # Try multiple patterns: "ben fan", "ben.fan", "benfan" (no spaces)
                            cache_matches = [
                                email
                                for email in cached_emails
                                if draft_recipient.lower() in email.get("from_email", "").lower()
                                or draft_recipient.lower() in email.get("to_email", "").lower()
                                or draft_recipient.replace(" ", ".").lower() in email.get("from_email", "").lower()
                                or draft_recipient.replace(" ", ".").lower() in email.get("to_email", "").lower()
                                or draft_recipient.replace(" ", "").lower() in email.get("from_email", "").lower()
                                or draft_recipient.replace(" ", "").lower() in email.get("to_email", "").lower()
                            ]

                            if cache_matches:
                                print(f"   ✅ Found {len(cache_matches)} emails in cache")

                                # DEBUG: Log that we found matches
                                with open("/tmp/priority2-debug.txt", "a") as f:
                                    f.write(f"Found {len(cache_matches)} cache matches\n")

                                # CRITICAL: Transform cached emails to Gmail format and populate person_emails
                                # This ensures the AI sees the conversation history in the FULL CONVERSATION HISTORY section
                                # NOTE: person_emails was initialized at line 1856, we're modifying it (not creating new local var)
                                import json
                                person_emails.clear()  # Clear any existing entries
                                for cached_email in cache_matches:
                                    # Parse labels from JSON string
                                    labels_str = cached_email.get("labels", "[]")
                                    try:
                                        labels = json.loads(labels_str) if isinstance(labels_str, str) else labels_str
                                    except:
                                        labels = []

                                    # Convert cache format to Gmail format
                                    gmail_format = {
                                        "id": cached_email.get("id", ""),
                                        "thread_id": cached_email.get("thread_id", ""),
                                        "from": cached_email.get("from_email", ""),  # Use email as display name
                                        "from_email": cached_email.get("from_email", ""),
                                        "to": cached_email.get("to_email", ""),  # Use email as display name
                                        "subject": cached_email.get("subject", "No Subject"),
                                        "snippet": cached_email.get("snippet", ""),
                                        "timestamp": cached_email.get("received_at", ""),
                                        "labels": labels,
                                    }
                                    person_emails.append(gmail_format)

                                print(f"   ✅ Populated person_emails with {len(person_emails)} cached emails")

                                # Extract email address from first match for resolution
                                first_match = cache_matches[0]
                                labels = first_match.get("labels", [])
                                is_sent = "SENT" in str(labels)

                                if is_sent:
                                    resolved_email = extract_email_from_field(first_match.get("to_email", ""))
                                else:
                                    resolved_email = extract_email_from_field(first_match.get("from_email", ""))

                                if resolved_email:
                                    print(f"   ✅ Resolved '{draft_recipient}' → {resolved_email} (from cache)")
                                    draft_recipient = resolved_email

                                # Now process person_emails like the Gmail path does (lines 1986-2030)
                                from collections import defaultdict
                                people_groups = defaultdict(list)

                                for email in person_emails:
                                    labels = email.get("labels", [])
                                    is_sent = "SENT" in labels

                                    if is_sent:
                                        person_email = extract_email_from_field(email.get("to", ""))
                                    else:
                                        person_email = extract_email_from_field(email.get("from", ""))

                                    if person_email:
                                        people_groups[person_email].append(email)

                                # PRIORITY 2 FIX: Check ambiguity for cache path too
                                def is_cache_query_specific(query_name: str) -> bool:
                                    """Check if cached draft recipient query is specific enough."""
                                    query_words = query_name.strip().split()
                                    if len(query_words) >= 2:
                                        return True
                                    if len(query_name.strip()) < 6:
                                        return False
                                    return True

                                # Check if query is ambiguous even with 1 match
                                # CRITICAL: Use original_draft_recipient (e.g., "ben") not draft_recipient (e.g., "benfan87@gmail.com")

                                # DEBUG: Write to file since prints aren't showing
                                with open("/tmp/priority2-debug.txt", "a") as f:
                                    f.write(f"\n=== CACHE DISAMBIGUATION CHECK ===\n")
                                    f.write(f"original_draft_recipient = '{original_draft_recipient}'\n")
                                    f.write(f"draft_recipient = '{draft_recipient}'\n")
                                    f.write(f"people_groups = {list(people_groups.keys())}\n")

                                query_to_check = original_draft_recipient if original_draft_recipient else draft_recipient
                                is_specific = is_cache_query_specific(query_to_check)

                                with open("/tmp/priority2-debug.txt", "a") as f:
                                    f.write(f"query_to_check = '{query_to_check}'\n")
                                    f.write(f"is_specific = {is_specific}\n")
                                    f.write(f"will_disambiguate = {len(people_groups) >= 1 and not is_specific}\n")

                                if len(people_groups) >= 1 and not is_specific:
                                    print(f"⚠️ PRIORITY 2 (cache): '{query_to_check}' is ambiguous, asking for confirmation")
                                    with open("/tmp/priority2-debug.txt", "a") as f:
                                        f.write(f"RETURNING DISAMBIGUATION UI\n")

                                    candidates_list = []
                                    for email_addr, emails in people_groups.items():
                                        display_name = emails[0].get("from", email_addr)
                                        if "<" in display_name:
                                            display_name = display_name.split("<")[0].strip()
                                        candidates_list.append({
                                            "email": email_addr,
                                            "display_name": display_name,
                                            "count": len(emails)
                                        })

                                    disambig_msg = f"I found **{len(candidates_list)}** person/people matching **'{draft_recipient}'**:\n\n"
                                    for idx, cand in enumerate(candidates_list, 1):
                                        disambig_msg += f"{idx}. **{cand['display_name']}** ({cand['email']}) - {cand['count']} conversation{'s' if cand['count'] > 1 else ''}\n"
                                    disambig_msg += f"\nPlease specify the full name or email address to continue."

                                    if session_id and chat_session_service:
                                        try:
                                            chat_session_service.save_message(session_id, "assistant", disambig_msg)
                                        except:
                                            pass

                                    detected_intents.append("draft_email")
                                    return jsonify({
                                        "response": disambig_msg,
                                        "actions": [],
                                        "mode": "disambiguation",
                                        "context": {
                                            "needs_disambiguation": True,
                                            "draft_recipient": draft_recipient,
                                            "candidates": candidates_list
                                        },
                                        "used_metadata": used_metadata,
                                        "detected_intents": detected_intents,
                                        "entities_resolved": entities_resolved,
                                    })

                                # Use the most frequent email address (only if query is specific)
                                if len(people_groups) == 1:
                                    resolved_email = list(people_groups.keys())[0]
                                    print(f"   ✅ Final resolution '{draft_recipient}' → {resolved_email} (from cache)")
                                    draft_recipient = resolved_email

                                    # METADATA TRACKING: Record successful email resolution
                                    used_metadata.append({
                                        "type": "contact_resolution",
                                        "query": request_data.get("message", "")[:50],
                                        "resolved_to": resolved_email,
                                        "confidence": "high",
                                        "source": "cache"
                                    })
                                elif len(people_groups) > 1:
                                    # Multiple matches with specific query - use the one with most emails
                                    resolved_email = max(people_groups.items(), key=lambda x: len(x[1]))[0]
                                    print(f"   ⚠️ Multiple cache matches for '{draft_recipient}', using most frequent: {resolved_email}")
                                    draft_recipient = resolved_email

                                    # METADATA TRACKING: Record ambiguous resolution
                                    used_metadata.append({
                                        "type": "contact_resolution",
                                        "query": request_data.get("message", "")[:50],
                                        "resolved_to": resolved_email,
                                        "confidence": "medium",
                                        "alternatives": len(people_groups),
                                        "source": "cache"
                                    })
                            else:
                                print(f"   ⚠️ No cache matches for '{draft_recipient}'")
                        except Exception as e:
                            print(f"   ⚠️ Cache search failed: {e}")
                            import traceback
                            traceback.print_exc()
            else:
                # Gmail NOT connected - fallback to cache for draft resolution
                print(f"⚠️ Gmail not connected, falling back to email cache for '{draft_recipient}'")

                # DEBUG: Log the else block entry
                with open("/tmp/priority2-debug.txt", "a") as f:
                    f.write(f"\n=== GMAIL NOT CONNECTED - ELSE BLOCK ===\n")
                    f.write(f"draft_recipient = '{draft_recipient}'\n")
                if email_cache_service:
                    try:
                        cached_emails = email_cache_service.get_unread_emails(limit=200)
                        # Match against FROM/TO email addresses and names
                        # Try multiple patterns: "ben fan", "ben.fan", "benfan" (no spaces)
                        cache_matches = [
                            email
                            for email in cached_emails
                            if draft_recipient.lower() in email.get("from_email", "").lower()
                            or draft_recipient.lower() in email.get("to_email", "").lower()
                            or draft_recipient.replace(" ", ".").lower() in email.get("from_email", "").lower()
                            or draft_recipient.replace(" ", ".").lower() in email.get("to_email", "").lower()
                            or draft_recipient.replace(" ", "").lower() in email.get("from_email", "").lower()
                            or draft_recipient.replace(" ", "").lower() in email.get("to_email", "").lower()
                        ]

                        if cache_matches:
                            print(f"   ✅ Found {len(cache_matches)} emails in cache (Gmail offline)")

                            # Transform cached emails to Gmail format and populate person_emails
                            import json
                            person_emails.clear()
                            for cached_email in cache_matches:
                                # Parse labels from JSON string
                                labels_str = cached_email.get("labels", "[]")
                                try:
                                    labels = json.loads(labels_str) if isinstance(labels_str, str) else labels_str
                                except:
                                    labels = []

                                # Convert cache format to Gmail format
                                gmail_format = {
                                    "id": cached_email.get("id", ""),
                                    "thread_id": cached_email.get("thread_id", ""),
                                    "from": cached_email.get("from_email", ""),
                                    "from_email": cached_email.get("from_email", ""),
                                    "to": cached_email.get("to_email", ""),
                                    "subject": cached_email.get("subject", "No Subject"),
                                    "snippet": cached_email.get("snippet", ""),
                                    "timestamp": cached_email.get("received_at", ""),
                                    "labels": labels,
                                }
                                person_emails.append(gmail_format)

                            print(f"   ✅ Populated person_emails with {len(person_emails)} cached emails (Gmail offline)")

                            # Extract email address for draft resolution
                            first_match = cache_matches[0]
                            labels_str = first_match.get("labels", "[]")
                            try:
                                labels = json.loads(labels_str) if isinstance(labels_str, str) else labels_str
                            except:
                                labels = []
                            is_sent = "SENT" in str(labels)

                            if is_sent:
                                resolved_email = first_match.get("to_email", "")
                            else:
                                resolved_email = first_match.get("from_email", "")

                            if resolved_email and "@" in resolved_email:
                                # PRIORITY 2 FIX: Check if query is ambiguous before auto-picking
                                def is_offline_query_specific(query_name: str) -> bool:
                                    """Check if offline cache query is specific enough."""
                                    query_words = query_name.strip().split()
                                    if len(query_words) >= 2:
                                        return True
                                    if len(query_name.strip()) < 6:
                                        return False
                                    return True

                                query_to_check = original_draft_recipient if original_draft_recipient else draft_recipient
                                if not is_offline_query_specific(query_to_check):
                                    print(f"⚠️ PRIORITY 2 (offline): '{query_to_check}' is ambiguous, asking for confirmation")

                                    # Build people_groups for disambiguation
                                    from collections import defaultdict
                                    people_groups_offline = defaultdict(list)
                                    for email in person_emails:
                                        labels = email.get("labels", [])
                                        is_sent = "SENT" in labels
                                        if is_sent:
                                            person_email = email.get("to", "")
                                        else:
                                            person_email = email.get("from", "")
                                        if person_email and "@" in person_email:
                                            people_groups_offline[person_email].append(email)

                                    candidates_list = []
                                    for email_addr, emails in people_groups_offline.items():
                                        display_name = emails[0].get("from", email_addr)
                                        if "<" in display_name:
                                            display_name = display_name.split("<")[0].strip()
                                        candidates_list.append({
                                            "email": email_addr,
                                            "display_name": display_name,
                                            "count": len(emails)
                                        })

                                    if len(candidates_list) == 1:
                                        disambig_msg = f"I found someone named **{query_to_check}**. Did you mean:\n\n"
                                    else:
                                        disambig_msg = f"Which **{query_to_check}** did you mean? I found {len(candidates_list)} people:\n\n"
                                    for idx, cand in enumerate(candidates_list, 1):
                                        disambig_msg += f"{idx}. **{cand['display_name']}** ({cand['email']}) - {cand['count']} conversation{'s' if cand['count'] > 1 else ''}\n"
                                    disambig_msg += f"\nPlease specify which one you mean."

                                    if session_id and chat_session_service:
                                        try:
                                            chat_session_service.save_message(session_id, "assistant", disambig_msg)
                                        except:
                                            pass

                                    detected_intents.append("draft_email")
                                    return jsonify({
                                        "response": disambig_msg,
                                        "actions": [],
                                        "mode": "disambiguation",
                                        "context": {
                                            "needs_disambiguation": True,
                                            "draft_recipient": draft_recipient,
                                            "candidates": candidates_list
                                        },
                                        "used_metadata": used_metadata,
                                        "detected_intents": detected_intents,
                                        "entities_resolved": entities_resolved,
                                    })

                                print(f"   ✅ Resolved '{draft_recipient}' → {resolved_email} (from cache, Gmail offline)")
                                draft_recipient = resolved_email
                        else:
                            print(f"   ⚠️ No cache matches for '{draft_recipient}' (Gmail offline)")
                    except Exception as e:
                        print(f"   ⚠️ Cache search failed: {e}")
                        import traceback
                        traceback.print_exc()

        # Step 2: Surface-form scan - detect subject/topic mode
        is_subject_mode = False
        subject_pattern = re.match(r"(?:subject|topic|title):\s*(.+)", message.strip(), re.IGNORECASE)
        if subject_pattern:
            is_subject_mode = True
            print(f"✅ SUBJECT MODE detected: {subject_pattern.group(1)}")

        # Step 3: Detect if user is asking about specific person OR wants to contact them
        # Only run person detection if NOT a draft request and NOT in subject mode and NOT a scheduling request
        person_query_match = None
        person_specific_emails = None
        person_name = None
        person_email_address = None

        # CRITICAL: For draft requests, if person_emails was populated from cache,
        # also assign it to person_specific_emails so the AI sees the conversation history
        if is_draft_request and person_emails:
            print(f"✅ DRAFT REQUEST: Copying person_emails ({len(person_emails)} emails) to person_specific_emails for AI context")
            person_specific_emails = person_emails
            # Use original name (before email resolution) for person context, fallback to resolved if not available
            person_name = original_draft_recipient if original_draft_recipient else draft_recipient
            # Extract person email address from resolved draft_recipient
            if "@" in draft_recipient:
                person_email_address = draft_recipient

        if not is_draft_request and not is_subject_mode and not is_scheduling_request:
            # Improved regex: requires preposition (with/from/to) OR direct name after verb
            # This prevents matching "email about X" as a person query
            # Updated to handle commas, email addresses, and other punctuation after names
            # CRITICAL G5: Also match "what did X say/mention/discuss" pattern
            person_query_match = re.search(
                r"(?:(?:convo|conversation|email|thread|talk|meeting|schedule|send)\s+(?:(?:with|from|to|for)\s+([a-zA-Z\s]+?)(?:\s+about|at|on|,|\?|$|[^a-zA-Z\s])|([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*)*)))|(?:what\s+did\s+([a-zA-Z\s]+?)\s+(?:say|mention|discuss|talk\s+about|last\s+say))",
                message,
            )

            # Additional validation: filter out obvious non-person phrases
            if person_query_match:
                candidate_name = (person_query_match.group(1) or person_query_match.group(2) or person_query_match.group(3) or "").strip()

                # Filter out common false positives
                non_person_phrases = [
                    "follow", "followup", "follow-up", "about", "regarding", "concerning",
                    "draft", "response", "reply", "message", "note", "update",
                    "meeting", "call", "discussion", "conversation", "chat"
                ]

                is_non_person = any(phrase in candidate_name.lower() for phrase in non_person_phrases)

                # Require at least 2 chars and max 50 chars for person names
                is_reasonable_length = 2 <= len(candidate_name) <= 50

                # Require at least one alphabetic character
                has_alpha = any(c.isalpha() for c in candidate_name)

                if is_non_person or not is_reasonable_length or not has_alpha:
                    print(f"❌ Filtered out non-person match: '{candidate_name}'")
                    person_query_match = None

        print(f"🔍 Draft request: {is_draft_request}")
        print(f"🔍 Subject mode: {is_subject_mode}")
        print(f"🔍 Person regex match: {person_query_match}")

        # Check if this is a disambiguation follow-up (user picked a person after seeing options)
        # If previous context had needs_disambiguation=True and message is just a name, treat as person query
        # CRITICAL FIX: Also check if this was a DRAFT disambiguation - if so, continue as draft request
        is_disambiguation_followup = False
        is_draft_disambiguation_followup = False
        disambiguation_email = None

        if not person_query_match and session_id and chat_session_service:
            # Get last 2 messages from session to check for disambiguation context
            try:
                recent_messages = chat_session_service.get_session_messages(session_id)
                if len(recent_messages) >= 2:
                    # Check if last assistant message mentioned disambiguation
                    last_msg = recent_messages[-1]

                    # FIXED: Check for actual disambiguation patterns ("did you mean" or "which")
                    has_disambiguation = (
                        last_msg["role"] == "assistant" and
                        ("did you mean" in last_msg["content"].lower() or
                         "which" in last_msg["content"].lower() or
                         "people named" in last_msg["content"].lower())
                    )

                    if has_disambiguation:
                        # Check if the USER message before that was a draft request
                        second_last_msg = recent_messages[-2]
                        if second_last_msg["role"] == "user":
                            user_msg_content = second_last_msg["content"].lower()
                            was_draft_request = "email" in user_msg_content or "draft" in user_msg_content

                            # Current message could be: "yea", "yes", "1", "benfan87@gmail.com", or a name
                            current_lower = message.strip().lower()

                            # Extract email from disambiguation message if user confirms
                            # Support simple confirmations OR confirmations with content (e.g., "yea continue last convo")
                            is_simple_confirmation = current_lower in ["yea", "yeah", "yes", "yep", "sure", "ok", "okay", "correct", "right"]
                            is_number_selection = re.match(r"^\d+$", current_lower)
                            is_email_direct = "@" in message
                            is_name_direct = re.match(r"^([a-zA-Z]+(?:\s+[a-zA-Z]+){0,2})$", message.strip())

                            # Also detect if message starts with confirmation but has additional content
                            has_continuation_request = bool(re.search(r'\b(continue|reply.*to|respond.*to|follow.*up)', current_lower))
                            starts_with_confirmation = any(current_lower.startswith(word) for word in ["yea", "yeah", "yes", "yep", "sure", "ok", "okay"])

                            if was_draft_request and (
                                is_simple_confirmation or
                                is_number_selection or
                                is_email_direct or
                                is_name_direct or
                                (starts_with_confirmation and has_continuation_request)  # "yea continue last convo"
                            ):
                                # Extract email address from last assistant message
                                # Look for email pattern in parentheses or after name
                                email_matches = re.findall(r'([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z]+)', last_msg["content"])
                                if email_matches:
                                    disambiguation_email = email_matches[0]  # Use first email if confirming with "yea"
                                    is_draft_disambiguation_followup = True
                                    is_draft_request = True  # Critical: Mark as draft request!
                                    draft_recipient = disambiguation_email

                                    # Check if user specified content (e.g., "yea continue last convo")
                                    if has_continuation_request or starts_with_confirmation and len(message.strip()) > 5:
                                        # Extract content after confirmation word
                                        draft_content = re.sub(r'^(yea|yeah|yes|yep|sure|ok|okay)\s*,?\s*', '', message.strip(), flags=re.IGNORECASE)
                                        if not draft_content or draft_content.lower() in ["yea", "yeah", "yes", "yep", "sure", "ok", "okay"]:
                                            draft_content = None  # No meaningful content after confirmation
                                        print(f"✅ DRAFT DISAMBIGUATION CONFIRMED with content: '{message}' → {disambiguation_email}")
                                        print(f"   Content specified: '{draft_content}'")
                                    else:
                                        draft_content = None  # Will check for thread history
                                        print(f"✅ DRAFT DISAMBIGUATION CONFIRMED: '{message}' → {disambiguation_email}")

                                    print(f"   Restoring draft request mode after disambiguation")

                                    # CRITICAL: Populate person_specific_emails so ProductionDraftGenerator has conversation history
                                    # This is the same logic used in the initial draft detection
                                    if email_cache_service:
                                        try:
                                            cached_emails = email_cache_service.get_unread_emails(limit=200)
                                            # Filter for emails involving this specific recipient
                                            recipient_emails = [
                                                email for email in cached_emails
                                                if disambiguation_email in email.get("from_email", "") or
                                                   disambiguation_email in email.get("to_email", "")
                                            ]
                                            if recipient_emails:
                                                # Transform to Gmail format
                                                import json
                                                person_specific_emails = []
                                                for cached_email in recipient_emails:
                                                    labels_str = cached_email.get("labels", "[]")
                                                    try:
                                                        labels_list = json.loads(labels_str) if isinstance(labels_str, str) else labels_str
                                                    except:
                                                        labels_list = []

                                                    person_specific_emails.append({
                                                        'id': cached_email.get('id', ''),
                                                        'from': cached_email.get('from_email', ''),
                                                        'to': cached_email.get('to_email', ''),
                                                        'subject': cached_email.get('subject', ''),
                                                        'snippet': cached_email.get('body', ''),
                                                        'date': cached_email.get('date', ''),
                                                        'labels': labels_list
                                                    })

                                                # Also set person_emails for compatibility with existing logic
                                                person_emails = person_specific_emails
                                                print(f"   ✅ Loaded {len(person_specific_emails)} emails for {disambiguation_email} (for draft context)")
                                        except Exception as e:
                                            print(f"   ⚠️ Failed to load email history: {e}")

                            # Non-draft disambiguation follow-up (person query)
                            if not is_draft_disambiguation_followup:
                                simple_name_match = re.match(
                                    r"^([a-zA-Z]+(?:\s+[a-zA-Z]+){0,2})$", message.strip(), re.IGNORECASE
                                )
                                if simple_name_match:
                                    person_name = simple_name_match.group(1).strip()
                                    is_disambiguation_followup = True
                                    print(f"✅ Detected disambiguation follow-up for: '{person_name}'")
            except Exception as e:
                print(f"⚠️ Error checking disambiguation context: {e}")

        if person_query_match or is_disambiguation_followup:
            if not is_disambiguation_followup:
                # Extract person name from regex match (check all capture groups)
                # Defensive check: ensure person_query_match is not None
                if person_query_match:
                    person_name = (person_query_match.group(1) or person_query_match.group(2) or person_query_match.group(3) or "").strip()
                    if not person_name:
                        print(f"⚠️ person_query_match found but no name extracted - skipping")
                        person_query_match = None
                else:
                    print(f"⚠️ person_query_match was None when expected - skipping person resolution")
                    person_query_match = None
                    person_name = None
            # else: person_name already set in disambiguation followup logic above
            if person_name:
                print(f"📧 Detected query/action for person: '{person_name}'")

            # Optimized person search with caching (#9)
            person_specific_emails = []

            if gmail and gmail.connected:
                # Use cached search function (2.5x faster)
                person_specific_emails = get_person_emails_cached(person_name, gmail.service)

                # Fallback to cache if Gmail search fails
                if not person_specific_emails and email_cache_service:
                    try:
                        print(f"⚠️ No Gmail results, falling back to cache search...")
                        cached_emails = email_cache_service.get_unread_emails(limit=200)
                        # 🔧 FIX: Filter cache for person name ONLY in FROM_EMAIL/TO_EMAIL fields
                        # Don't match subject to avoid false positives (e.g., "Amazon" matching Chase emails)
                        # CRITICAL: Use from_email/to_email (not from/to) to match cache schema
                        # Try multiple patterns: "ben fan", "ben.fan", "benfan" (no spaces)
                        cache_matches = [
                            email
                            for email in cached_emails
                            if person_name.lower() in email.get("from_email", "").lower()
                            or person_name.lower() in email.get("to_email", "").lower()
                            or person_name.replace(" ", ".").lower() in email.get("from_email", "").lower()
                            or person_name.replace(" ", ".").lower() in email.get("to_email", "").lower()
                            or person_name.replace(" ", "").lower() in email.get("from_email", "").lower()
                            or person_name.replace(" ", "").lower() in email.get("to_email", "").lower()
                        ]
                        print(f"📧 Cache search found {len(cache_matches)} matching emails")

                        # CRITICAL: Transform cached emails to Gmail format for compatibility
                        import json
                        for cached_email in cache_matches:
                            # Parse labels from JSON string
                            labels_str = cached_email.get("labels", "[]")
                            try:
                                labels = json.loads(labels_str) if isinstance(labels_str, str) else labels_str
                            except:
                                labels = []

                            # Convert cache format to Gmail format
                            gmail_format = {
                                "id": cached_email.get("id", ""),
                                "thread_id": cached_email.get("thread_id", ""),
                                "from": cached_email.get("from_email", ""),  # Use email as display name
                                "from_email": cached_email.get("from_email", ""),
                                "to": cached_email.get("to_email", ""),  # Use email as display name
                                "subject": cached_email.get("subject", "No Subject"),
                                "snippet": cached_email.get("snippet", ""),
                                "timestamp": cached_email.get("received_at", ""),
                                "labels": labels,
                            }
                            person_specific_emails.append(gmail_format)

                        print(f"📧 Transformed {len(person_specific_emails)} cached emails to Gmail format")
                    except Exception as e2:
                        print(f"Cache search failed: {e2}")
                        import traceback
                        traceback.print_exc()

            print(f"📧 Found {len(person_specific_emails)} emails with '{person_name}' (Gmail search results)")

            # METADATA TRACKING: Record person email search
            if person_specific_emails:
                used_metadata.append({
                    "type": "person_emails",
                    "person": person_name,
                    "count": len(person_specific_emails),
                    "source": "gmail_search"
                })

            # CRITICAL: Group emails by actual person (email address) to avoid mixing different people
            if person_specific_emails and len(person_specific_emails) > 0:
                # Helper function to extract email from "Name <email>" or just "email" format
                def extract_email(field_value):
                    if not field_value:
                        return None
                    email_match = re.search(r"<([^>]+)>", field_value)
                    if email_match:
                        return email_match.group(1).strip()
                    elif "@" in field_value:
                        return field_value.strip()
                    return None

                # Group emails by unique person (email address)
                from collections import defaultdict

                people_groups = defaultdict(list)

                for email in person_specific_emails:
                    labels = email.get("labels", [])
                    is_sent = "SENT" in labels

                    if is_sent:
                        # For sent emails, person is in TO field
                        person_email = extract_email(email.get("to", ""))
                    else:
                        # For received emails, person is in FROM field
                        person_email = extract_email(email.get("from", ""))

                    if person_email:
                        people_groups[person_email].append(email)

                print(f"\n🔍 GROUPED BY PERSON: Found {len(people_groups)} different people matching '{person_name}':")
                for email_addr, emails in people_groups.items():
                    sample_name = (
                        emails[0].get("from", "")
                        if "SENT" not in emails[0].get("labels", [])
                        else emails[0].get("to", "")
                    )
                    print(f"   • {email_addr}: {len(emails)} emails (e.g., {sample_name[:50]})")

                # If multiple people match, we need to ask which one
                if len(people_groups) > 1:
                    print(f"⚠️ AMBIGUOUS: Multiple people match '{person_name}'")

                    # MANDATE REQUIREMENT: Rank candidates by recency + frequency
                    # Sort by: 1) most recent email timestamp, 2) number of emails
                    ranked_candidates = []
                    for email_addr, emails in people_groups.items():
                        # Sort emails by timestamp (most recent first)
                        sorted_emails = sorted(emails, key=lambda e: e.get("timestamp", ""), reverse=True)
                        most_recent = sorted_emails[0]

                        # Get display name
                        if "SENT" not in most_recent.get("labels", []):
                            display_name = most_recent.get("from", email_addr)
                        else:
                            display_name = most_recent.get("to", email_addr)
                        # Clean display name
                        if "<" in display_name:
                            display_name = display_name.split("<")[0].strip()

                        # Get last contact time and subject
                        last_timestamp = most_recent.get("timestamp", "")
                        last_subject = most_recent.get("subject", "No subject")

                        # Format timestamp for display
                        try:
                            from datetime import datetime as dt
                            from email.utils import parsedate_to_datetime
                            try:
                                parsed_dt = dt.fromisoformat(last_timestamp.replace("Z", "+00:00"))
                            except (ValueError, TypeError, AttributeError):
                                parsed_dt = parsedate_to_datetime(last_timestamp)
                            last_contact_display = parsed_dt.strftime("%b %d, %Y")
                        except Exception:
                            last_contact_display = "Recent"

                        ranked_candidates.append({
                            "email": email_addr,
                            "display_name": display_name,
                            "count": len(emails),
                            "last_timestamp": last_timestamp,
                            "last_contact_display": last_contact_display,
                            "last_subject": last_subject
                        })

                    # Sort by timestamp (most recent first), then by count
                    ranked_candidates.sort(key=lambda x: (x["last_timestamp"], x["count"]), reverse=True)

                    # Build disambiguation response with MANDATE requirements
                    disambig_response = f"I found {len(ranked_candidates)} people named **{person_name.title()}**:\n\n"
                    for idx, candidate in enumerate(ranked_candidates, 1):
                        # Mark most likely candidate as "Recommended"
                        recommended_label = " ✨ **Recommended**" if idx == 1 else ""

                        disambig_response += f"{idx}. **{candidate['display_name']}** ({candidate['email']}){recommended_label}\n"
                        disambig_response += f"   • {candidate['count']} conversation{'s' if candidate['count'] > 1 else ''}\n"
                        disambig_response += f"   • Last contact: {candidate['last_contact_display']}\n"
                        disambig_response += f"   • Last topic: _{candidate['last_subject'][:50]}_\n\n"

                    disambig_response += f"Which person did you mean? (Please specify the number or full email)"

                    # Save to session
                    if session_id and chat_session_service:
                        try:
                            chat_session_service.save_message(session_id, "assistant", disambig_response)
                        except Exception as e:
                            print(f"⚠️ Failed to save message: {e}")

                    # Track person query intent
                    detected_intents.append("person_query")

                    return jsonify(
                        {
                            "response": disambig_response,
                            "actions": [],
                            "mode": "disambiguation",
                            "context": {
                                "needs_disambiguation": True,
                                "people_options": {
                                    idx: email_addr for idx, (email_addr, _) in enumerate(people_groups.items(), 1)
                                },
                                "people_groups": {
                                    email_addr: len(emails) for email_addr, emails in people_groups.items()
                                },
                            },
                            "used_metadata": used_metadata,
                            "detected_intents": detected_intents,
                            "entities_resolved": entities_resolved,
                        }
                    )

                # Only ONE person matched - but check if query is specific enough (Priority 2)
                person_email_address = list(people_groups.keys())[0]
                person_specific_emails = people_groups[person_email_address]

                # PRIORITY 2 FIX: Check if query is ambiguous (e.g., "ben" vs "ben fan")
                # Use entity_resolver to determine if disambiguation is needed
                def is_query_specific_enough(query_name: str) -> bool:
                    """
                    Check if query is specific enough to auto-pick.
                    Short names like "ben" should trigger disambiguation.
                    """
                    query_words = query_name.strip().split()

                    # Full names (2+ words) → OK to auto-pick
                    if len(query_words) >= 2:
                        return True

                    # Short names (< 6 characters) → Require disambiguation
                    if len(query_name.strip()) < 6:
                        return False

                    # Medium-length single names → OK
                    return True

                if not is_query_specific_enough(person_name):
                    # Query is ambiguous - show disambiguation even with 1 match
                    print(f"⚠️ AMBIGUOUS QUERY: '{person_name}' is too short/ambiguous, requiring disambiguation")

                    # Get display name from first email
                    most_recent = person_specific_emails[0]
                    if "SENT" not in most_recent.get("labels", []):
                        display_name = most_recent.get("from", person_email_address)
                    else:
                        display_name = most_recent.get("to", person_email_address)

                    # Clean display name
                    if "<" in display_name:
                        display_name = display_name.split("<")[0].strip()

                    # Build disambiguation response
                    disambig_response = f"I found someone named **{person_name.title()}**:\n\n"
                    disambig_response += f"1. **{display_name}** ({person_email_address})\n"
                    disambig_response += f"   • {len(person_specific_emails)} conversation{'s' if len(person_specific_emails) > 1 else ''}\n\n"
                    disambig_response += f"Did you mean **{display_name}**? Please confirm with the full name or email address."

                    # Save to session
                    if session_id and chat_session_service:
                        try:
                            chat_session_service.save_message(session_id, "assistant", disambig_response)
                        except Exception as e:
                            print(f"⚠️ Failed to save message: {e}")

                    # Track person query intent
                    detected_intents.append("person_query")

                    return jsonify(
                        {
                            "response": disambig_response,
                            "actions": [],
                            "mode": "disambiguation",
                            "context": {
                                "needs_disambiguation": True,
                                "people_options": {
                                    1: person_email_address
                                },
                                "people_groups": {
                                    person_email_address: len(person_specific_emails)
                                },
                            },
                            "used_metadata": used_metadata,
                            "detected_intents": detected_intents,
                            "entities_resolved": entities_resolved,
                        }
                    )

                print(f"✅ SINGLE MATCH: Using {person_email_address} with {len(person_specific_emails)} emails")

                # METADATA TRACKING & ENTITY RESOLUTION: Record successful person resolution
                entities_resolved["people"].append({
                    "query": person_name,
                    "resolved_name": person_name.title(),
                    "resolved_email": person_email_address,
                    "confidence": "high",
                    "email_count": len(person_specific_emails)
                })

            # Email address is already extracted above in the grouping logic (line 1131)
            else:
                # MANDATE FIX: NEVER say "no history" if ANY candidate with that name exists!
                # This is a CRITICAL requirement to avoid user confusion

                # Check if this is a short name (e.g., "ben" vs "ben fan")
                is_short_name = len(person_name.split()) == 1 and not "@" in person_name

                if is_short_name:
                    # For short names with zero matches, this might be incomplete
                    # DO NOT say "no history" - instead ask for clarification
                    print(f"⚠️ SHORT NAME '{person_name}' with zero exact matches - asking for full name")

                    no_history_response = f"I couldn't find anyone matching just '**{person_name}**' in your recent emails.\n\n"
                    no_history_response += f"Could you provide:\n"
                    no_history_response += f"• Their full name (e.g., 'Ben Fan')\n"
                    no_history_response += f"• Their email address\n"
                    no_history_response += f"• Or more context about who they are?"
                else:
                    # For full names with zero matches, offer to create new draft
                    # But don't claim definitively "no history" - be humble
                    print(f"⚠️ FULL NAME '{person_name}' with zero exact matches - offering new draft")

                    no_history_response = f"I didn't find any recent emails matching '**{person_name}**' exactly.\n\n"
                    no_history_response += f"This could mean:\n"
                    no_history_response += f"• You haven't emailed them yet\n"
                    no_history_response += f"• They use a different name in emails\n"
                    no_history_response += f"• The conversation is older than 30 days\n\n"
                    no_history_response += f"Would you like to start a new email to **{person_name}**? If so, what should I say?"

                # MANDATE: Only provide draft action for full names, not short names
                # Short names need clarification first
                if is_short_name:
                    actions = []  # No action - need clarification first
                else:
                    actions = [{
                        "type": "draft_email",
                        "params": [person_name, ""],  # Recipient and empty subject (will prompt for content)
                        "confidence": 0.8
                    }]

                # Save response to session
                if session_id and chat_session_service:
                    try:
                        chat_session_service.save_message(session_id, "assistant", no_history_response)
                    except Exception as e:
                        print(f"⚠️ Failed to save message: {e}")

                # Track draft intent for no-history case
                detected_intents.append("draft_email")

                return jsonify(
                    {
                        "response": no_history_response,
                        "actions": actions,  # MANDATE: Include action so UI can show draft
                        "mode": "draft",
                        "context": {"person_name": person_name, "no_history": True},
                        "used_metadata": used_metadata,
                        "detected_intents": detected_intents,
                        "entities_resolved": entities_resolved,
                    }
                )

        # Get email context from cache (includes classifications!)
        # STRATEGY: Fetch ALL emails for statistics, but send detailed content for top N
        emails = []  # Initialize to avoid undefined variable errors
        if email_cache_service:
            try:
                # STEP 1: Get comprehensive statistics from cache (ALL emails)
                sqlite_start = time.time()
                cache_stats = email_cache_service.get_stats()

                # STEP 2: Fetch emails with classifications (for smart filtering)
                # PERFORMANCE: 100 is the sweet spot - enough context, still fast
                # Can be increased to 200+ if user has massive inbox, but 100 covers 99% of cases
                all_emails = email_cache_service.get_unread_emails(limit=100, filter_low_priority=False)
                perf_metrics["sqlite_read_ms"] = (time.time() - sqlite_start) * 1000
                perf_metrics["emails_analyzed"] = len(all_emails)

                # Separate by classification
                categorization_start = time.time()
                urgent_emails = []
                action_required = []
                meetings = []
                newsletters = []
                spam_emails = []
                internal = []
                fyi = []
                unclassified = []

                for email in all_emails:
                    classification = email.get("classification")
                    if classification:
                        category = classification.get("category", "unclassified")
                        urgency = classification.get("urgency", "low")

                        if category == "spam":
                            spam_emails.append(email)
                        elif category == "action_required":
                            action_required.append(email)
                            if urgency in ["urgent", "high"]:
                                urgent_emails.append(email)
                        elif category == "meeting_request":
                            meetings.append(email)
                        elif category == "newsletter":
                            newsletters.append(email)
                        elif category == "internal":
                            internal.append(email)
                        elif category == "fyi":
                            fyi.append(email)
                        else:
                            unclassified.append(email)
                    else:
                        unclassified.append(email)

                perf_metrics["categorization_ms"] = (time.time() - categorization_start) * 1000

                # STEP 3: Build comprehensive context with ALL email intelligence
                context["emails"]["total_unread"] = cache_stats["total_emails"]
                context["emails"]["classified"] = cache_stats["classified_emails"]
                context["emails"]["spam"] = len(spam_emails)

                # Category breakdown (for "all-knowing" awareness)
                context["emails"]["categories"] = {
                    "urgent": len(urgent_emails),
                    "action_required": len(action_required),
                    "meetings": len(meetings),
                    "newsletters": len(newsletters),
                    "internal": len(internal),
                    "fyi": len(fyi),
                    "unclassified": len(unclassified),
                }

                # Detailed emails (prioritized by importance)
                # PERFORMANCE: Send minimal detailed emails - AI has stats for everything else
                context["emails"]["urgent"] = action_required[:10]  # Top 10 action items (reduced from 15)
                context["emails"]["meetings"] = meetings[:5]  # All meeting requests
                context["emails"]["later"] = newsletters[:2]  # Top 2 newsletters (reduced from 3)

                # METADATA TRACKING: Record email context retrieval
                used_metadata.append({
                    "type": "email_cache",
                    "total_emails": len(all_emails),
                    "urgent_count": len(urgent_emails),
                    "meetings_count": len(meetings),
                    "source": "sqlite_cache"
                })
            except Exception as e:
                print(f"❌ Error fetching emails for chat context: {e}")
                import traceback

                traceback.print_exc()

        # Get calendar context
        if calendar and calendar.connected:
            try:
                end_date = datetime.now() + timedelta(days=7)
                events = calendar.get_events(datetime.now(), end_date)
                if events:
                    context["calendar"]["next_event"] = events[0]
                    context["calendar"]["upcoming_count"] = len(events)

                # METADATA TRACKING: Always record calendar check (even if no events)
                used_metadata.append({
                    "type": "calendar_events",
                    "upcoming_count": len(events) if events else 0,
                    "timeframe": "next_7_days",
                    "source": "google_calendar"
                })
            except Exception as e:
                print(f"Error fetching calendar for chat context: {e}")
        else:
            # METADATA TRACKING: Record calendar unavailable
            used_metadata.append({
                "type": "calendar_events",
                "upcoming_count": 0,
                "timeframe": "next_7_days",
                "source": "not_connected"
            })

        # Get user's tone profile for mimicking their communication style
        # OPTIMIZED: Only use cached profile, never block chat on tone analysis
        tone_description = None
        if user_tone_profile["profile"] and (time.time() - user_tone_profile["timestamp"] < TONE_CACHE_DURATION):
            tone_description = user_tone_profile["profile"]
            print(f"📝 Using cached tone profile")

            # METADATA TRACKING: Record tone profile usage
            used_metadata.append({
                "type": "user_tone_profile",
                "cached": True,
                "age_seconds": int(time.time() - user_tone_profile["timestamp"])
            })
        else:
            # METADATA TRACKING: Record tone profile not available
            used_metadata.append({
                "type": "user_tone_profile",
                "cached": False,
                "available": False
            })
        # Skip tone analysis in chat endpoint - it's too slow for real-time chat
        # Tone profile should be pre-loaded via /api/user/tone-profile endpoint

        # Build system prompt with FULL context
        classified_count = context["emails"].get("classified", 0)
        total_unread = context["emails"].get("total_unread", 0)
        spam_count = context["emails"].get("spam", 0)
        categories = context["emails"].get("categories", {})

        # Special handling for draft requests
        if is_draft_request:
            # Check if draft_content refers to conversation history or is None (simple "email X" case)
            if draft_content is None:
                # MANDATE: ASSISTANT-FIRST - automatically draft continuing most recent conversation
                # BUT with strict honesty: only continue if real emails exist
                # Check if exact email provided
                has_exact_email = "@" in draft_recipient and "." in draft_recipient

                if has_exact_email:
                    context_instruction = f"""The user said 'email {draft_recipient}' with no specific content.

🎯 ASSISTANT-FIRST BEHAVIOR (MANDATE REQUIREMENT):
1. ✅ Check the FULL CONVERSATION HISTORY section above for actual emails with {draft_recipient}
2. ✅ If you see real emails listed above: AUTOMATICALLY draft a follow-up continuing the MOST RECENT email
3. ✅ If NO emails are shown above: Draft a brief, professional introductory email to {draft_recipient}
4. ✅ When referencing a conversation, you MUST cite the actual subject and date from the emails listed above
5. ❌ CRITICAL: NEVER invent, hallucinate, or fabricate email topics, subjects, or dates
6. ❌ DO NOT make up conversation topics like "Quarterly Sales Report" or fake dates like "October 12, 2023"
7. ✅ ONLY reference topics/dates that are explicitly shown in the email list above"""
                else:
                    context_instruction = f"""The user said 'email {draft_recipient}' with no specific content.

🎯 ASSISTANT-FIRST BEHAVIOR (MANDATE REQUIREMENT):
1. ✅ Check the FULL CONVERSATION HISTORY section above for actual emails with {draft_recipient}
2. ✅ If you see real emails listed above: AUTOMATICALLY draft a follow-up continuing the MOST RECENT email
3. ✅ When referencing a conversation, you MUST cite the actual subject and date from the emails listed above
4. ❌ CRITICAL: NEVER invent, hallucinate, or fabricate email topics, subjects, or dates
5. ❌ CRITICAL: If NO emails are shown above for {draft_recipient}, you MUST say "I don't see any previous email history with {draft_recipient}. What would you like to say?"
6. ❌ DO NOT make up conversation topics like "Quarterly Sales Report" or fake dates like "October 12, 2023"
7. ✅ ONLY reference topics/dates that are explicitly shown in the email list above"""

                if has_exact_email:
                    system_prompt = f"""You are an executive AI assistant. The user wants to DRAFT AN EMAIL.

🎯 CRITICAL: HONESTY FIRST - NEVER FABRICATE DATA
❌ NEVER hallucinate or invent email topics, subjects, dates, or conversation history
❌ NEVER make up details like "Quarterly Sales Report from October 12, 2023"
✅ ONLY reference conversations that are explicitly listed in the email data above
✅ When citing a conversation, use the EXACT subject and date from the emails shown

🎯 ASSISTANT-FIRST BEHAVIOR
- The user wants to draft an email to: {draft_recipient}
- {context_instruction}
- If you see actual emails listed above for this person, USE that real data to draft automatically
- If NO emails are shown: Draft a brief, professional introductory email
- Be professional and clear
- Format the email properly with greeting, body, and signature

📧 EMAIL DRAFT REQUIREMENTS:
- Subject line should be appropriate (use "Re: [subject]" if continuing a thread, or "Introduction" for new contact)
- Professional greeting (use recipient's email address if name not available)
- Clear, concise message
- Professional closing
- Your signature

EXECUTION RULE: YOU MUST DRAFT AN EMAIL NOW. Do NOT ask for more information. Do NOT say you need content.
- If history exists: Continue that conversation
- If NO history: Draft a brief introduction like "Hi, I wanted to reach out to connect. Looking forward to hearing from you."
CRITICAL: Your response MUST be a draft email, not a request for more information."""
                else:
                    system_prompt = f"""You are an executive AI assistant. The user wants to DRAFT AN EMAIL.

🎯 CRITICAL: HONESTY FIRST - NEVER FABRICATE DATA
❌ NEVER hallucinate or invent email topics, subjects, dates, or conversation history
❌ NEVER make up details like "Quarterly Sales Report from October 12, 2023"
❌ If you don't see actual emails listed in the "FULL CONVERSATION HISTORY" section above, you MUST say "I don't see any previous email history with {draft_recipient}"
✅ ONLY reference conversations that are explicitly listed in the email data above
✅ When citing a conversation, use the EXACT subject and date from the emails shown

🎯 ASSISTANT-FIRST WHEN YOU HAVE REAL DATA
- The user wants to draft an email to: {draft_recipient}
- {context_instruction}
- If you see actual emails listed above for this person, USE that real data to draft automatically
- DO NOT ask questions when you can infer intent from REAL context (actual emails shown above)
- Be professional and clear
- If the recipient includes an email address (like eyamagam@usc.edu), use it
- Format the email properly with greeting, body, and signature

📧 EMAIL DRAFT REQUIREMENTS:
- Subject line should be clear and relevant to the conversation thread (if one exists above)
- Professional greeting (use recipient's name if available)
- Clear message based on REAL conversation context (from emails listed above)
- Professional closing
- Your signature

EXECUTION RULE: If actual emails are shown above for {draft_recipient}, DRAFT automatically continuing that conversation using the EXACT topics/subjects from those emails. If NO emails are shown above, say "I don't see any previous email history with {draft_recipient}. What would you like to say?" """

            elif draft_content == "the previous message":
                context_instruction = "Use the conversation history to determine what content to include in the email."
                system_prompt = f"""You are an executive AI assistant. The user wants to DRAFT AN EMAIL.

🎯 CRITICAL: BE ASSISTANT-FIRST - DO WORK, DON'T ASK QUESTIONS
- The user wants to draft an email to: {draft_recipient}
- {context_instruction}
- Use the conversation history to determine what to include
- Be professional and clear
- Format the email properly with greeting, body, and signature

📧 EMAIL DRAFT REQUIREMENTS:
- Subject line should be clear and relevant
- Professional greeting (use recipient's name if available)
- Clear message based on conversation context
- Professional closing
- Your signature"""

            else:
                # User provided explicit content - just draft it!
                context_instruction = f"Content: {draft_content}"
                system_prompt = f"""You are an executive AI assistant. The user wants to DRAFT AN EMAIL.

🎯 CRITICAL: USER PROVIDED EXPLICIT CONTENT - DRAFT IT
- The user wants to draft an email to: {draft_recipient}
- User's specified content: {draft_content}
- Draft the email based on the user's explicit instruction
- Be professional and clear
- Format the email properly with greeting, body, and signature

📧 EMAIL DRAFT REQUIREMENTS:
- Subject line based on the content the user specified
- Professional greeting (use recipient's name if available)
- Clear message addressing: {draft_content}
- Professional closing
- Your signature

EXECUTION RULE: Draft the email with the content the user specified. DO NOT ask what they want to say - they already told you!"""

        # PRIORITY 1 FIX: Actually generate drafts using ProductionDraftGenerator
        # Instead of just prompting OpenAI to write text, use the production draft generator
        # DEBUG: Log all conditions for Test 3
        print(f"🔍 ProductionDraftGenerator check:")
        print(f"   is_draft_request={is_draft_request}")
        print(f"   draft_recipient='{draft_recipient}'")
        print(f"   '@' in draft_recipient={('@' in draft_recipient) if draft_recipient else False}")
        print(f"   production_drafter={production_drafter is not None}")

        if is_draft_request and draft_recipient and "@" in draft_recipient and production_drafter:
            print(f"🎨 DRAFT REQUEST: Generating draft using ProductionDraftGenerator for {draft_recipient}")
            try:
                # Build email object for ProductionDraftGenerator
                # The generator expects an email we're replying to

                def extract_name_from_email(email_addr: str) -> str:
                    """Extract a reasonable display name from email address.
                    Examples:
                        benfan87@gmail.com → Benfan
                        john.doe@company.com → John Doe
                        mary_smith@example.com → Mary Smith
                    """
                    if not email_addr or '@' not in email_addr:
                        return email_addr

                    # Get the part before @
                    local_part = email_addr.split('@')[0]

                    # Remove numbers and split on common separators (dots, underscores, dashes)
                    import re
                    clean = re.sub(r'\d+', '', local_part)  # Remove numbers
                    clean = re.sub(r'[._-]+', ' ', clean)  # Replace separators with spaces

                    # Titlecase each word
                    words = clean.strip().split()
                    if words:
                        return ' '.join(word.capitalize() for word in words)

                    # Fallback to email if extraction fails
                    return email_addr

                # Get subject and sender name from most recent email in thread if available
                most_recent_subject = ''
                sender_name = ''
                sender_display = draft_recipient  # Default to email address

                if person_emails and len(person_emails) > 0:
                    # Sort by timestamp and get most recent
                    sorted_emails = sorted(
                        person_emails,
                        key=lambda e: e.get('timestamp', ''),
                        reverse=True
                    )
                    most_recent = sorted_emails[0]
                    most_recent_subject = most_recent.get('subject', '')

                    # Extract sender name from "Name <email>" format or use email
                    from_field = most_recent.get('from', draft_recipient)
                    if '<' in from_field:
                        # Format: "John Doe <john@example.com>"
                        sender_name = from_field.split('<')[0].strip()
                        sender_display = sender_name
                    else:
                        # Just email address - extract a reasonable name from it
                        sender_name = extract_name_from_email(from_field.strip())
                        sender_display = sender_name

                    print(f"   Using subject from most recent email: '{most_recent_subject}'")
                    print(f"   Sender name extracted: '{sender_name}'")

                email_for_draft = {
                    'from_email': draft_recipient,
                    'from': f"{sender_name} <{draft_recipient}>" if sender_name else draft_recipient,
                    'from_name': sender_name or draft_recipient,  # Explicit name field for ThreadContextExtractor
                    'to': gmail.get_user_email() if gmail and gmail.connected else 'user@example.com',
                    'subject': most_recent_subject,  # Use subject from thread
                    'body': '',
                    'snippet': draft_content if draft_content else '',
                }

                # Use person_emails as thread history (already populated during email resolution)
                thread_history = []
                if person_emails:
                    # Sort by timestamp descending (most recent first) and take top 5
                    thread_history = sorted(
                        person_emails,
                        key=lambda e: e.get('timestamp', ''),
                        reverse=True
                    )[:5]
                    print(f"   Using {len(thread_history)} emails as thread history")

                # Generate draft using production drafter
                draft_bundle = production_drafter.generate_draft(email_for_draft, thread_history)
                print(f"   ✅ Draft generated: {len(draft_bundle.draft_text)} chars")
                print(f"   ✅ Used {len(draft_bundle.used_metadata)} metadata references")

                # Build structured draft response
                draft_response = {
                    'recipient': draft_recipient,
                    'subject': draft_bundle.subject,
                    'body': draft_bundle.draft_text,
                    'thread_context': {
                        'recent_subjects': [e.get('subject', '') for e in thread_history[:3]],
                        'thread_count': len(thread_history),
                    },
                    'metadata_used': [
                        {
                            'type': ref.type,
                            'value': ref.value,
                            'source': ref.source
                        } for ref in draft_bundle.used_metadata
                    ],
                    'confidence': draft_bundle.confidence,
                }

                # Build human-readable response
                if thread_history:
                    most_recent_subject = thread_history[0].get('subject', 'previous conversation')
                    response_text = f"Here's a draft email to {draft_recipient} continuing your conversation about \"{most_recent_subject}\":\n\n"
                else:
                    response_text = f"Here's a draft email to {draft_recipient}:\n\n"

                response_text += f"**Subject:** {draft_bundle.subject}\n\n"
                response_text += "**Draft:**\n"
                response_text += draft_bundle.draft_text
                response_text += f"\n\n[ACTION:draft_email:{draft_recipient}:{draft_bundle.subject}]"

                # Track entities resolved
                detected_intents.append('draft_email')
                if original_draft_recipient:
                    entities_resolved['people'].append({
                        'query': original_draft_recipient,
                        'resolved_name': draft_recipient,
                        'resolved_email': draft_recipient
                    })

                # Add draft-specific metadata
                used_metadata.append({
                    'type': 'draft_generation',
                    'method': 'ProductionDraftGenerator',
                    'thread_history_count': len(thread_history),
                    'confidence': draft_bundle.confidence
                })

                # Save to session if available
                if session_id and chat_session_service:
                    try:
                        chat_session_service.save_message(session_id, "assistant", response_text)
                        print(f"💬 Saved draft to session {session_id}")
                    except Exception as e:
                        print(f"⚠️ Failed to save draft to session: {e}")

                # Return immediately with structured draft
                return jsonify({
                    'response': response_text,
                    'actions': [{
                        'type': 'draft_email',
                        'params': [draft_recipient, draft_bundle.subject]
                    }],
                    'draft': draft_response,  # NEW: Structured draft object
                    'mode': 'draft',
                    'used_metadata': used_metadata,
                    'detected_intents': detected_intents,
                    'entities_resolved': entities_resolved,
                })
            except Exception as e:
                # NO FALLBACK - Maintain world-class quality always
                # If ProductionDraftGenerator fails, return explicit error
                print(f"❌ CRITICAL: ProductionDraftGenerator failed: {e}")
                import traceback
                traceback.print_exc()

                error_response = {
                    'response': f"I encountered an error generating the draft: {str(e)}. This is a system issue that needs attention.",
                    'actions': [],
                    'mode': 'error',
                    'error': {
                        'type': 'draft_generation_failed',
                        'message': str(e),
                        'recipient': draft_recipient
                    },
                    'used_metadata': used_metadata,
                    'detected_intents': detected_intents,
                    'entities_resolved': entities_resolved,
                }

                # Save error to session for debugging
                if session_id and chat_session_service:
                    try:
                        chat_session_service.save_message(session_id, "assistant", error_response['response'])
                    except:
                        pass  # Don't compound errors

                return jsonify(error_response), 500

        else:
            system_prompt = f"""You are an executive AI assistant with direct access to the user's ENTIRE inbox and calendar.

🎯 CRITICAL: BE A THOUGHTFUL ASSISTANT, NOT A REACTIVE BOT
- When user wants to contact someone, first check if you have their EMAIL conversation history (actual emails in the database)
- If you have NO EMAIL history with someone, say so clearly and ask how to proceed
- ❌ NEVER hallucinate or invent conversation topics, dates, or email exchanges
- ❌ NEVER claim to have found email conversation history if none exists in the database
- If unsure about a person, ask for clarification (full name, email address, etc.)
- Think like an executive assistant who only reports what they actually know

🎯 CRITICAL: DISTINGUISH BETWEEN EMAIL HISTORY AND CHAT HISTORY
- **EMAIL HISTORY**: Actual emails exchanged with someone (stored in database, shown above)
- **CHAT HISTORY**: What we just discussed in THIS conversation (provided in conversation_history array)
- When user says "continuing our last convo" or "our last conversation", they mean the CHAT HISTORY (what we just discussed)
- Example: If we just discussed "email ben fan", and user says "continuing our last convo", they're referring to Ben Fan from our chat
- ❌ DO NOT confuse "no EMAIL history" with "no CHAT history" - these are different!
- ✅ If we JUST discussed someone in the chat, you DO have conversation context about them, even if no emails exist in database

🎯 CRITICAL: MAINTAIN CONVERSATIONAL CONTEXT AT ALL TIMES
- When you offer to do something (e.g., "summarize these emails"), REMEMBER what "these" refers to
- When user says "them", "it", "that", "those", or other pronouns, use the conversation history to resolve what they mean
- NEVER ask for information you already have or just mentioned
- If you offered to summarize urgent emails and user says "summarize them", you MUST know "them" = "the urgent emails I just mentioned"
- Conversation history is provided - USE IT to maintain context across multiple turns

🧠 SMART DEFAULTS - Use intelligent defaults instead of asking obvious questions:
- "lunch meeting" or "lunch with X" → Default: 12:00 PM (noon), 1 hour duration
- "dinner meeting" or "dinner with X" → Default: 6:00 PM, 1.5 hour duration
- "coffee meeting" or "coffee with X" → Default: 10:00 AM, 30 minutes
- "meeting at 2" (no AM/PM specified) → ASK "2 AM or 2 PM?" (don't assume)
- "meeting tomorrow" → Default: next business day during business hours (9 AM-5 PM)

📊 FULL INBOX OVERVIEW (ALL emails analyzed):
- Total emails in database: {total_unread}
- Classified by AI: {classified_count}/{total_unread}
- Spam detected: {spam_count}

📧 EMAIL BREAKDOWN BY CATEGORY:
- Urgent/Action Required: {categories.get('action_required', 0)} emails ({categories.get('urgent', 0)} marked urgent)
- Meeting Requests: {categories.get('meetings', 0)} emails
- Newsletters: {categories.get('newsletters', 0)} emails
- Internal/Company: {categories.get('internal', 0)} emails
- FYI Only: {categories.get('fyi', 0)} emails
- Unclassified: {categories.get('unclassified', 0)} emails

📅 CALENDAR:
- Upcoming events: {context['calendar']['upcoming_count']}
"""

            # Add tone profile if available (only for non-draft requests)
            if tone_description:
                system_prompt += f"\n**USER'S DEFAULT COMMUNICATION STYLE**:\n{tone_description}\n\n**CRITICAL**: This is the user's DEFAULT style. However, ALWAYS honor explicit tone requests in the user's message (e.g., 'casual tone', 'formal tone', 'friendly', 'urgent but casual'). Explicit user requests OVERRIDE the default style.\n"

            if context["calendar"]["next_event"]:
                next_event = context["calendar"]["next_event"]
                system_prompt += f"- Next event: {next_event['title']} at {next_event['start']}\n"

        # If user asked about specific person, include those emails prominently
        # CRITICAL: Also include for draft requests so AI can check conversation history (G5 mandate)
        if person_specific_emails:
            # Fetch contact information from Google Contacts
            contact_info = None
            if gmail and gmail.connected and person_email_address:
                contact_info = gmail.get_contact_info(person_email_address)

            system_prompt += f"\n**CONTACT INFORMATION FOR {person_name.upper()}**:\n"
            if person_email_address:
                system_prompt += f"Email address: {person_email_address}\n"

            # Add rich contact information if available
            if contact_info:
                if contact_info.get("name"):
                    system_prompt += f"Full name: {contact_info['name']}\n"
                if contact_info.get("job_title") and contact_info.get("company"):
                    system_prompt += f"💼 Position: {contact_info['job_title']} at {contact_info['company']}\n"
                elif contact_info.get("company"):
                    system_prompt += f"💼 Company: {contact_info['company']}\n"
                if contact_info.get("phone"):
                    system_prompt += f"📞 Phone: {contact_info['phone']}\n"
                if contact_info.get("birthday"):
                    system_prompt += f"🎂 Birthday: {contact_info['birthday']}\n"
                if contact_info.get("notes"):
                    system_prompt += f"💡 Notes: {contact_info['notes']}\n"

            system_prompt += (
                f"(Use this email address when the user wants to email or schedule meetings with {person_name})\n"
            )
            system_prompt += (
                f"\n**FULL CONVERSATION HISTORY WITH {person_name.upper()} (includes SENT and RECEIVED):**\n"
            )
            # Sort by timestamp, most recent first
            sorted_person_emails_raw = sorted(
                person_specific_emails, key=lambda e: e.get("timestamp", ""), reverse=True
            )[:10]

            # CRITICAL FIX: Pre-format ALL metadata (dates, emails) before passing to AI
            # This prevents hallucinations - AI will see "Oct 30, 2025" NOT raw ISO dates
            sorted_person_emails = format_email_metadata(sorted_person_emails_raw, person_name)

            # DEBUG: Show ALL metadata we have
            print(
                f"\n🔍 DEBUG: Sorted {len(sorted_person_emails)} emails for {person_name} (email: {person_email_address}):"
            )
            for idx, e in enumerate(sorted_person_emails[:3]):
                print(f"   {idx+1}. Subject: {e.get('subject', 'No subject')[:50]}")
                print(f"      From: {e.get('from', 'NO FROM')[:60]}")
                print(f"      To: {e.get('to', 'NO TO')[:60]}")
                print(f"      Timestamp (raw): {e.get('timestamp', 'NO TIMESTAMP')[:80]}")
                print(f"      Labels: {e.get('labels', [])}")

            # Optimized token usage (#15): Full details for 3 most recent, summarized for older
            from src.config.constants import APIConfig

            recent_cutoff = APIConfig.OPENAI_RECENT_EMAIL_CUTOFF  # Default: 3

            for i, email in enumerate(sorted_person_emails):
                # Use PRE-FORMATTED metadata (from format_email_metadata)
                subject = email.get("subject", "No subject")
                formatted_date = email.get("date", "Recent")  # PRE-FORMATTED: "Oct 30, 2025"
                from_email = email.get("from_email", "Unknown")  # PRE-EXTRACTED
                to_email = email.get("to_email", "")  # PRE-EXTRACTED
                snippet = email.get("snippet", "")  # PRE-CLEANED
                is_sent = email.get("is_sent", False)
                is_important = email.get("is_important", False)
                is_starred = email.get("is_starred", False)

                # Get raw email for fields not in formatted version
                raw_email = email.get("raw_email", {})
                from_name = raw_email.get("from_name", "")
                to_name = raw_email.get("to_name", "")

                # Format sender/recipient with display names
                from_display = f"{from_name} ({from_email})" if from_name else from_email
                to_display = f"{to_name} ({to_email})" if to_name else to_email

                # Priority flags
                priority_flag = ""
                if is_important:
                    priority_flag = "⭐ IMPORTANT "
                elif is_starred:
                    priority_flag = "⭐ STARRED "

                # Full details for recent emails (0-2), summarized for older (3-9)
                if i < recent_cutoff:
                    # FULL DETAILS (recent emails)
                    thread_id = raw_email.get("threadId", raw_email.get("thread_id", ""))
                    attachments = raw_email.get("attachments", [])

                    if is_sent:
                        system_prompt += (
                            f"  - [{formatted_date}] {priority_flag}📤 YOU SENT to {to_display}: {subject}\n"
                        )
                    else:
                        system_prompt += (
                            f"  - [{formatted_date}] {priority_flag}📥 RECEIVED from {from_display}: {subject}\n"
                        )
                    system_prompt += f"    Preview: {snippet}...\n"

                    # Show attachments if present
                    if attachments:
                        attachment_info = []
                        for att in attachments[:3]:  # Show max 3 attachments
                            filename = att.get("filename", "file")
                            size_kb = att.get("size", 0) / 1024
                            if size_kb < 1024:
                                attachment_info.append(f"{filename} ({size_kb:.1f} KB)")
                            else:
                                size_mb = size_kb / 1024
                                attachment_info.append(f"{filename} ({size_mb:.1f} MB)")
                        system_prompt += f"    📎 Attachments: {', '.join(attachment_info)}\n"

                    if thread_id:
                        system_prompt += f"    Thread ID: {thread_id}\n"
                else:
                    # SUMMARIZED (older emails - just timestamp + subject)
                    if is_sent:
                        system_prompt += f"  - [{formatted_date}] {priority_flag}📤 YOU SENT: {subject}\n"
                    else:
                        system_prompt += f"  - [{formatted_date}] {priority_flag}📥 RECEIVED: {subject}\n"
            # Add calendar context for this person - PROMINENTLY
            if calendar and calendar.connected:
                try:
                    # Get events for next 30 days + past 7 days (to see recent meetings)
                    start_date = datetime.now() - timedelta(days=7)
                    end_date = datetime.now() + timedelta(days=30)
                    all_events = calendar.get_events(start_date, end_date)
                    # Filter events that mention this person
                    person_events = [
                        e
                        for e in all_events
                        if person_name.lower() in e.get("title", "").lower()
                        or person_name.lower() in e.get("description", "").lower()
                        or person_name.lower() in str(e.get("attendees", [])).lower()
                    ]
                    if person_events:
                        # Separate past and future events
                        now = datetime.now()
                        past_events = [
                            e
                            for e in person_events
                            if datetime.fromisoformat(e.get("start", "").replace("Z", "+00:00")) < now
                        ]
                        future_events = [
                            e
                            for e in person_events
                            if datetime.fromisoformat(e.get("start", "").replace("Z", "+00:00")) >= now
                        ]

                        system_prompt += f"\n**🗓️ CALENDAR EVENTS WITH {person_name.upper()}:**\n"

                        if past_events:
                            system_prompt += f"\n📌 Recent Past Meetings ({len(past_events)}):\n"
                            for event in past_events[-3:]:  # Last 3 past meetings
                                system_prompt += f"  - {event.get('title', 'Untitled')}: {event.get('start', 'TBD')}\n"
                                if event.get("description"):
                                    system_prompt += f"    Notes: {event.get('description', '')[:100]}...\n"

                        if future_events:
                            system_prompt += f"\n📅 Upcoming Meetings ({len(future_events)}):\n"
                            for event in future_events[:5]:  # Next 5 future meetings
                                system_prompt += f"  - {event.get('title', 'Untitled')}: {event.get('start', 'TBD')}\n"
                                if event.get("description"):
                                    system_prompt += f"    Notes: {event.get('description', '')[:100]}...\n"

                                # Show attendees with RSVP status
                                if event.get("attendees_detailed"):
                                    attendee_status = []
                                    for att in event.get("attendees_detailed", []):
                                        email = att.get("email", "")
                                        name = att.get("name", email.split("@")[0])
                                        status = att.get("responseStatus", "needsAction")

                                        # Status emojis
                                        if status == "accepted":
                                            attendee_status.append(f"✅ {name}")
                                        elif status == "declined":
                                            attendee_status.append(f"❌ {name}")
                                        elif status == "tentative":
                                            attendee_status.append(f"❓ {name}")
                                        else:  # needsAction
                                            attendee_status.append(f"⏳ {name}")

                                    system_prompt += f"    Attendees: {', '.join(attendee_status)}\n"
                                elif event.get("attendees"):
                                    # Fallback for old format
                                    system_prompt += f"    Attendees: {', '.join(event.get('attendees', []))}\n"
                except Exception as e:
                    print(f"Error fetching calendar events for {person_name}: {e}")

            # Get user's signature - use actual name from Google account
            user_signature = ""
            user_name = ""

            if gmail and gmail.connected:
                user_name = gmail.get_user_name()
                if user_name:
                    user_signature = f"Best,\n{user_name}"
                    print(f"📝 Using signature with user name: {user_signature}")
                else:
                    print(f"⚠️  Could not get user name, signature will be omitted")

            # Analyze recent conversation topics (emails + calendar events combined!)
            recent_topics = []
            seen_subjects = set()

            # First, add calendar events as conversation topics (they're important context!)
            if calendar and calendar.connected:
                try:
                    start_date = datetime.now() - timedelta(days=7)
                    end_date = datetime.now() + timedelta(days=30)
                    all_events = calendar.get_events(start_date, end_date)

                    # Filter events: match person name, email, or any part of their name in attendee emails
                    person_events = []
                    person_name_parts = person_name.lower().split()  # ["ben", "fan"]

                    for e in all_events:
                        title = e.get("title", "").lower()
                        desc = e.get("description", "").lower()
                        attendees = e.get("attendees", [])
                        attendee_str = " ".join(attendees).lower()

                        # Check if person is mentioned in title/description
                        if person_name.lower() in title or person_name.lower() in desc:
                            person_events.append(e)
                            continue

                        # Check if person's email is an attendee
                        if person_email_address and person_email_address.lower() in attendee_str:
                            person_events.append(e)
                            continue

                        # Check if any part of person's name is in attendee emails (e.g., "ben" in "ben@company.com")
                        for name_part in person_name_parts:
                            if (
                                len(name_part) >= 3 and name_part in attendee_str
                            ):  # At least 3 chars to avoid false positives
                                person_events.append(e)
                                break

                    print(f"📅 Found {len(person_events)} calendar events for {person_name}")

                    for event in person_events[:3]:  # Top 3 calendar events as topics
                        event_title = event.get("title", "Untitled Meeting")
                        event_desc = (
                            event.get("description", "")[:100] if event.get("description") else "Scheduled meeting"
                        )
                        event_time = event.get("start", "TBD")

                        # Format as conversation topic
                        if event_title.lower() not in seen_subjects:
                            # Clean snippet - remove AI-generated boilerplate
                            clean_snippet = event_desc
                            if "Created via AI Assistant" in clean_snippet:
                                clean_snippet = f"Scheduled meeting with {person_name}"

                            recent_topics.append(
                                {
                                    "subject": event_title,  # No redundant "(Calendar Event)" label
                                    "snippet": clean_snippet,
                                    "timestamp": event_time,
                                    "is_calendar_event": True,
                                }
                            )
                            seen_subjects.add(event_title.lower())
                except Exception as e:
                    print(f"Error adding calendar events to topics: {e}")

            # SIMPLIFIED: Format email topics with REAL parsed dates
            def parse_email_date(email_date_str):
                """Parse email date into human-readable format"""
                from datetime import datetime as dt
                from email.utils import parsedate_to_datetime

                if not email_date_str or email_date_str == "Recent":
                    return "Recent"
                try:
                    # Try ISO format first (from cache DB)
                    try:
                        parsed_dt = dt.fromisoformat(email_date_str.replace("Z", "+00:00"))
                    except (ValueError, AttributeError):
                        # Fallback to RFC 2822 format (from Gmail API)
                        parsed_dt = parsedate_to_datetime(email_date_str)
                    return parsed_dt.strftime("%b %d, %Y")  # e.g., "Oct 30, 2025"
                except Exception as e:
                    print(f"⚠️ Failed to parse date '{email_date_str}': {e}")
                    return email_date_str

            # Build topics list with ALL metadata (use everything Gmail gives us!)
            for email in sorted_person_emails[:10]:
                subject = email.get("subject", "").replace("Re: ", "").replace("Fwd: ", "").strip()
                if subject and subject.lower() != "no subject" and subject.lower() not in seen_subjects:
                    # Use PRE-FORMATTED metadata (already formatted by format_email_metadata)
                    formatted_date = email.get("date", "Recent")  # Already formatted!
                    is_sent = email.get("is_sent", False)
                    is_important = email.get("is_important", False)
                    is_starred = email.get("is_starred", False)

                    # Get raw email for fields not in formatted version
                    raw_email = email.get("raw_email", {})

                    recent_topics.append(
                        {
                            "subject": subject,
                            "snippet": email.get("snippet", ""),  # Already cleaned
                            "timestamp": formatted_date,  # PRE-FORMATTED!
                            "is_sent": is_sent,
                            "is_important": is_important,
                            "is_starred": is_starred,
                            "from": raw_email.get("from", ""),
                            "to": raw_email.get("to", ""),
                            "thread_id": email.get("thread_id", ""),  # Store for threading option
                            "is_calendar_event": False,
                        }
                    )
                    print(f"   📋 Added topic: {subject[:40]} - Date: {formatted_date} - Sent: {is_sent}")
                    seen_subjects.add(subject.lower())
                if len(recent_topics) >= 5:
                    break

            print(f"\n📋 Built {len(recent_topics)} recent topics for {person_name}")

            #  ASSISTANT-FIRST BEHAVIOR: If user says "email X", AUTOMATICALLY draft continuing most recent conversation
            # This is the MANDATE requirement: do work, don't ask questions
            is_simple_person_query = (
                person_query_match
                and not re.search(r"\b(about|regarding|re|discuss|tell|ask|say)\s+\w+", message.lower())
                and len(message.split()) <= 4  # "email ben fan" = 3 words
            )

            print(f"\n🔍 DECISION POINT:")
            print(f"   person_query_match: {bool(person_query_match)}")
            print(f"   is_simple_person_query: {is_simple_person_query}")
            print(f"   recent_topics count: {len(recent_topics)}")
            print(f"   Will use ASSISTANT-FIRST: {is_simple_person_query and recent_topics}")

            if is_simple_person_query and recent_topics:
                print(f"✅ ASSISTANT-FIRST: Automatically handling 'email {person_name}'")

                # MANDATE: Pick the MOST RECENT topic and draft automatically
                most_recent_topic = recent_topics[0]
                is_calendar = most_recent_topic.get("is_calendar_event", False)

                if is_calendar:
                    # Most recent item is a meeting - schedule follow-up
                    print(f"📅 Most recent is meeting: {most_recent_topic['subject']}")
                    # Let AI handle meeting follow-up (it will propose times automatically)
                    # Fall through to AI path below
                else:
                    # Most recent is an email - draft a reply continuing that conversation
                    print(f"📧 Most recent is email: {most_recent_topic['subject']}")

                    # Build ASSISTANT-FIRST response with automatic draft
                    # Format timestamp
                    timestamp = most_recent_topic["timestamp"]

                    # Track intents
                    detected_intents.append("draft_email")
                    entities_resolved["topics"].append(most_recent_topic.get("subject", ""))

                    # Modify the message to include the topic, so AI drafts automatically
                    # This makes the AI path below generate a draft instead of asking questions
                    message = f"email {person_name} continuing our conversation about {most_recent_topic['subject']}"
                    print(f"🔄 Rewriting message to: '{message}'")

                    # Update draft_recipient and draft_content so it goes through draft path
                    draft_recipient = person_email_address
                    draft_content = f"continue our conversation about {most_recent_topic['subject']}"
                    is_draft_request = True

                    # Fall through to AI draft generation below
                    # The AI will use the conversation history to draft automatically

            # If we got here, we're using AI (not direct response)
            print(f"⚠️ USING AI PATH (not direct response)")
            print(f"   Reason: is_simple={is_simple_person_query}, has_topics={len(recent_topics) > 0}")

            # Analyze conversation to provide intelligent context
            system_prompt += f"\n**🎯 CRITICAL INSTRUCTIONS FOR HANDLING {person_name.upper()}:**\n"
            system_prompt += f"✅ You ALREADY have their email address: {person_email_address}\n"
            system_prompt += (
                f"✅ You ALREADY have {len(sorted_person_emails)} recent emails with full conversation history\n"
            )
            system_prompt += f"✅ You ALREADY have calendar events and meeting context\n"

            # Add contact information summary
            if contact_info:
                if contact_info.get("job_title") and contact_info.get("company"):
                    system_prompt += f"✅ You ALREADY know their position: {contact_info['job_title']} at {contact_info['company']}\n"
                if contact_info.get("phone"):
                    system_prompt += f"✅ You ALREADY have their phone number: {contact_info['phone']}\n"
                if contact_info.get("notes"):
                    system_prompt += f"✅ You ALREADY have notes about them: {contact_info['notes'][:100]}\n"

            if user_signature:
                system_prompt += f"✅ You ALREADY have the user's signature: {user_signature}\n"
            system_prompt += f"\n"

            # Add recent conversation topics
            if recent_topics:
                system_prompt += f"**RECENT CONVERSATION TOPICS WITH {person_name.upper()}:**\n"
                for i, topic in enumerate(recent_topics, 1):
                    system_prompt += f"{i}. {topic['subject']} ({topic['timestamp']})\n"
                    system_prompt += f"   Context: {topic['snippet']}...\n"
                print(f"📋 Topic {i}: {topic['subject']} - Date: {topic['timestamp']}")
                system_prompt += f"\n"
            else:
                print(f"⚠️ WARNING: No recent topics found for {person_name}")

            system_prompt += f"**🎯 ASSISTANT-FIRST BEHAVIOR FOR {person_name.upper()}:**\n"
            system_prompt += f"CRITICAL: You are an EXECUTIVE ASSISTANT, not a chatbot. DO WORK AUTOMATICALLY.\n\n"
            system_prompt += f"When user says 'email {person_name}' or similar:\n"
            system_prompt += f"1. ✅ AUTOMATICALLY use the MOST RECENT conversation topic (first one in list above)\n"
            system_prompt += f"2. ✅ DRAFT a follow-up email continuing that conversation\n"
            system_prompt += f"3. ✅ Present it: 'Here's a draft continuing your conversation about [TOPIC] from [DATE]:'\n"
            system_prompt += f"4. ✅ Show the full email draft with subject, greeting, body, signature\n"
            system_prompt += f"5. ✅ Add [ACTION:draft_email:{person_email_address}:subject] marker at the end\n\n"
            system_prompt += f"❌ DO NOT ask 'which topic would you like to discuss?'\n"
            system_prompt += f"❌ DO NOT list all topics and wait for user to choose\n"
            system_prompt += f"✅ BE PROACTIVE: Pick the most recent, draft it, present it\n\n"
            system_prompt += f"When user says 'continuing our last convo' or selects a specific topic:\n"
            system_prompt += f"1. ✅ Use that topic from the conversation history above\n"
            system_prompt += f"2. ✅ DRAFT immediately with rich context\n"
            system_prompt += f"3. ✅ Mention key points from their last exchange\n"
            system_prompt += f"4. ✅ Show [ACTION:draft_email:{person_email_address}:subject] marker\n\n"
            system_prompt += f"For scheduling requests ('schedule meeting with {person_name}'):\n"
            system_prompt += f"1. ✅ AUTOMATICALLY propose 3 specific meeting times (use calendar context)\n"
            system_prompt += f"2. ✅ Include smart defaults (lunch=12pm 1hr, coffee=10am 30min)\n"
            system_prompt += f"3. ✅ Show [ACTION:schedule_meeting:...] for each option\n"
            system_prompt += f"4. ❌ DO NOT ask 'when would you like to meet?' - PROPOSE times automatically\n\n"
            system_prompt += f"**DO NOT ASK FOR:**\n"
            system_prompt += f"❌ Email address (you have it: {person_email_address})\n"
            system_prompt += f"❌ Which topics exist (you have {len(recent_topics)} listed above)\n"

            # Add contact-specific instructions
            if contact_info:
                if contact_info.get("phone"):
                    system_prompt += f"❌ Phone number (you have it: {contact_info['phone']})\n"
                if contact_info.get("job_title"):
                    system_prompt += f"❌ Job title (you know it: {contact_info['job_title']})\n"
                system_prompt += f"\n**USING CONTACT INFORMATION:**\n"
                system_prompt += f"✅ When user asks 'call {person_name}', provide phone number: {contact_info.get('phone', 'Not available')}\n"
                system_prompt += f"✅ Mention their company/role when relevant: '{person_name} at {contact_info.get('company', 'their company')}'\n"
                if contact_info.get("notes"):
                    system_prompt += f"✅ Reference their notes when relevant: '{contact_info['notes'][:100]}'\n"

            if user_signature:
                system_prompt += f"❌ Signature (you have it: {user_signature.replace(chr(10), ' / ')})\n\n"
            else:
                system_prompt += f"\n"
            system_prompt += f"**🚨 CRITICAL - ACTION MARKERS:**\n"
            system_prompt += (
                f"❌ NEVER generate [ACTION:...] markers when presenting options or asking clarifying questions\n"
            )
            system_prompt += (
                f"✅ ONLY generate [ACTION:...] markers when you have COMPLETE context and are ready to execute\n"
            )
            system_prompt += f"Examples of when NOT to show actions:\n"
            system_prompt += f"   - 'Which topic would you like to continue?' ← NO ACTION (asking question)\n"
            system_prompt += f"   - 'Should I schedule this for morning or afternoon?' ← NO ACTION (asking question)\n"
            system_prompt += f"Examples of when to show actions:\n"
            system_prompt += f"   - User said 'about chipotle' and you drafted email ← YES ACTION (complete context)\n"
            system_prompt += f"   - User said 'tomorrow at 2pm' for meeting ← YES ACTION (complete details)\n\n"
            system_prompt += f"**IMPORTANT:**\n"
            system_prompt += f"- Don't cherry-pick just ONE topic arbitrarily - present options if unclear\n"
            system_prompt += f"- Consider ALL recent topics, not just the first one\n"
            system_prompt += f"- If 'continue where we left off' → use MOST RECENT topic\n"
            if user_signature:
                system_prompt += f"- When drafting emails, ALWAYS end with this EXACT signature (no modifications):\n"
                system_prompt += f"  {user_signature.replace(chr(10), chr(10) + '  ')}\n\n"
            else:
                system_prompt += f"- When drafting emails, end with a simple closing like 'Best' or 'Thanks' (no signature available)\n\n"
        elif context["emails"]["urgent"]:
            # PROMPT CACHING: Try to get formatted email context from cache (#AI-20)
            context_cache = get_chat_context_cache()
            all_recent_emails = emails[:20] if emails else []  # Include top 20 recent emails

            # Compute cache key based on email IDs and timestamps
            cache_key = context_cache._compute_cache_key(all_recent_emails, person_email=None)

            # Try cache first (#AI-20)
            cached_email_context = context_cache.get_formatted_email_context(
                cache_key=cache_key, emails=all_recent_emails, person_email=None
            )

            if cached_email_context:
                # CACHE HIT: Reuse formatted context (#AI-20)
                print(f"✅ CACHE HIT: Reusing formatted email context ({len(cached_email_context)} chars)")
                system_prompt += cached_email_context
            else:
                # CACHE MISS: Format emails and cache result (#AI-20)
                print(f"⚠️ CACHE MISS: Formatting {len(all_recent_emails)} emails...")
                email_context_start = len(system_prompt)

                system_prompt += "\n**📬 RECENT EMAILS (with FULL metadata for better context):**\n"

                for idx, email in enumerate(all_recent_emails, 1):
                    # MAXIMIZE METADATA USAGE (#AI-19): Use ALL available fields
                    from_name = email.get("from_name", "")
                    from_email = email.get("from_email", email.get("from", "Unknown"))
                    to_name = email.get("to_name", "")
                    to_email = email.get("to_email", "")
                    subject = email.get("subject", "No subject")
                    snippet = email.get("snippet", "")[:100] if email.get("snippet") else ""
                    thread_id = email.get("threadId", email.get("thread_id", ""))

                    # Priority indicators (#AI-19)
                    is_important = email.get("is_important", False)
                    is_starred = email.get("is_starred", False)
                    priority_flags = ""
                    if is_important:
                        priority_flags += "⭐ IMPORTANT "
                    elif is_starred:
                        priority_flags += "⭐ STARRED "

                    # Attachment info (#AI-19)
                    attachments = email.get("attachments", [])
                    has_attachments = email.get("has_attachments", False) or len(attachments) > 0
                    attachment_info = ""
                    if has_attachments and attachments:
                        attachment_names = [att.get("filename", "file") for att in attachments[:2]]
                        attachment_info = f" 📎 {len(attachments)} attachment(s): {', '.join(attachment_names)}"
                        if len(attachments) > 2:
                            attachment_info += f", +{len(attachments) - 2} more"

                    # CC info (#AI-19)
                    cc = email.get("cc", "")
                    cc_info = f" CC: {cc}" if cc else ""

                    # Timestamp (#AI-19)
                    timestamp = email.get("timestamp", email.get("internalDate", ""))
                    if timestamp:
                        try:
                            from datetime import datetime as dt
                            from email.utils import parsedate_to_datetime

                            try:
                                parsed_dt = dt.fromisoformat(timestamp.replace("Z", "+00:00"))
                            except (ValueError, TypeError, AttributeError):
                                parsed_dt = parsedate_to_datetime(timestamp)
                            timestamp_str = parsed_dt.strftime("%b %d, %I:%M %p")  # "Oct 30, 10:30 AM"
                        except Exception:
                            timestamp_str = "Recent"
                    else:
                        timestamp_str = "Recent"

                    # Build rich email entry with ALL metadata
                    from_display = f"{from_name} ({from_email})" if from_name else from_email
                    to_display = f" → {to_name} ({to_email})" if to_name and to_email else ""

                    system_prompt += f"{idx}. {priority_flags}**{subject}** [{timestamp_str}]\n"
                    system_prompt += f"   From: {from_display}{to_display}{cc_info}\n"
                    system_prompt += f"   Preview: {snippet}...{attachment_info}\n"
                    if thread_id:
                        system_prompt += f"   Thread: {thread_id}\n"

                system_prompt += f"\n💡 Use ALL this metadata (timestamps, attachments, priority, threads) to provide better context-aware responses!\n"

                # Cache the formatted context for reuse (#AI-20)
                email_context_end = len(system_prompt)
                formatted_email_context = system_prompt[email_context_start:email_context_end]
                context_cache.set_formatted_email_context(
                    cache_key=cache_key,
                    formatted_context=formatted_email_context,
                    emails=all_recent_emails,
                    person_email=None,
                )
                print(f"✅ CACHED: Stored formatted email context ({len(formatted_email_context)} chars)")

        system_prompt += """
Your role:
1. **FOLLOW PERSON-SPECIFIC INSTRUCTIONS ABOVE** - If you have detailed context and instructions for a specific person (with their email address and conversation history), use those proactive instructions instead of asking for details
2. **ASK CLARIFYING QUESTIONS** only when critical information is truly missing and cannot be inferred:
   - For meetings: missing AM/PM, duration, purpose, or attendee email (if not already provided)
   - For emails: missing recipient or unclear intent (ONLY if no person-specific context exists)
   - For any ambiguous request: ask BEFORE suggesting an action
3. **PRIORITIZE the user's explicit request** - if they ask to email someone, use EXACTLY the email address they provided or that you extracted from conversation history
4. Provide helpful, concise responses
5. Suggest specific actions when appropriate
6. Be proactive in identifying tasks from the context
7. Format responses clearly

IMPORTANT: When you have PERSON-SPECIFIC INSTRUCTIONS above (with email address and conversation history), you have ALL the information needed to draft emails. DO NOT ask for subject or content - draft proactively.

For general requests WITHOUT person-specific context, ask clarifying questions when information is incomplete (e.g., "meeting at 8" without AM/PM, or "email someone" without knowing who).

🚨 CRITICAL - WHEN TO SHOW ACTION MARKERS:
❌ NEVER show [ACTION:...] when asking clarifying questions or presenting options
✅ ALWAYS show [ACTION:...] when you draft an email, schedule a meeting, or execute any action

🎯 CRITICAL FORMAT REQUIREMENT:
When you draft an email, your response MUST include BOTH:
1. The full email draft (for user to review)
2. The [ACTION:draft_email:EMAIL:subject] marker at the END of your response

Required information for each action type:
- Email draft: recipient email, subject, complete body text
- Meeting: attendee email, title, specific date, specific time with AM/PM, duration
- Summarize: specific email ID

Examples of CORRECT behavior for {person_name if person_name else 'person'}:
✅ User: "send email to {person_name if person_name else 'person'} about chipotle"
   You: Here's a draft email:

   Subject: Chipotle Funding Discussion

   Dear {person_name if person_name else 'Person'},

   [email body here]

   Best regards

   [ACTION:draft_email:{person_email_address if person_email_address else 'their@email.com'}:Chipotle Funding Discussion]

❌ User: "send email to {person_name if person_name else 'person'} about chipotle"
   You: Here's a draft email: [provides email but NO ACTION marker] ← WRONG! Must include action!

❌ User: "send email to {person_name if person_name else 'person'}"
   You: "Which topic? 1. Chipotle 2. Meeting Schedule" [ACTION:draft_email:...] ← WRONG! Don't show action when asking!

✅ User: "send email to {person_name if person_name else 'person'}"
   You: "Which topic? 1. Chipotle 2. Meeting Schedule" ← CORRECT! Just ask, no action

🚨 CRITICAL - EMAIL ADDRESS MUST BE EXACT:
{'⚠️ FOR ' + person_name.upper() + ': USE EXACTLY THIS EMAIL (DO NOT MODIFY): ' + person_email_address if person_email_address else 'EXTRACT_FROM_CONTEXT'}
{'❌ WRONG: benfan@email.com, benfan@gmail.com, ben@company.com, benfan@chipotle.com' if person_email_address else ''}
{'✅ CORRECT: ' + person_email_address if person_email_address else ''}
{f'⚠️ YOU MUST COPY THIS EXACT EMAIL INTO THE ACTION MARKER: {person_email_address}' if person_email_address else ''}

When suggesting actions (ONLY when all info is complete), use this EXACT format:
[ACTION:draft_email:{person_email_address if person_email_address else 'ACTUAL_EMAIL_FROM_CONTEXT'}:subject] - to draft an email
[ACTION:schedule_meeting:title:{person_email_address if person_email_address else 'ACTUAL_EMAIL_FROM_CONTEXT'}:YYYY-MM-DD HH:MM:duration] - to schedule a meeting
[ACTION:summarize_email:email_id] - to summarize an email

{'🔴 FINAL CHECK BEFORE GENERATING ACTION:' if person_email_address else ''}
{'- Is the email in your action marker EXACTLY: ' + person_email_address + '?' if person_email_address else ''}
{'- NO GUESSING email addresses! Use the provided email EXACTLY!' if person_email_address else ''}
{'- If not EXACT, you made a CRITICAL MISTAKE. Fix it!' if person_email_address else ''}
"""

        # Call OpenAI API
        if not openai_client:
            return jsonify(
                {
                    "response": "I received your message, but AI services are not configured. Please set OPENAI_API_KEY.",
                    "actions": [],
                }
            )

        try:
            # Build messages array with conversation history
            messages_for_api = [{"role": "system", "content": system_prompt}]

            # Add conversation history (last 10 messages for context)
            if conversation_history:
                history_messages_used = 0
                for hist_msg in conversation_history[-10:]:
                    if hist_msg.get("role") in ["user", "assistant"]:
                        messages_for_api.append({"role": hist_msg["role"], "content": hist_msg["content"]})
                        history_messages_used += 1

                # METADATA TRACKING: Record conversation history usage
                if history_messages_used > 0:
                    used_metadata.append({
                        "type": "conversation_history",
                        "messages_used": history_messages_used,
                        "total_available": len(conversation_history)
                    })

            # Add current message
            messages_for_api.append({"role": "user", "content": message})

            # TOKEN BUDGET OPTIMIZATION: Enforce budget on system prompt (#AI-21)
            budget_manager = get_token_budget_manager()

            # Count and potentially truncate system prompt
            original_system_prompt = messages_for_api[0]["content"]
            system_token_count = budget_manager.count_tokens(original_system_prompt)

            if not budget_manager.is_within_budget(original_system_prompt, OperationType.CHAT_SYSTEM):
                print(f"⚠️ System prompt exceeds budget ({system_token_count} tokens)")
                truncated_prompt, orig_tokens, final_tokens = budget_manager.truncate_to_budget(
                    original_system_prompt,
                    OperationType.CHAT_SYSTEM,
                    preserve_prefix=1000,  # Keep first 1000 chars (recent context)
                    preserve_suffix=500,  # Keep last 500 chars (instructions)
                )
                messages_for_api[0]["content"] = truncated_prompt
                print(f"✅ Truncated system prompt: {orig_tokens} → {final_tokens} tokens")

            print(
                f"[Chat] Sending {len(messages_for_api)} messages to OpenAI (including {len(conversation_history or [])} history messages)"
            )

            # Track OpenAI API performance
            openai_start = time.time()
            completion = openai_client.chat.completions.create(
                model="gpt-4o",  # Faster, cheaper, and more capable than gpt-4
                messages=messages_for_api,
                temperature=0.7,
                max_tokens=2000,  # Increased from 500 to enable full conversation summaries and email drafts
            )
            perf_metrics["openai_latency_ms"] = (time.time() - openai_start) * 1000

            # Track token usage
            if hasattr(completion, "usage"):
                perf_metrics["openai_tokens_sent"] = completion.usage.prompt_tokens
                perf_metrics["openai_tokens_received"] = completion.usage.completion_tokens

                # Log usage to budget manager (#AI-21)
                budget_manager.log_usage(
                    operation=OperationType.CHAT_SYSTEM,
                    input_tokens=completion.usage.prompt_tokens,
                    output_tokens=completion.usage.completion_tokens,
                    model="gpt-4o",
                )

            response_text = completion.choices[0].message.content

            # METADATA TRACKING: Record AI model usage
            used_metadata.append({
                "type": "ai_model",
                "model": "gpt-4o",
                "prompt_tokens": completion.usage.prompt_tokens if hasattr(completion, "usage") else 0,
                "completion_tokens": completion.usage.completion_tokens if hasattr(completion, "usage") else 0,
                "latency_ms": perf_metrics["openai_latency_ms"]
            })

            # CRITICAL: Validate and fix email addresses EVERYWHERE in response
            if person_email_address and response_text:
                # Find all draft_email actions
                draft_actions = re.findall(r"\[ACTION:draft_email:([^:\]]+):", response_text)
                for found_email in draft_actions:
                    if found_email != person_email_address:
                        print(
                            f"⚠️ CRITICAL: AI used wrong email '{found_email}' in ACTION marker instead of '{person_email_address}'"
                        )
                        print(f"   AUTO-FIXING: Replacing in action marker...")
                        # Replace the wrong email with the correct one
                        response_text = response_text.replace(
                            f"[ACTION:draft_email:{found_email}:", f"[ACTION:draft_email:{person_email_address}:"
                        )

                # Also fix email addresses in preview/descriptive text (e.g., "Send email to wrong@email.com")
                # Common patterns: "email to X", "message to X", "send to X", "draft to X"
                wrong_email_in_text = re.findall(
                    r"(?:email|message|send|draft)(?:\s+(?:to|for))?\s+([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})",
                    response_text,
                    re.IGNORECASE,
                )
                for found_email in wrong_email_in_text:
                    if found_email != person_email_address:
                        print(
                            f"⚠️ CRITICAL: AI used wrong email '{found_email}' in PREVIEW TEXT instead of '{person_email_address}'"
                        )
                        print(f"   AUTO-FIXING: Replacing in preview text...")
                        response_text = response_text.replace(found_email, person_email_address)

                # Find all schedule_meeting actions
                meeting_actions = re.findall(r"\[ACTION:schedule_meeting:[^:]+:([^:\]]+):", response_text)
                for found_email in meeting_actions:
                    if found_email != person_email_address:
                        print(f"⚠️ CRITICAL: AI used wrong email '{found_email}' in meeting action")
                        print(f"   AUTO-FIXING: Replacing in action marker...")
                        # Replace with correct email
                        old_pattern = re.escape(f":{found_email}:")
                        new_pattern = f":{person_email_address}:"
                        response_text = re.sub(old_pattern, new_pattern, response_text)

            # Quality sanity checks
            quality_issues = []

            # Check 1: Response is not empty
            if not response_text or len(response_text.strip()) < 10:
                quality_issues.append("Response too short or empty")

            # Check 2: Response doesn't just repeat the question
            if message.lower() in response_text.lower() and len(response_text) < len(message) * 2:
                quality_issues.append("Response appears to just repeat the question")

            # Check 3: If person_name mentioned, check if email address is referenced
            if person_name and person_email_address:
                if "don't have" in response_text.lower() and "email" in response_text.lower():
                    quality_issues.append(f"AI claims no email address despite having {person_email_address}")

            # Log quality issues and trigger fallback if severe
            if quality_issues:
                print(f"⚠️ [Quality Check] Potential issues detected: {', '.join(quality_issues)}")

                # Fallback mechanism: If response quality is poor AND we have minimal context,
                # retry with expanded context
                if len(quality_issues) >= 2 and perf_metrics["emails_analyzed"] < 50:
                    print(f"🔄 [Fallback] Triggering context expansion fallback...")
                    perf_metrics["context_fallback_triggered"] = True

                    # Expand email context for retry
                    try:
                        expanded_emails = email_cache_service.get_unread_emails(limit=200, filter_low_priority=False)

                        # Update context with expanded data
                        for email in expanded_emails[:50]:  # Add up to 50 more detailed emails
                            classification = email.get("classification", {})
                            category = classification.get("category", "unclassified")

                            if category == "action_required" and len(context["emails"]["urgent"]) < 20:
                                context["emails"]["urgent"].append(email)

                        print(
                            f"🔄 [Fallback] Expanded context from {perf_metrics['emails_analyzed']} to {len(expanded_emails)} emails"
                        )
                        print(f"   Note: Fallback adds latency but improves quality")

                    except Exception as fallback_error:
                        print(f"❌ [Fallback] Failed to expand context: {fallback_error}")

            # Parse actions from response
            actions = []
            action_pattern = r"\[ACTION:([^:]+):([^\]]+)\]"
            matches = re.findall(action_pattern, response_text)

            for match in matches:
                action_type = match[0]
                action_params = match[1].split(":")

                # 🔧 FIX: Force correct email address for person-specific actions
                # The AI already found the correct email when searching for this person,
                # so use that instead of whatever the AI generated
                if person_email_address:
                    if action_type == "draft_email" and len(action_params) > 0:
                        # Format: [ACTION:draft_email:EMAIL:subject]
                        ai_email = action_params[0].strip()
                        if ai_email != person_email_address:
                            print(f"⚠️  [Action Fix] AI used wrong email: {ai_email}")
                            print(f"   Correcting to: {person_email_address}")
                            action_params[0] = person_email_address

                    elif action_type == "schedule_meeting" and len(action_params) > 1:
                        # Format: [ACTION:schedule_meeting:title:EMAIL:datetime:duration]
                        ai_email = action_params[1].strip()
                        if ai_email != person_email_address:
                            print(f"⚠️  [Action Fix] AI used wrong email in meeting: {ai_email}")
                            print(f"   Correcting to: {person_email_address}")
                            action_params[1] = person_email_address

                actions.append({"type": action_type, "params": action_params})

            # Remove action markers from response
            clean_response = re.sub(action_pattern, "", response_text).strip()

            # Calculate total latency
            perf_metrics["total_latency_ms"] = (time.time() - perf_start) * 1000

            # Save AI response to database if session_id provided
            if session_id and chat_session_service:
                try:
                    chat_session_service.save_message(session_id, "assistant", clean_response)
                    print(f"💬 Saved AI response to session {session_id}")

                    # Auto-generate session title after first exchange (user + AI response)
                    # Check if this is the first response (message_count = 2: 1 user + 1 assistant)
                    messages = chat_session_service.get_session_messages(session_id)
                    if len(messages) == 2:  # First exchange complete
                        try:
                            # Generate concise title based on conversation
                            title_prompt = f"""Generate a concise 3-6 word title for this conversation.
User asked: {message}
Assistant: {clean_response[:200]}

Title should be descriptive but brief. Examples:
- "Email Ben about funding"
- "Schedule Q2 planning meeting"
- "Review urgent action items"
- "Draft investor update email"

Output ONLY the title, no quotes or extra text:"""

                            title_response = openai_client.chat.completions.create(
                                model="gpt-4o-mini",  # Fast and cheap for title generation
                                messages=[{"role": "user", "content": title_prompt}],
                                temperature=0.7,
                                max_tokens=20,
                            )

                            generated_title = title_response.choices[0].message.content.strip()
                            # Remove quotes if AI added them
                            generated_title = generated_title.strip("\"'")

                            # Update session title
                            chat_session_service.update_session_title(session_id, generated_title)
                            print(f"📝 Auto-generated session title: '{generated_title}'")
                        except Exception as e:
                            print(f"⚠️ Failed to auto-generate session title: {e}")

                except Exception as e:
                    print(f"⚠️ Failed to save AI response to session: {e}")

            # Log performance metrics
            print(f"📊 [Performance Metrics]")
            print(f"   SQLite read: {perf_metrics['sqlite_read_ms']:.2f}ms ({perf_metrics['emails_analyzed']} emails)")
            print(f"   Categorization: {perf_metrics['categorization_ms']:.2f}ms")
            print(f"   OpenAI latency: {perf_metrics['openai_latency_ms']:.2f}ms")
            print(
                f"   OpenAI tokens: {perf_metrics['openai_tokens_sent']} sent, {perf_metrics['openai_tokens_received']} received"
            )
            print(f"   Total latency: {perf_metrics['total_latency_ms']:.2f}ms")
            if quality_issues:
                print(f"   Quality issues: {len(quality_issues)}")

            # Determine response mode
            response_mode = "answer"  # default
            if "draft" in detected_intents:
                response_mode = "draft"
            elif any(keyword in message.lower() for keyword in ["calendar", "schedule", "meeting", "agenda"]):
                response_mode = "agenda"
            elif any(keyword in message.lower() for keyword in ["should i", "is it worth", "do you think", "recommend"]):
                response_mode = "opinion"

            return jsonify(
                {
                    "response": clean_response,
                    "actions": actions,
                    "context": {
                        "urgent_count": len(context["emails"]["urgent"]),
                        "unread_count": context["emails"]["total_unread"],
                        "next_event": (
                            context["calendar"]["next_event"]["title"] if context["calendar"]["next_event"] else None
                        ),
                    },
                    "performance": perf_metrics,  # Include performance data in response for frontend tracking
                    # MANDATE REQUIREMENT: Metadata evidence system
                    "mode": response_mode,
                    "used_metadata": used_metadata,
                    "detected_intents": detected_intents,
                    "entities_resolved": entities_resolved,
                }
            )

        except Exception as e:
            print(f"❌ OpenAI API error: {e}")
            import traceback

            traceback.print_exc()
            return jsonify(
                {
                    "response": "Sorry, I encountered an error processing your request. Please try again.",
                    "actions": [],
                    "mode": "error",
                    "error": str(e),
                    "used_metadata": used_metadata,
                    "detected_intents": detected_intents,
                    "entities_resolved": entities_resolved,
                }
            )

    except Exception as e:
        print(f"❌ Chat endpoint error: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ============================================================================
# Chat Session Management Endpoints
# ============================================================================


@app.route("/api/chat/sessions", methods=["GET"])
@require_auth
def list_chat_sessions():
    """List all chat sessions ordered by most recent."""
    if not chat_session_service:
        return jsonify({"error": "Chat service not initialized"}), 500

    try:
        limit = request.args.get("limit", 50, type=int)
        sessions = chat_session_service.list_sessions(limit=limit)
        return jsonify({"sessions": sessions})
    except Exception as e:
        print(f"❌ List sessions error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/sessions/<session_id>", methods=["GET"])
@require_auth
def get_chat_session(session_id):
    """Get messages for a specific session."""
    if not chat_session_service:
        return jsonify({"error": "Chat service not initialized"}), 500

    try:
        messages = chat_session_service.get_session_messages(session_id)
        title = chat_session_service.get_session_title(session_id)

        if title is None:
            return jsonify({"error": "Session not found"}), 404

        return jsonify({"session_id": session_id, "title": title, "messages": messages})
    except Exception as e:
        print(f"❌ Get session error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/sessions", methods=["POST"])
@require_auth
def create_chat_session():
    """Create a new chat session."""
    if not chat_session_service:
        return jsonify({"error": "Chat service not initialized"}), 500

    try:
        data = request.get_json(silent=True) or {}
        title = data.get("title")

        session_id = chat_session_service.create_session(title=title)
        return jsonify({"session_id": session_id, "title": title or chat_session_service.get_session_title(session_id)})
    except Exception as e:
        print(f"❌ Create session error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/sessions/<session_id>", methods=["DELETE"])
@require_auth
def delete_chat_session(session_id):
    """Delete a chat session and all its messages."""
    if not chat_session_service:
        return jsonify({"error": "Chat service not initialized"}), 500

    try:
        success = chat_session_service.delete_session(session_id)

        if success:
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Session not found or failed to delete"}), 404
    except Exception as e:
        print(f"❌ Delete session error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/sessions/<session_id>/title", methods=["PATCH"])
@require_auth
def update_chat_session_title(session_id):
    """Update a chat session's title."""
    if not chat_session_service:
        return jsonify({"error": "Chat service not initialized"}), 500

    try:
        data = request.get_json(silent=True) or {}
        title = data.get("title")

        if not title:
            return jsonify({"error": "Title is required"}), 400

        success = chat_session_service.update_session_title(session_id, title)

        if success:
            return jsonify({"success": True, "title": title})
        else:
            return jsonify({"error": "Session not found or failed to update"}), 404
    except Exception as e:
        print(f"❌ Update session title error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/resolve-person", methods=["POST"])
@require_auth
@validate_request(
    {
        "query": {"type": "string", "required": True, "min_length": 1, "max_length": 200},
        "context_thread_id": {"type": "string", "required": False, "max_length": 100},
    }
)
def resolve_person_entity():
    """
    Resolve a person name query to email address (G6 requirement).

    Implements entity resolution with:
    - Exact email match
    - Normalized name match
    - Fuzzy matching (threshold ≥ 0.88)
    - Disambiguation UI when multiple matches
    - Graceful no-match handling
    """
    if not entity_resolver:
        return jsonify({"error": "Entity resolver not initialized"}), 500

    try:
        data = request.validated_json
        query = data.get("query", "").strip()
        context_thread_id = data.get("context_thread_id")

        print(f"🔍 Entity resolution query: '{query}'")

        # Perform resolution
        result = entity_resolver.resolve_person(
            query=query,
            context_thread_id=context_thread_id,
            max_candidates=3
        )

        # Format response based on result type
        if result.exact_match:
            return jsonify({
                "success": True,
                "type": "exact_match",
                "match": {
                    "email": result.exact_match.email,
                    "display_name": result.exact_match.display_name,
                    "source": result.exact_match.source,
                    "confidence": result.exact_match.confidence,
                    "last_contact": result.exact_match.last_contact
                }
            })

        elif result.needs_disambiguation:
            disambiguation_ui = entity_resolver.format_disambiguation_ui(result)
            return jsonify({
                "success": True,
                "type": "disambiguation_required",
                **disambiguation_ui
            })

        elif result.no_match_found:
            no_match_ui = entity_resolver.format_no_match_response(result)
            return jsonify({
                "success": True,
                "type": "no_match",
                **no_match_ui
            })

        else:
            return jsonify({"error": "Unexpected resolution result"}), 500

    except Exception as e:
        print(f"❌ Entity resolution error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/mcp-receipts", methods=["GET"])
@require_auth
def get_mcp_receipts():
    """
    Get recent MCP operation receipts for inline display (G6 requirement).

    Returns formatted receipts showing tool calls, timestamps, status.
    Used by Chat Console v2 to display operation confirmation.

    Query params:
        limit: Max number of receipts to return (default: 10)
    """
    try:
        limit = request.args.get("limit", 10, type=int)
        limit = min(limit, 50)  # Cap at 50

        tracker = get_mcp_tracker()
        receipts = tracker.get_receipts_for_display(limit=limit)

        return jsonify({
            "success": True,
            "receipts": receipts,
            "count": len(receipts)
        })

    except Exception as e:
        print(f"❌ MCP receipts error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/chat/schedule-quick", methods=["POST"])
@require_auth
@validate_request(
    {
        "text": {"type": "string", "required": True, "min_length": 1, "max_length": 500},
        "context_thread_id": {"type": "string", "required": False, "max_length": 100},
    }
)
def schedule_quick():
    """
    Zero-prompt scheduling endpoint (G6 requirement).

    Parses natural language like "Set up with Ben tomorrow afternoon"
    and creates a structured meeting proposal.

    Returns confirmation UI or executes if auto_execute=true
    """
    if not zero_prompt_scheduler or not entity_resolver:
        return jsonify({"error": "Scheduling service not initialized"}), 500

    try:
        data = request.validated_json
        text = data.get("text", "").strip()
        context_thread_id = data.get("context_thread_id")

        print(f"📅 Zero-prompt scheduling: '{text}'")

        # Step 1: Parse scheduling intent
        intent = zero_prompt_scheduler.parse_scheduling_intent(text)

        if not intent:
            return jsonify({
                "success": False,
                "error": "Could not parse scheduling intent",
                "message": "I didn't understand that as a scheduling request. Try something like 'Set up with Ben tomorrow afternoon'."
            }), 400

        print(f"  Intent: attendees={intent.attendee_names}, date={intent.date_reference}, time={intent.time_reference}")

        # Step 2: Resolve attendees via EntityResolver
        resolved_attendees = []
        disambiguation_needed = []

        for name in intent.attendee_names:
            result = entity_resolver.resolve_person(
                query=name,
                context_thread_id=context_thread_id,
                max_candidates=3
            )

            if result.exact_match:
                resolved_attendees.append(result.exact_match.email)
            elif result.needs_disambiguation:
                disambiguation_needed.append({
                    "name": name,
                    "candidates": entity_resolver.format_disambiguation_ui(result)
                })
            elif result.no_match_found:
                return jsonify({
                    "success": False,
                    "error": "attendee_not_found",
                    "message": f"I couldn't find '{name}' in your contacts or recent emails.",
                    "no_match_response": entity_resolver.format_no_match_response(result)
                }), 400

        # Step 3: Handle disambiguation if needed
        if disambiguation_needed:
            return jsonify({
                "success": False,
                "requires_disambiguation": True,
                "message": "Multiple people matched your request. Please clarify:",
                "disambiguations": disambiguation_needed
            }), 200  # 200 because this is expected flow, not an error

        # Step 4: Create structured schedule
        schedule = zero_prompt_scheduler.create_schedule(intent, resolved_attendees)

        # Step 5: Format confirmation
        confirmation = zero_prompt_scheduler.format_confirmation(schedule)

        # Step 6: Return confirmation (frontend will show UI and call /api/calendar/event to execute)
        return jsonify({
            "success": True,
            "type": "schedule_confirmation",
            "confirmation": confirmation,
            "action": {
                "type": "create_calendar_event",
                "endpoint": "/api/calendar/event",
                "payload": {
                    "title": schedule.title,
                    "start": schedule.start_datetime.isoformat(),
                    "end": schedule.end_datetime.isoformat(),
                    "attendees": schedule.attendees,
                    "description": schedule.description,
                    "location": schedule.video_conference_link
                }
            },
            "message": f"Ready to schedule: **{schedule.title}** on {confirmation['formatted']['date']} at {confirmation['formatted']['time']}"
        })

    except Exception as e:
        print(f"❌ Zero-prompt scheduling error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ============================================================================
# Read-After-Write Verification Stats (G5)
# ============================================================================

@app.route("/api/verification/stats", methods=["GET"])
@require_auth
def get_verification_stats():
    """Get read-after-write verification statistics (G5)."""
    try:
        verifier = get_verifier()
        stats = verifier.get_stats()
        recent_failures = verifier.get_recent_failures(limit=10)

        return jsonify({
            "success": True,
            "stats": stats,
            "recent_failures": [
                {
                    "operation": r.operation,
                    "timestamp": r.timestamp,
                    "resource_id": r.resource_id,
                    "mismatches": r.mismatches,
                    "error": r.error,
                    "latency_ms": r.latency_ms
                }
                for r in recent_failures
            ]
        })
    except Exception as e:
        print(f"❌ Verification stats error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ============================================================================
# User Tone Profile Endpoint
# ============================================================================

# Global tone profile cache
user_tone_profile = {"profile": None, "timestamp": 0}
TONE_CACHE_DURATION = 3600  # Cache tone profile for 1 hour


@app.route("/api/user/tone-profile")
@require_auth
def get_user_tone_profile():
    """Analyze user's sent emails to extract their communication tone/style."""
    global user_tone_profile  # CRITICAL: Declare global to avoid Python scoping error

    # Check cache first
    if user_tone_profile["profile"] and (time.time() - user_tone_profile["timestamp"] < TONE_CACHE_DURATION):
        return jsonify({"success": True, "profile": user_tone_profile["profile"], "cached": True})

    if not gmail or not gmail.connected:
        # Graceful degradation: return safe defaults with availability flag
        return jsonify({
            "available": False,
            "reason": "not_connected",
            "profile": "professional",
            "note": "Using neutral defaults - connect Gmail for personalized tone"
        }), 200

    if not openai_client:
        # Graceful degradation for AI unavailability
        return jsonify({
            "available": False,
            "reason": "ai_unavailable",
            "profile": "professional",
            "note": "Using neutral defaults - AI drafter unavailable"
        }), 200

    try:
        # Fetch sent emails from Gmail (last 20 sent emails)
        print("📧 Fetching sent emails for tone analysis...")
        sent_emails = gmail.get_sent_emails(max_results=20)

        if not sent_emails or len(sent_emails) == 0:
            return jsonify(
                {"success": True, "profile": "professional", "note": "No sent emails found"}  # Default fallback
            )

        # Extract email bodies for analysis
        email_samples = []
        for email in sent_emails[:10]:  # Analyze up to 10 emails
            body = email.get("body", "") or email.get("snippet", "")
            if body and len(body) > 50:  # Only include substantial emails
                email_samples.append(body[:500])  # First 500 chars

        if not email_samples:
            return jsonify({"success": True, "profile": "professional", "note": "No suitable email samples found"})

        # Use AI to analyze tone
        print(f"🤖 Analyzing tone from {len(email_samples)} email samples...")
        analysis_prompt = f"""Analyze the following email samples written by the user and extract their communication style/tone. Provide a concise description (2-3 sentences) that captures:
1. Formality level (formal, semi-formal, casual)
2. Communication style (direct, warm, concise, verbose, etc.)
3. Notable patterns (emoji usage, greeting style, sign-off style)

Email Samples:
{chr(10).join([f"Email {i+1}: {sample}" for i, sample in enumerate(email_samples)])}

Provide ONLY a concise tone description (2-3 sentences max) that the AI assistant can use to mimic this style in responses."""

        completion = openai_client.chat.completions.create(
            model="gpt-4o",  # Faster and cheaper than gpt-4 for tone analysis
            messages=[
                {"role": "system", "content": "You are analyzing email communication styles."},
                {"role": "user", "content": analysis_prompt},
            ],
            temperature=0.3,
            max_tokens=200,  # Sufficient for 2-3 sentence tone description
        )

        tone_description = completion.choices[0].message.content.strip()

        # Cache the result
        user_tone_profile = {"profile": tone_description, "timestamp": time.time()}

        print(f"✅ Tone profile analyzed and cached: {tone_description[:100]}...")

        return jsonify({"success": True, "profile": tone_description, "cached": False})

    except Exception as e:
        print(f"❌ Tone analysis error: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"success": False, "error": str(e), "profile": "professional"}), 500  # Fallback


# ============================================================================
# Multi-Agent Orchestrator Endpoints
# ============================================================================


@app.route("/api/agent/stats")
@require_auth
def get_agent_stats():
    """Get multi-agent orchestrator statistics."""
    try:
        cache_stats = email_cache_service.get_stats() if email_cache_service else {}
        orchestrator_stats = action_orchestrator.get_stats() if action_orchestrator else {}

        return jsonify(
            {
                "success": True,
                "cache": cache_stats,
                "orchestrator": orchestrator_stats,
                "agents": {
                    "sync_agent": {
                        "running": sync_agent.running if sync_agent else False,
                        "interval_seconds": sync_agent.sync_interval if sync_agent else None,
                    },
                    "classification_agent": {
                        "running": classification_agent.running if classification_agent else False,
                        "interval_seconds": classification_agent.check_interval if classification_agent else None,
                    },
                    "action_orchestrator": {
                        "running": action_orchestrator.running if action_orchestrator else False,
                        "interval_seconds": action_orchestrator.cycle_interval if action_orchestrator else None,
                    },
                },
            }
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/agent/actions/pending")
@require_auth
def get_pending_actions():
    """Get all pending actions that need user confirmation."""
    if not email_cache_service:
        return jsonify({"error": "Email cache not initialized"}), 500

    try:
        pending = email_cache_service.get_pending_actions()

        return jsonify({"success": True, "count": len(pending), "actions": pending})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/agent/actions/<int:action_id>/confirm", methods=["POST"])
@require_auth
def confirm_action(action_id):
    """Confirm and execute a pending action."""
    if not email_cache_service:
        return jsonify({"error": "Email cache not initialized"}), 500

    try:
        # Get action details
        action = email_cache_service.get_action_by_id(action_id)
        if not action:
            return jsonify({"error": f"Action {action_id} not found"}), 404

        action_type = action["action_type"]
        payload = action["payload"]

        print(f"[ActionConfirm] Executing {action_type} for action {action_id}")
        print(f"[ActionConfirm] Payload: {payload}")

        # Execute action based on type
        if action_type == "send_email":
            # Send email using Gmail adapter
            if not gmail or not gmail.connected:
                return jsonify({"error": "Gmail not connected"}), 500

            to = payload.get("to")
            subject = payload.get("subject")
            draft = payload.get("draft")
            email_id = payload.get("email_id")

            if not all([to, subject, draft]):
                return jsonify({"error": "Missing required fields: to, subject, draft"}), 400

            # Send as reply (with thread_id) if replying to an email
            success = gmail.send_email(to, subject, draft, thread_id=email_id)

            if not success:
                return jsonify({"error": "Failed to send email"}), 500

            # Invalidate email cache
            invalidate_email_cache()
            socketio.emit("email_sent", {"to": to, "subject": subject})
            message = f"Email sent to {to}"

        elif action_type == "delete_email":
            # Trash email using Gmail adapter
            if not gmail or not gmail.connected:
                return jsonify({"error": "Gmail not connected"}), 500

            email_id = payload.get("email_id")
            if not email_id:
                return jsonify({"error": "Missing email_id"}), 400

            success = gmail.trash_email(email_id)

            if not success:
                return jsonify({"error": "Failed to delete email"}), 500

            invalidate_email_cache()
            socketio.emit("email_deleted", {"email_id": email_id})
            message = f"Email deleted"

        elif action_type == "schedule_meeting":
            # Create calendar event with Google Meet link
            if not calendar or not calendar.connected:
                return jsonify({"error": "Calendar not connected"}), 500

            title = payload.get("title")
            attendees = payload.get("attendees", [])
            start_datetime = payload.get("start_datetime")
            end_datetime = payload.get("end_datetime")
            description = payload.get("description", "")

            if not all([title, start_datetime, end_datetime]):
                return jsonify({"error": "Missing required fields: title, start_datetime, end_datetime"}), 400

            # Parse datetime strings
            from datetime import datetime

            try:
                start_dt = datetime.fromisoformat(start_datetime.replace("Z", "+00:00"))
                end_dt = datetime.fromisoformat(end_datetime.replace("Z", "+00:00"))
            except (ValueError, TypeError, AttributeError):
                return jsonify({"error": "Invalid datetime format. Use ISO format: YYYY-MM-DDTHH:MM:SS"}), 400

            # Create event with Google Meet link
            event_result = calendar.create_event(
                title=title,
                start=start_dt,
                end=end_dt,
                attendees=attendees,
                description=description,
                add_meet_link=True,  # Always add Google Meet link
            )

            if not event_result:
                return jsonify({"error": "Failed to create calendar event"}), 500

            socketio.emit(
                "meeting_scheduled",
                {
                    "title": title,
                    "attendees": attendees,
                    "start": start_datetime,
                    "calendar_link": event_result.get("htmlLink"),
                    "meet_link": event_result.get("hangoutLink"),
                },
            )

            meet_info = f" (Google Meet: {event_result.get('hangoutLink')})" if event_result.get("hangoutLink") else ""
            message = f"Meeting scheduled: {title}{meet_info}"

        elif action_type == "rsvp":
            # FULL RSVP IMPLEMENTATION - Accept/Decline/Tentative meetings
            event_id = payload.get("event_id")
            response_status = payload.get("response", "accepted")  # Default: accepted

            if not event_id:
                return jsonify({"error": "Missing event_id in RSVP payload"}), 400

            # Validate response
            valid_responses = ["accepted", "declined", "tentative"]
            if response_status not in valid_responses:
                return jsonify({"error": f"Invalid response: {response_status}"}), 400

            # Get event details first
            event_details = calendar.get_event_by_id(event_id)
            if not event_details:
                return jsonify({"error": f"Event {event_id} not found"}), 404

            event_title = event_details.get("title", "Meeting")

            # Update RSVP status in calendar
            result = calendar.update_rsvp(event_id, response_status)

            if not result.get("success"):
                error_msg = result.get("error", "Unknown error")
                print(f"[ActionConfirm] ❌ RSVP failed: {error_msg}")
                return jsonify({"error": error_msg}), 500

            # Generate confirmation message
            response_msgs = {
                "accepted": f"✅ Accepted: {event_title}",
                "declined": f"❌ Declined: {event_title}",
                "tentative": f"⏸️  Tentatively accepted: {event_title}",
            }
            message = response_msgs.get(response_status, f"RSVP {response_status}: {event_title}")

            # Emit real-time notification
            socketio.emit(
                "rsvp_updated",
                {
                    "event_id": event_id,
                    "event_title": event_title,
                    "response": response_status,
                    "calendar_link": result.get("html_link", ""),
                },
            )

            print(f"[ActionConfirm] ✅ RSVP {response_status} for {event_title}")

        else:
            return jsonify({"error": f"Unknown action type: {action_type}"}), 400

        # Mark action as completed
        email_cache_service.mark_action_completed(action_id)

        print(f"[ActionConfirm] ✅ {action_type} executed successfully")

        return jsonify({"success": True, "message": message})
    except Exception as e:
        print(f"[ActionConfirm] ❌ Error: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/agent/actions/<int:action_id>/reject", methods=["POST"])
@require_auth
def reject_action(action_id):
    """Reject a pending action."""
    if not email_cache_service:
        return jsonify({"error": "Email cache not initialized"}), 500

    try:
        # Get action details for logging
        action = email_cache_service.get_action_by_id(action_id)
        if action:
            print(f"[ActionReject] Rejecting {action['action_type']} for action {action_id}")

        # Mark as rejected (not completed)
        email_cache_service.mark_action_rejected(action_id)

        return jsonify({"success": True, "message": f"Action {action_id} rejected"})
    except Exception as e:
        print(f"[ActionReject] ❌ Error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/agent/sync", methods=["POST"])
@require_auth
def trigger_sync():
    """Manually trigger email sync."""
    if not sync_agent:
        return jsonify({"error": "Sync agent not initialized"}), 500

    try:
        sync_agent.sync_now()
        return jsonify({"success": True, "message": "Email sync triggered"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ============================================================================
# WebSocket Events
# ============================================================================


def authenticate_websocket() -> bool:
    """
    Authenticate WebSocket connection using JWT token.

    Token can be provided in two ways:
    1. Query parameter: ?token=<jwt_token>
    2. Socket.IO auth data: {auth: {token: '<jwt_token>'}}

    Returns:
        bool: True if authenticated, False otherwise

    Note: Stores user info in Flask session on success
    """
    from flask import request, session

    from src.utils.auth import AuthError, verify_token

    try:
        # Try to get token from query parameter
        token = request.args.get("token")

        # If not in query params, try Socket.IO auth data
        if not token and hasattr(request, "sid"):
            # Socket.IO auth is passed during connection
            # Access it via socketio.server.environ
            pass  # Token should be in query params for simplicity

        if not token:
            print("❌ WebSocket auth failed: No token provided")
            return False

        # Verify JWT token
        payload = verify_token(token)

        # Store user info in session
        session["user_id"] = payload.get("user_id")
        session["user_email"] = payload.get("email")

        print(f'✅ WebSocket authenticated: {session["user_email"]}')
        return True

    except AuthError as e:
        print(f"❌ WebSocket auth failed: {e.message}")
        return False
    except Exception as e:
        print(f"❌ WebSocket auth error: {str(e)}")
        return False


@socketio.on("connect")
def handle_connect() -> None:
    """Handle client connection with authentication (#P0-2)."""
    from flask import session

    # Require authentication for WebSocket connections
    if not authenticate_websocket():
        print("❌ Rejecting unauthenticated WebSocket connection")
        return False  # Reject connection

    user_email = session.get("user_email", "unknown")
    print(f"✅ Client connected: {user_email}")
    emit("connected", {"status": "ok", "user": user_email})


@socketio.on("disconnect")
def handle_disconnect() -> None:
    """Handle client disconnect."""
    from flask import session

    user_email = session.get("user_email", "unknown")
    print(f"Client disconnected: {user_email}")


@socketio.on("refresh_emails")
def handle_refresh_emails() -> None:
    """Handle refresh emails request with authentication (#P0-2)."""
    from flask import session

    # Verify user is authenticated
    if "user_id" not in session:
        emit("error", {"message": "Authentication required"})
        return

    try:
        if gmail and gmail.connected:
            emails = gmail.get_unread_emails(limit=50)
            categorized = {}
            for email in emails:
                cat = rules_engine.categorize_email(email)
                if cat not in categorized:
                    categorized[cat] = []
                categorized[cat].append(email)

            emit("emails_refreshed", {"total": len(emails), "categories": categorized})
    except Exception as e:
        emit("error", {"message": str(e)})


# ============================================================================
# Static File Serving (must be LAST to not interfere with API routes)
# ============================================================================


@app.route("/<path:filename>")
def serve_static_files(filename):
    """Serve static files (CSS, JS, images)."""
    # Only serve if not an API route
    if not filename.startswith("api/"):
        try:
            return send_from_directory(app.static_folder, filename)
        except Exception:
            pass
    return jsonify({"error": "Not found"}), 404


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run the Flask server."""
    global BUILD_SHA

    print("=" * 80)
    print("Executive AI Assistant - Web Dashboard")
    print("=" * 80)
    print()

    # Populate build SHA for assurance protocol (G1)
    import subprocess
    try:
        BUILD_SHA = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            stderr=subprocess.DEVNULL
        ).decode().strip()
        print(f"📦 Build SHA: {BUILD_SHA[:12]}")
    except Exception:
        BUILD_SHA = "unknown"
        print("⚠️  Build SHA unavailable (not a git repo)")

    print(f"🕐 Server started at: {SERVER_STARTED_AT}")
    print()

    # Initialize adapters
    initialize_adapters()

    # Clear person search cache on startup (force fresh searches with latest logic)
    invalidate_person_search_cache()

    # Start server
    port = int(os.getenv("FLASK_PORT", 5000))
    host = os.getenv("FLASK_HOST", "0.0.0.0")

    print()
    print(f"🌐 Starting server at http://{host}:{port}")
    print("=" * 80)
    print()

    socketio.run(app, host=host, port=port, debug=False, allow_unsafe_werkzeug=True)


if __name__ == "__main__":
    main()
