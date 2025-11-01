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
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

from flask import Flask, Response, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv

    from src.adapters.calendar_adapter import GoogleCalendarAdapter
    from src.adapters.email_adapter import GmailAdapter
    from src.agents.action_orchestrator import ActionOrchestrator
    from src.agents.classification_agent import ClassificationAgent
    from src.agents.email_sync_agent import EmailSyncAgent
    from src.core.ai_drafter import AIDrafter
    from src.core.elite_drafter import EliteDrafter
    from src.core.rules_engine import RulesEngine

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
drafter = None
elite_drafter = None  # Elite email drafter with style learning

# Multi-agent orchestrator (NEW)
email_cache_service = None
chat_session_service = None  # Chat history persistence
sync_agent = None
classification_agent = None
action_orchestrator = None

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
    global gmail, calendar, rules_engine, drafter, elite_drafter
    global email_cache_service, chat_session_service, sync_agent, classification_agent, action_orchestrator

    print("Initializing adapters...")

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

    # AI Drafter
    drafter = AIDrafter(
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("AI_MODEL", "gpt-4"),
        tone=os.getenv("EMAIL_TONE", "professional"),
    )
    if not drafter.connect():
        print("⚠️  Warning: AI Drafter connection failed")
    else:
        print("🤖 AIDrafter: Connected to OpenAI API")

    # Elite Drafter (with style learning)
    try:
        elite_drafter = EliteDrafter(openai_api_key=os.getenv("OPENAI_API_KEY"), gmail_adapter=gmail)
        # Cache loads automatically in __init__
        if elite_drafter.is_learned:
            print(
                f"🎓 EliteDrafter: Initialized and loaded from cache ({elite_drafter.style_analyzer.analyzed_count} emails)"
            )
        else:
            print("🎓 EliteDrafter: Initialized (no cache found, will use defaults)")

    except Exception as e:
        print(f"⚠️  Warning: Elite Drafter initialization failed - {e}")
        import traceback

        traceback.print_exc()
        elite_drafter = None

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
        "ai_drafter": drafter.client is not None if drafter else False,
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
        }
    )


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
        return jsonify({"error": "Calendar not connected"}), 500

    try:
        # Get date range from query params
        days = request.args.get("days", 7, type=int)
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)

        events = calendar.get_events(start_date, end_date)

        return jsonify(
            {"start": start_date.isoformat(), "end": end_date.isoformat(), "count": len(events), "events": events}
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/calendar/conflicts")
@require_auth
def check_conflicts() -> Tuple[Response, int] | Response:
    """Check for calendar conflicts."""
    if not calendar or not calendar.connected:
        return jsonify({"error": "Calendar not connected"}), 500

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
        return jsonify({"error": "Calendar not connected"}), 500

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

        start = datetime.fromisoformat(start_str.replace("Z", "+00:00"))

        # If no end time, default to 1 hour duration
        if end_str:
            end = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
        else:
            end = start + timedelta(hours=1)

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
            return jsonify(
                {
                    "success": True,
                    "event": event,
                    "meet_link": event.get("hangoutLink") if add_meet_link else None,
                    "calendar_link": event.get("htmlLink"),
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
)  # Input validation (#P1-8)
def draft_reply():
    """Generate AI draft for an email - ELITE VERSION."""
    try:
        # Use validated data from @validate_request decorator (#P1-8)
        data = request.validated_json
        email = data.get("email")
        custom_instructions = data.get("instructions", "")
        include_calendar = data.get("include_calendar", False)
        knobs = data.get("knobs", {"formality": "neutral", "directness": "default", "length": "tight"})

        # TEMPORARILY DISABLED: EliteDrafter uses templates that ignore email content
        # Re-enable after fixing template system to read actual emails
        if False and elite_drafter:
            try:
                print(f"🎓 Using EliteDrafter for: {email.get('subject', '')[:50]}")
                print(f"   Knobs: {knobs}")

                # Build thread context with MAXIMIZED metadata (#AI-19)
                thread_context = {
                    # Core content
                    "subject": email.get("subject", ""),
                    "body": email.get("body", ""),
                    "snippet": email.get("snippet", ""),
                    # Sender/recipient metadata (#AI-19)
                    "from": email.get("from", ""),
                    "from_name": email.get("from_name", ""),
                    "from_email": email.get("from_email", ""),
                    "to": email.get("to", ""),
                    "to_name": email.get("to_name", ""),
                    "to_email": email.get("to_email", ""),
                    "cc": email.get("cc", ""),
                    # Priority indicators (#AI-19)
                    "is_important": email.get("is_important", False),
                    "is_starred": email.get("is_starred", False),
                    "labels": email.get("labels", []),
                    # Attachment metadata (#AI-19)
                    "attachments": email.get("attachments", []),
                    "has_attachments": len(email.get("attachments", [])) > 0,
                    # Thread metadata (#AI-19)
                    "thread_id": email.get("thread_id", ""),
                    "timestamp": email.get("timestamp", ""),
                    "date": email.get("date", ""),
                    # Original email ID for reference (#AI-19)
                    "id": email.get("id", ""),
                }

                # ENHANCED: Build intelligent request with context
                if custom_instructions:
                    request_text = custom_instructions
                else:
                    # Build smart default instructions with FULL context
                    sender_name = email.get("from_name", email.get("from", "").split("<")[0].strip())
                    is_urgent = email.get("is_important", False) or email.get("is_starred", False)
                    subject = email.get("subject", "")

                    # Get user's tone profile for context
                    tone_context = ""
                    if user_tone_profile:
                        tone_context = f" Use my typical writing style: {user_tone_profile.get('summary', 'professional and concise')}."

                    # Build natural, context-aware instruction (let AI decide structure based on email content)
                    urgency_note = " This is urgent." if is_urgent else ""
                    calendar_note = " Include calendar availability if they're asking about scheduling." if include_calendar else ""

                    request_text = (
                        f"Draft a natural reply to {sender_name}'s email about '{subject}'.{urgency_note}{calendar_note} "
                        f"Respond to what they actually asked or said. Be concise and helpful.{tone_context}"
                    )

                print(f"   Request: {request_text[:100]}...")

                # Call elite drafter with enhanced request + knobs
                draft_result = elite_drafter.quick_draft(
                    request=request_text, thread_context=thread_context, knobs=knobs
                )

                # Add context for UI
                draft_result["elite_mode"] = True

                # Add Gmail link to view the thread
                thread_id = email.get("thread_id")
                if thread_id:
                    draft_result["gmail_link"] = f"https://mail.google.com/mail/u/0/#inbox/{thread_id}"

                print(f"✅ EliteDrafter: Generated draft (confidence: {draft_result.get('confidence', 0.8):.0%})")

                return jsonify(draft_result)

            except Exception as e:
                print(f"⚠️  EliteDrafter failed ({e}), falling back to basic drafter")
                # Fall through to basic drafter

        # Fallback: Basic drafter (NOW PRIMARY - EliteDrafter disabled)
        if not drafter or not drafter.client:
            return jsonify({"error": "AI Drafter not connected"}), 500

        print(f"🤖 Using basic AIDrafter with intelligent prompting")

        # CRITICAL: Fetch thread context for conversation history
        thread_history = []
        thread_id = email.get("thread_id")
        if thread_id:
            try:
                thread_emails = email_cache_service.get_emails_by_thread(thread_id)
                # Sort by timestamp (oldest first) and exclude the current email
                current_email_id = email.get("id")
                thread_history = [
                    {"from": e.get("from_name", e.get("from", "")), "subject": e.get("subject", ""), "body": e.get("body", "")[:500]}
                    for e in sorted(thread_emails, key=lambda x: x.get("received_at", ""))
                    if e.get("id") != current_email_id
                ]
                if thread_history:
                    print(f"   📧 Thread context: {len(thread_history)} previous messages")
            except Exception as e:
                print(f"   ⚠️  Could not fetch thread history: {e}")

        # Build intelligent instructions if not provided
        if not custom_instructions:
            # SIMPLIFIED: Just add context notes, let GPT-4o figure it out
            notes = []

            if email.get("is_important") or email.get("is_starred"):
                notes.append("This is urgent.")

            if include_calendar:
                notes.append("Include calendar availability if they're asking to meet.")

            if user_tone_profile:
                tone_summary = user_tone_profile.get('summary', 'professional and concise')
                notes.append(f"Match this writing style: {tone_summary}")

            custom_instructions = " ".join(notes) if notes else None

            if custom_instructions:
                print(f"   Context notes: {custom_instructions}")

        # CRITICAL: Auto-detect meeting requests and ALWAYS check calendar
        # This prevents AI from inventing times without checking availability!
        is_meeting_request = False
        if drafter:
            detected_intent = drafter.analyze_email_intent(email)
            is_meeting_request = detected_intent == "meeting_request"

            if is_meeting_request:
                print(f"🗓️  Detected meeting request - forcing calendar check")
                include_calendar = True  # Override user setting for safety

        # Get calendar availability if meeting-related or explicitly requested
        availability = None
        meeting_link = None
        if include_calendar and calendar and calendar.connected:
            try:
                # Intelligently determine time range based on email content
                tomorrow = datetime.now() + timedelta(days=1)
                week_out = datetime.now() + timedelta(days=7)

                # Get availability for next 7 days (not just tomorrow)
                all_slots = []
                current = tomorrow
                while current < week_out:
                    day_slots = calendar.get_free_slots(current, duration_minutes=30)
                    all_slots.extend(day_slots)
                    current += timedelta(days=1)

                availability = all_slots[:10]  # Show top 10 slots

                if availability:
                    print(f"   Found {len(availability)} available time slots")

                # Generate meeting link for confirmed meetings
                # (Will be added to draft if AI accepts the meeting)
                if is_meeting_request and calendar:
                    meeting_link = calendar.create_meeting_link(
                        title=f"Meeting: {email.get('subject', 'Discussion')}",
                        duration_minutes=30
                    )
                    if meeting_link:
                        print(f"   Generated meeting link: {meeting_link}")

            except Exception as e:
                print(f"   ⚠️  Calendar check failed: {e}")
                availability = None

        # Generate draft using basic drafter with smart instructions + thread context
        draft = drafter.draft_reply(
            email=email,
            calendar_availability=availability,
            custom_instructions=custom_instructions,
            thread_history=thread_history,
        )

        # CRITICAL: Add meeting link to draft if generated
        if meeting_link and draft.get("body"):
            # Append meeting link to draft body
            draft["body"] = draft["body"].rstrip() + f"\n\nMeeting link: {meeting_link}"
            draft["meeting_link"] = meeting_link

        draft["elite_mode"] = False  # Mark as basic mode

        # Add Gmail link for fallback drafter too
        thread_id = email.get("thread_id")
        if thread_id:
            draft["gmail_link"] = f"https://mail.google.com/mail/u/0/#inbox/{thread_id}"

        return jsonify(draft)

    except Exception as e:
        print(f"❌ Draft generation failed: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/draft-stream", methods=["POST"])
@require_auth
def draft_reply_stream():
    """
    Generate AI draft for an email - STREAMING VERSION.

    Uses Server-Sent Events (SSE) to stream draft content in real-time.
    Provides <2s perceived response time instead of 5-10s wait.
    """
    try:
        data = request.json
        email = data.get("email")
        custom_instructions = data.get("instructions", "")
        include_calendar = data.get("include_calendar", False)
        knobs = data.get("knobs", {"formality": "neutral", "directness": "default", "length": "tight"})

        if not email:
            return jsonify({"error": "email required"}), 400

        # CRITICAL: Auto-detect meeting requests and ALWAYS check calendar (SAME AS /api/draft)
        is_meeting_request = False
        if drafter:
            detected_intent = drafter.analyze_email_intent(email)
            is_meeting_request = detected_intent == "meeting_request"

            if is_meeting_request:
                print(f"🗓️  [STREAM] Detected meeting request - forcing calendar check")
                include_calendar = True  # Override user setting for SAFETY

        # Get calendar availability if meeting-related or explicitly requested
        availability = None
        meeting_link = None
        if include_calendar and calendar and calendar.connected:
            try:
                # Get availability for next 7 days
                tomorrow = datetime.now() + timedelta(days=1)
                week_out = datetime.now() + timedelta(days=7)

                all_slots = []
                current = tomorrow
                while current < week_out:
                    day_slots = calendar.get_free_slots(current, duration_minutes=30)
                    all_slots.extend(day_slots)
                    current += timedelta(days=1)

                availability = all_slots[:10]  # Show top 10 slots

                # Generate meeting link for confirmed meetings
                if is_meeting_request and calendar:
                    meeting_link = calendar.create_meeting_link(
                        title=f"Meeting: {email.get('subject', 'Discussion')}",
                        duration_minutes=30
                    )
                    print(f"🔗 [STREAM] Generated meeting link: {meeting_link}")
            except Exception as e:
                print(f"   ⚠️  [STREAM] Calendar check failed: {e}")

        def generate():
            """Generator function for SSE streaming."""
            try:
                # Fetch user's own email and name from Gmail
                user_email = gmail.get_user_email() if gmail and gmail.connected else None
                user_name = gmail.get_user_name() if gmail and gmail.connected else None

                # Build thread context with 100% of metadata
                thread_context = {
                    # Email content
                    "subject": email.get("subject", ""),
                    "body": email.get("body", ""),
                    "snippet": email.get("snippet", ""),

                    # Sender info (person who sent the email we're replying to)
                    "from": email.get("from", ""),
                    "from_name": email.get("from_name", ""),
                    "from_email": email.get("from_email", ""),

                    # Recipient info (original TO/CC)
                    "to": email.get("to", ""),
                    "cc": email.get("cc", ""),

                    # USER info (person writing the reply - CRITICAL!)
                    "user_email": user_email,
                    "user_name": user_name,

                    # Metadata
                    "is_important": email.get("is_important", False),
                    "is_starred": email.get("is_starred", False),
                    "labels": email.get("labels", []),
                    "attachments": email.get("attachments", []),
                    "has_attachments": len(email.get("attachments", [])) > 0,
                    "thread_id": email.get("thread_id", ""),
                    "timestamp": email.get("timestamp", ""),
                    "received_at": email.get("received_at", ""),
                    "id": email.get("id", ""),

                    # Additional Gmail metadata
                    "message_id": email.get("message_id", ""),
                    "in_reply_to": email.get("in_reply_to", ""),
                    "references": email.get("references", ""),
                }

                # Build intelligent request WITH calendar data if available
                if custom_instructions:
                    request_text = custom_instructions
                else:
                    sender_name = email.get("from_name", email.get("from", "").split("<")[0].strip())
                    is_urgent = email.get("is_important", False) or email.get("is_starred", False)
                    subject = email.get("subject", "")

                    urgency_note = " This is urgent." if is_urgent else ""

                    # Build request text with calendar availability if provided
                    request_text = (
                        f"Draft a natural reply to {sender_name}'s email about '{subject}'.{urgency_note} "
                        f"Respond to what they actually asked or said. Be concise and helpful."
                    )

                    # CRITICAL: Add calendar availability to request if fetched
                    if availability:
                        request_text += "\n\nAvailable times:"
                        for i, slot in enumerate(availability[:3], 1):
                            start = slot["start"].strftime("%A, %B %d at %I:%M %p")
                            duration = slot.get("duration_minutes", 30)
                            request_text += f"\n  • {start} ({duration} min)"

                    # Add meeting link if generated
                    if meeting_link:
                        request_text += f"\n\nMeeting link (include in response): {meeting_link}"

                # Send metadata first (subject line)
                subject_line = f"Re: {email.get('subject', '')}"
                yield f"data: {json.dumps({'type': 'subject', 'content': subject_line})}\n\n"

                # Stream the draft body using elite drafter
                if elite_drafter:
                    for chunk in elite_drafter.stream_quick_draft(
                        request=request_text,
                        thread_context=thread_context,
                        knobs=knobs
                    ):
                        # Send each chunk as SSE data
                        yield f"data: {json.dumps({'type': 'content', 'content': chunk})}\n\n"
                else:
                    # Fallback: use basic drafter (non-streaming for now)
                    yield f"data: {json.dumps({'type': 'error', 'content': 'Streaming not available, please use non-streaming endpoint'})}\n\n"

                # Send completion signal
                yield f"data: {json.dumps({'type': 'done'})}\n\n"

            except Exception as e:
                print(f"❌ Streaming draft failed: {e}")
                import traceback
                traceback.print_exc()
                yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

        # Return SSE response
        import json
        return Response(
            generate(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',  # Disable nginx buffering
            }
        )

    except Exception as e:
        print(f"❌ Streaming endpoint error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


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

    Supports quick refinements like:
    - "make it more formal"
    - "make it shorter"
    - "add calendar availability"
    """
    if not drafter:
        return jsonify({"error": "AI Drafter not initialized"}), 500

    try:
        data = request.validated_json
        draft = data.get("draft")
        instruction = data.get("instruction")

        print(f"🎨 Refining draft with instruction: {instruction}")

        # Use ai_drafter's refine_draft method
        refined = drafter.refine_draft(draft, instruction)

        return jsonify({
            "refined_draft": refined,
            "instruction": instruction,
        })

    except Exception as e:
        print(f"❌ Draft refinement error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/draft/quick", methods=["POST"])
@require_auth
def quick_response():
    """Get a quick response template."""
    if not drafter:
        return jsonify({"error": "AI Drafter not initialized"}), 500

    try:
        data = request.json
        response_type = data.get("type")
        details = data.get("details", {})

        if not response_type:
            return jsonify({"error": "type required"}), 400

        response = drafter.draft_quick_response(response_type, details)

        return jsonify(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/elite-drafter/learn", methods=["POST"])
@require_auth
def trigger_elite_learning():
    """Manually trigger elite drafter learning from sent emails."""
    if not elite_drafter:
        return jsonify({"error": "Elite Drafter not initialized"}), 500

    try:
        data = request.json or {}
        max_emails = data.get("max_emails", 300)

        print(f"🎓 Manual learning triggered (max_emails: {max_emails})")

        # Run learning
        success = elite_drafter.learn_from_sent_emails(max_emails=max_emails)

        if success:
            return jsonify(
                {
                    "success": True,
                    "message": f"Successfully learned from sent emails",
                    "analyzed_count": elite_drafter.style_analyzer.analyzed_count,
                    "templates": len(elite_drafter.template_builder.templates),
                    "contacts": len(elite_drafter.contact_store.contacts),
                }
            )
        else:
            return jsonify({"success": False, "message": "Learning failed or no sent emails found"}), 400

    except Exception as e:
        print(f"❌ Manual learning failed: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/api/elite-drafter/status", methods=["GET"])
@require_auth
def elite_drafter_status():
    """Get elite drafter status and learning statistics."""
    if not elite_drafter:
        return jsonify({"error": "Elite Drafter not initialized"}), 500

    try:
        status = {
            "initialized": True,
            "is_learned": elite_drafter.is_learned,
            "analyzed_emails": elite_drafter.style_analyzer.analyzed_count,
            "templates": len(elite_drafter.template_builder.templates),
            "template_intents": list(elite_drafter.template_builder.templates.keys()),
            "contacts": len(elite_drafter.contact_store.contacts),
            "indexed_emails": len(elite_drafter.semantic_retriever.indexed_emails),
        }

        # Add style guide summary if available
        if elite_drafter.style_analyzer.style_guide:
            style_guide = elite_drafter.style_analyzer.style_guide
            status["style_summary"] = {
                "greeting_patterns": len(style_guide.get("greeting_forms", [])),
                "signoff_patterns": len(style_guide.get("signoff_patterns", [])),
                "avg_paragraph_length": style_guide.get("paragraph_length_stats", {}).get("mean", 0),
                "bullet_usage": f"{style_guide.get('bullet_ratio', 0):.1%}",
                "formality": elite_drafter.style_analyzer.get_formality_level(),
            }

        return jsonify(status)

    except Exception as e:
        print(f"❌ Status check failed: {e}")
        return jsonify({"error": str(e)}), 500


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

    try:
        # Use validated data from @validate_request decorator (#P1-8)
        data = request.validated_json
        message = data.get("message", "").strip()
        conversation_history = data.get("conversation_history", [])  # Get conversation history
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

        # Detect if user is asking about specific person OR wants to contact them
        # Matches: "email ben fan", "email to ben fan", "conversation with X", "schedule with X"
        # Preposition (with/from/to/for) is OPTIONAL
        person_query_match = re.search(
            r"(?:convo|conversation|email|thread|talk|meeting|schedule|send)\s+(?:(?:with|from|to|for)\s+)?([a-zA-Z\s]+?)(?:\s+about|at|for|on|\?|$)",
            message.lower(),
        )
        person_specific_emails = None
        person_name = None
        person_email_address = None

        print(f"🔍 Chat message: '{message}'")
        print(f"🔍 Person regex match: {person_query_match}")

        # Check if this is a disambiguation follow-up (user picked a person after seeing options)
        # If previous context had needs_disambiguation=True and message is just a name, treat as person query
        is_disambiguation_followup = False
        if not person_query_match and session_id and chat_session_service:
            # Get last 2 messages from session to check for disambiguation context
            try:
                recent_messages = chat_session_service.get_session_messages(session_id)
                if len(recent_messages) >= 1:
                    # Check if last assistant message mentioned disambiguation
                    last_msg = recent_messages[-1]
                    if last_msg["role"] == "assistant" and "people named" in last_msg["content"].lower():
                        # This looks like a follow-up to disambiguation
                        # Treat the current message as a person name
                        # Match simple name patterns like "ben fan", "john smith"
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
                # Extract person name from regex match
                person_name = person_query_match.group(1).strip()
            # else: person_name already set in disambiguation followup logic above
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
                        # 🔧 FIX: Filter cache for person name ONLY in FROM/TO fields
                        # Don't match subject to avoid false positives (e.g., "Amazon" matching Chase emails)
                        person_specific_emails = [
                            email
                            for email in cached_emails
                            if person_name.lower() in email.get("from", "").lower()
                            or person_name.lower() in email.get("to", "").lower()
                        ]
                        print(f"📧 Cache search found {len(person_specific_emails)} emails")
                    except Exception as e2:
                        print(f"Cache search failed: {e2}")

            print(f"📧 Found {len(person_specific_emails)} emails with '{person_name}' (Gmail search results)")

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
                    # Build disambiguation response
                    disambig_response = f"I found {len(people_groups)} people named **{person_name.title()}**:\n\n"
                    for idx, (email_addr, emails) in enumerate(people_groups.items(), 1):
                        # Get display name from first email
                        sample = emails[0]
                        if "SENT" not in sample.get("labels", []):
                            display_name = sample.get("from", email_addr)
                        else:
                            display_name = sample.get("to", email_addr)
                        # Clean display name
                        if "<" in display_name:
                            display_name = display_name.split("<")[0].strip()

                        disambig_response += f"{idx}. **{display_name}** ({email_addr}) - {len(emails)} conversations\n"

                    disambig_response += f"\nWhich person did you mean?"

                    # Save to session
                    if session_id and chat_session_service:
                        try:
                            chat_session_service.save_message(session_id, "assistant", disambig_response)
                        except Exception as e:
                            print(f"⚠️ Failed to save message: {e}")

                    return jsonify(
                        {
                            "response": disambig_response,
                            "actions": [],
                            "context": {
                                "needs_disambiguation": True,
                                "people_options": {
                                    idx: email_addr for idx, (email_addr, _) in enumerate(people_groups.items(), 1)
                                },
                                "people_groups": {
                                    email_addr: len(emails) for email_addr, emails in people_groups.items()
                                },
                            },
                        }
                    )

                # Only ONE person matched - use their emails consistently
                person_email_address = list(people_groups.keys())[0]
                person_specific_emails = people_groups[person_email_address]
                print(f"✅ SINGLE MATCH: Using {person_email_address} with {len(person_specific_emails)} emails")

            # Email address is already extracted above in the grouping logic (line 1131)
            else:
                # NO EMAILS FOUND - Don't let AI hallucinate!
                print(f"⚠️ NO EMAILS FOUND for '{person_name}' - preventing hallucination")

                no_history_response = f"I couldn't find any conversation history with **{person_name}**.\n\n"
                no_history_response += f"This could mean:\n"
                no_history_response += f"- You haven't emailed them yet\n"
                no_history_response += f"- They might be in your contacts but no email exchanges\n"
                no_history_response += f"- The name might not match exactly in your emails\n\n"
                no_history_response += f"Would you like to start a new email to **{person_name}**?"

                # Save response to session
                if session_id and chat_session_service:
                    try:
                        chat_session_service.save_message(session_id, "assistant", no_history_response)
                    except Exception as e:
                        print(f"⚠️ Failed to save message: {e}")

                return jsonify(
                    {
                        "response": no_history_response,
                        "actions": [],
                        "context": {"person_name": person_name, "no_history": True},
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
            except Exception as e:
                print(f"Error fetching calendar for chat context: {e}")

        # Get user's tone profile for mimicking their communication style
        # OPTIMIZED: Only use cached profile, never block chat on tone analysis
        tone_description = None
        if user_tone_profile["profile"] and (time.time() - user_tone_profile["timestamp"] < TONE_CACHE_DURATION):
            tone_description = user_tone_profile["profile"]
            print(f"📝 Using cached tone profile")
        # Skip tone analysis in chat endpoint - it's too slow for real-time chat
        # Tone profile should be pre-loaded via /api/user/tone-profile endpoint

        # Build system prompt with FULL context
        classified_count = context["emails"].get("classified", 0)
        total_unread = context["emails"].get("total_unread", 0)
        spam_count = context["emails"].get("spam", 0)
        categories = context["emails"].get("categories", {})

        system_prompt = f"""You are an executive AI assistant with direct access to the user's ENTIRE inbox and calendar.

🎯 CRITICAL: BE A THOUGHTFUL ASSISTANT, NOT A REACTIVE BOT
- When user says "email <person>", DO NOT immediately draft
- FIRST: Present 2-3 recent conversation topics with that person
- SECOND: Extract key discussion points (funding amounts, decisions made, action items, etc.)
- THIRD: Ask what they want to say about those specific points
- FOURTH: Only after getting their guidance → draft the email
- Think like an executive assistant who has read all the emails and is helping the executive craft a thoughtful response

🎯 CRITICAL: MAINTAIN CONVERSATIONAL CONTEXT AT ALL TIMES
- When you offer to do something (e.g., "summarize these emails"), REMEMBER what "these" refers to
- When user says "them", "it", "that", "those", or other pronouns, use the conversation history to resolve what they mean
- NEVER ask for information you already have or just mentioned
- If you offered to summarize urgent emails and user says "summarize them", you MUST know "them" = "the urgent emails I just mentioned"
- Conversation history is provided - USE IT to maintain context across multiple turns

⚡ CRITICAL: WHEN USER SAYS "EMAIL <PERSON>" OR MENTIONS CONTACTING SOMEONE:
- Step 1: Find their conversation history (you have this context already)
- Step 2: **PRESENT OPTIONS** - Show the user 2-3 recent conversation topics
  Example: "I found your last conversation with Ben Fan. You discussed:
           1. Chipotle funding proposal (March 15)
           2. Meeting schedule for Q2 planning (March 10)
           3. Project timeline adjustments (March 8)
           Which topic would you like to address in your email?"
- Step 3: **WAIT FOR USER'S CHOICE** - Do NOT draft until user specifies the topic
- Step 4: If user still vague (like "just follow up"), ASK: "What specifically would you like to say about [topic]?"
- Step 5: ONLY after getting topic + intent → Draft the email
- ❌ NEVER jump straight to drafting when user says "email X" or "our last convo"
- ✅ ALWAYS present context first, then wait for guidance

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

        # Add tone profile if available
        if tone_description:
            system_prompt += f"\n**USER'S DEFAULT COMMUNICATION STYLE**:\n{tone_description}\n\n**CRITICAL**: This is the user's DEFAULT style. However, ALWAYS honor explicit tone requests in the user's message (e.g., 'casual tone', 'formal tone', 'friendly', 'urgent but casual'). Explicit user requests OVERRIDE the default style.\n"

        if context["calendar"]["next_event"]:
            next_event = context["calendar"]["next_event"]
            system_prompt += f"- Next event: {next_event['title']} at {next_event['start']}\n"

        # If user asked about specific person, include those emails prominently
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

            #  DIRECT RESPONSE: If user just says "email X" with no specific topic, return topics directly
            # Check if message is simple query without specific content
            is_simple_person_query = (
                person_query_match
                and not re.search(r"\b(about|regarding|re|discuss|tell|ask|say)\s+\w+", message.lower())
                and len(message.split()) <= 4  # "email ben fan" = 3 words
            )

            print(f"\n🔍 DECISION POINT:")
            print(f"   person_query_match: {bool(person_query_match)}")
            print(f"   is_simple_person_query: {is_simple_person_query}")
            print(f"   recent_topics count: {len(recent_topics)}")
            print(f"   Will use DIRECT RESPONSE: {is_simple_person_query and recent_topics}")

            if is_simple_person_query and recent_topics:
                print(f"✅ USING DIRECT RESPONSE (no AI, 100% metadata)")
                print(f"📋 DIRECT RESPONSE: Simple person query detected, using actual data directly")

                # Build response using ALL REAL metadata (no AI hallucination possible)
                direct_response = (
                    f"I found your conversations with **{person_name.title()}** ({person_email_address}):\n\n"
                )

                for i, topic in enumerate(recent_topics, 1):
                    # Clean formatting for non-technical users
                    is_calendar = topic.get("is_calendar_event", False)

                    # Parse calendar dates to human-readable format
                    timestamp = topic["timestamp"]
                    if is_calendar and "T" in str(timestamp):
                        # Parse ISO calendar date to readable format
                        try:
                            from datetime import datetime as dt

                            parsed = dt.fromisoformat(timestamp.replace("Z", "+00:00"))
                            timestamp = parsed.strftime("%a, %b %d at %I:%M %p")  # "Mon, Oct 28 at 10:00 AM"
                        except (ValueError, TypeError, AttributeError):
                            pass  # Keep original if parsing fails

                    # Better labels
                    if is_calendar:
                        type_label = "📅 Meeting"
                    else:
                        if topic.get("is_sent"):
                            type_label = "📤 You emailed"
                        else:
                            type_label = "📨 They emailed"

                    importance = " ⭐" if topic.get("is_important") or topic.get("is_starred") else ""

                    direct_response += f"{i}. **{topic['subject']}**{importance}\n"
                    direct_response += f"   {type_label} • {timestamp}\n"

                    # Clean up snippet for natural, conversational summary
                    if topic.get("snippet"):
                        import html

                        snippet = html.unescape(topic["snippet"]).strip()

                        # Remove common email boilerplate
                        boilerplate_phrases = [
                            "Dear ",
                            "I trust this email finds you",
                            "I hope this message finds you",
                            "Created via AI Assistant from message:",
                            "Best regards",
                            "Sincerely",
                            "Thank you",
                            "Thanks",
                            "Hi ",
                            "Hello ",
                            "Hey ",
                        ]
                        for phrase in boilerplate_phrases:
                            if snippet.startswith(phrase):
                                # Skip to next sentence or meaningful content
                                next_period = snippet.find(".")
                                if next_period > 0 and next_period < 100:
                                    snippet = snippet[next_period + 1 :].strip()
                                break

                        # Truncate at sentence boundary
                        if len(snippet) > 70:
                            last_period = snippet[:70].rfind(".")
                            if last_period > 30:
                                snippet = snippet[: last_period + 1]
                            else:
                                snippet = snippet[:70] + "..."

                        if snippet:  # Only show if we have content
                            direct_response += f"   💬 _{snippet}_\n"
                    direct_response += "\n"

                direct_response += f"Which topic would you like to discuss?"

                # Save assistant response to session
                if session_id and chat_session_service:
                    try:
                        chat_session_service.save_message(session_id, "assistant", direct_response)
                    except Exception as e:
                        print(f"⚠️ Failed to save assistant message: {e}")

                return jsonify(
                    {
                        "response": direct_response,
                        "actions": [],  # No actions yet - waiting for user to pick topic
                        "context": {
                            "person_email": person_email_address,
                            "person_name": person_name,
                            "topics": recent_topics,  # Store topics with thread_ids for threading option
                        },
                    }
                )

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

            system_prompt += f"**WHEN USER WANTS TO EMAIL/MEET WITH {person_name.upper()}:**\n"
            system_prompt += f"1. FIRST, identify 2-3 recent conversation topics (from list above)\n"
            system_prompt += f"2. If user's message is vague (like 'send email to {person_name}'), ASK which topic:\n"
            system_prompt += f"   - 'I found {len(recent_topics)} recent conversation topics with {person_name}:'\n"
            system_prompt += f"   - List each topic with a brief summary\n"
            system_prompt += (
                f"   - Ask: 'Which topic would you like to continue? Or would you like to start a new discussion?'\n"
            )
            system_prompt += f"   - ❌ DO NOT generate [ACTION:...] markers yet - you don't have enough context!\n"
            system_prompt += (
                f"3. If user selects a topic by NUMBER (e.g., 'topic 1', '1', 'first one') OR says 'our last convo':\n"
            )
            system_prompt += f"   - Look up that numbered topic from the list above\n"
            system_prompt += f"   - If they provide date/time (e.g., 'thursday at 8pm'), they want a CALENDAR EVENT:\n"
            system_prompt += f"     → Ask: 'What's the purpose/agenda for the meeting with {person_name}?'\n"
            system_prompt += f"     → ❌ DO NOT show [ACTION:...] yet - need meeting purpose first!\n"
            system_prompt += f"   - If NO date/time mentioned, they want to EMAIL about that topic:\n"
            system_prompt += f"     → FIRST, ask about threading: 'Would you like to:\n"
            system_prompt += f"        1. Reply in the same thread (continue this conversation)\n"
            system_prompt += f"        2. Start a new email'\n"
            system_prompt += f"     → Provide rich context from the email/conversation\n"
            system_prompt += f"       Example: 'Based on your last conversation about {{topic}}, you discussed:\n"
            system_prompt += f"                 - Point A from their message\n"
            system_prompt += f"                 - Point B that you raised\n"
            system_prompt += f"                 - Outstanding item C'\n"
            system_prompt += f"     → Then ask: 'What would you like to say?'\n"
            system_prompt += f"     → ❌ DO NOT show [ACTION:...] yet - need threading choice AND user's message!\n"
            system_prompt += (
                f"4. If user provides COMPLETE info (topic + threading choice + email content OR meeting details):\n"
            )
            system_prompt += f"   - For CALENDAR EVENT: Return [ACTION:schedule_meeting:{{title}}:{{email}}:{{datetime}}:{{duration}}]\n"
            system_prompt += (
                f"   - For EMAIL (new thread): Return [ACTION:draft_email:{person_email_address}:{{subject}}]\n"
            )
            system_prompt += f"   - For EMAIL (reply in thread): Return [ACTION:draft_email:{person_email_address}:{{subject}}:{{thread_id}}]\n"
            system_prompt += f"     → Get thread_id from the selected topic number in recent_topics list\n"
            system_prompt += f"   - ✅ NOW you have complete context - show action!\n\n"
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
        if not drafter or not drafter.client:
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
                for hist_msg in conversation_history[-10:]:
                    if hist_msg.get("role") in ["user", "assistant"]:
                        messages_for_api.append({"role": hist_msg["role"], "content": hist_msg["content"]})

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
                f"[Chat] Sending {len(messages_for_api)} messages to OpenAI (including {len(conversation_history)} history messages)"
            )

            # Track OpenAI API performance
            openai_start = time.time()
            completion = drafter.client.chat.completions.create(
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

                            title_response = drafter.client.chat.completions.create(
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
                    "error": str(e),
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
        return jsonify({"error": "Gmail not connected"}), 500

    if not drafter or not drafter.client:
        return jsonify({"error": "AI Drafter not connected"}), 500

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

        completion = drafter.client.chat.completions.create(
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
            # Handle meeting RSVP (placeholder for future implementation)
            message = f"RSVP action acknowledged (not yet implemented)"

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
    print("=" * 80)
    print("Executive AI Assistant - Web Dashboard")
    print("=" * 80)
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
