#!/usr/bin/env python3
"""
Flask API Server for Executive AI Assistant

Provides RESTful API endpoints for:
- Email categorization and management
- Calendar events and conflict checking
- AI draft generation
- Real-time updates via WebSocket
"""

import os
import sys
import time
from pathlib import Path
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    from src.adapters.email_adapter import GmailAdapter
    from src.adapters.calendar_adapter import GoogleCalendarAdapter
    from src.core.rules_engine import RulesEngine
    from src.core.ai_drafter import AIDrafter
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Run: pip install -r requirements.txt")
    sys.exit(1)

# Load environment variables
env_path = project_root / "config" / ".env"
load_dotenv(env_path)

# Initialize Flask app
app = Flask(__name__, static_folder='../ui/dashboard')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
CORS(app)  # Enable CORS for frontend requests

# Initialize SocketIO for real-time updates
socketio = SocketIO(app, cors_allowed_origins="*")

# Global adapters (initialized on startup)
gmail = None
calendar = None
rules_engine = None
drafter = None

# Simple cache to reduce API calls (cache for 5 seconds for near-real-time updates)
email_cache = {'data': None, 'timestamp': 0}
CACHE_DURATION = 5  # seconds


def invalidate_email_cache():
    """Invalidate email cache to force refresh on next request."""
    global email_cache
    email_cache = {'data': None, 'timestamp': 0}


def initialize_adapters():
    """Initialize all adapters on server startup."""
    global gmail, calendar, rules_engine, drafter

    print("Initializing adapters...")

    # Gmail
    gmail = GmailAdapter(
        client_id=os.getenv('GMAIL_CLIENT_ID'),
        client_secret=os.getenv('GMAIL_CLIENT_SECRET'),
        refresh_token=os.getenv('GMAIL_REFRESH_TOKEN')
    )
    if not gmail.connect():
        print("⚠️  Warning: Gmail connection failed")

    # Calendar
    calendar = GoogleCalendarAdapter(
        client_id=os.getenv('GOOGLE_CALENDAR_CLIENT_ID'),
        client_secret=os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET'),
        refresh_token=os.getenv('GOOGLE_CALENDAR_REFRESH_TOKEN')
    )
    if not calendar.connect():
        print("⚠️  Warning: Calendar connection failed")

    # Rules Engine
    rules_config = {
        'high_priority_domains': os.getenv('HIGH_PRIORITY_DOMAINS', 'company.com').split(','),
        'urgent_deadline_threshold': int(os.getenv('URGENT_DEADLINE_THRESHOLD', 60)),
        'notify_for': os.getenv('NOTIFY_FOR', 'urgent,time_sensitive,approval').split(','),
        'trusted_contacts': []
    }
    rules_engine = RulesEngine(rules_config)

    # AI Drafter
    drafter = AIDrafter(
        api_key=os.getenv('OPENAI_API_KEY'),
        model=os.getenv('AI_MODEL', 'gpt-4'),
        tone=os.getenv('EMAIL_TONE', 'professional')
    )
    if not drafter.connect():
        print("⚠️  Warning: AI Drafter connection failed")

    print("✓ Adapters initialized")


# ============================================================================
# API Routes
# ============================================================================

@app.route('/')
def index():
    """Serve the dashboard UI."""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/api/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'services': {
            'gmail': gmail.connected if gmail else False,
            'calendar': calendar.connected if calendar else False,
            'ai_drafter': drafter.client is not None if drafter else False
        }
    })


@app.route('/api/emails')
def get_emails():
    """Get categorized emails (with 30-second cache)."""
    if not gmail or not gmail.connected:
        return jsonify({'error': 'Gmail not connected'}), 500

    limit = request.args.get('limit', 50, type=int)
    category = request.args.get('category', None)

    try:
        # Check cache freshness
        current_time = time.time()
        cache_age = current_time - email_cache['timestamp']

        # Use cache if fresh (< 30 seconds old)
        if email_cache['data'] and cache_age < CACHE_DURATION:
            categorized = email_cache['data']
        else:
            # Fetch fresh emails
            emails = gmail.get_unread_emails(limit=limit)

            # Categorize
            categorized = {}
            for email in emails:
                cat = rules_engine.categorize_email(email)
                if cat not in categorized:
                    categorized[cat] = []
                categorized[cat].append(email)

            # Update cache
            email_cache['data'] = categorized
            email_cache['timestamp'] = current_time

        # Filter by category if requested
        if category:
            emails = categorized.get(category, [])
            return jsonify({
                'category': category,
                'count': len(emails),
                'emails': emails
            })

        # Return all categorized
        total_emails = sum(len(emails_list) for emails_list in categorized.values())
        return jsonify({
            'total': total_emails,
            'categories': {
                cat: len(emails_list)
                for cat, emails_list in categorized.items()
            },
            'emails': categorized
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/emails/<email_id>')
def get_email(email_id):
    """Get a specific email by ID."""
    if not gmail or not gmail.connected:
        return jsonify({'error': 'Gmail not connected'}), 500

    try:
        # In production, would fetch specific email
        # For now, search in unread emails
        emails = gmail.get_unread_emails(limit=100)
        email = next((e for e in emails if e['id'] == email_id), None)

        if not email:
            return jsonify({'error': 'Email not found'}), 404

        # Add category
        email['category'] = rules_engine.categorize_email(email)

        return jsonify(email)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/calendar/events')
def get_calendar_events():
    """Get calendar events."""
    if not calendar or not calendar.connected:
        return jsonify({'error': 'Calendar not connected'}), 500

    try:
        # Get date range from query params
        days = request.args.get('days', 7, type=int)
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)

        events = calendar.get_events(start_date, end_date)

        return jsonify({
            'start': start_date.isoformat(),
            'end': end_date.isoformat(),
            'count': len(events),
            'events': events
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/calendar/conflicts')
def check_conflicts():
    """Check for calendar conflicts."""
    if not calendar or not calendar.connected:
        return jsonify({'error': 'Calendar not connected'}), 500

    try:
        # Get time range from query params
        start_str = request.args.get('start')
        end_str = request.args.get('end')

        if not start_str or not end_str:
            return jsonify({'error': 'start and end parameters required'}), 400

        start = datetime.fromisoformat(start_str)
        end = datetime.fromisoformat(end_str)

        conflicts = calendar.check_conflicts(start, end)

        return jsonify({
            'start': start_str,
            'end': end_str,
            'has_conflicts': len(conflicts) > 0,
            'count': len(conflicts),
            'conflicts': conflicts
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/calendar/free-slots')
def get_free_slots():
    """Get free time slots."""
    if not calendar or not calendar.connected:
        return jsonify({'error': 'Calendar not connected'}), 500

    try:
        # Get parameters
        date_str = request.args.get('date')
        duration = request.args.get('duration', 30, type=int)

        if not date_str:
            # Default to tomorrow
            date = datetime.now() + timedelta(days=1)
        else:
            date = datetime.fromisoformat(date_str)

        free_slots = calendar.get_free_slots(date, duration_minutes=duration)

        return jsonify({
            'date': date.isoformat(),
            'duration_minutes': duration,
            'count': len(free_slots),
            'slots': [
                {
                    'start': slot['start'].isoformat(),
                    'end': slot['end'].isoformat(),
                    'duration_minutes': slot['duration_minutes']
                }
                for slot in free_slots
            ]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/draft', methods=['POST'])
def draft_reply():
    """Generate AI draft for an email."""
    if not drafter or not drafter.client:
        return jsonify({'error': 'AI Drafter not connected'}), 500

    try:
        data = request.json
        email = data.get('email')
        custom_instructions = data.get('instructions', '')
        include_calendar = data.get('include_calendar', False)

        if not email:
            return jsonify({'error': 'email object required'}), 400

        # Get calendar availability if requested
        availability = None
        if include_calendar and calendar and calendar.connected:
            tomorrow = datetime.now() + timedelta(days=1)
            availability = calendar.get_free_slots(tomorrow, duration_minutes=30)[:3]

        # Generate draft
        draft = drafter.draft_reply(
            email=email,
            calendar_availability=availability,
            custom_instructions=custom_instructions
        )

        return jsonify(draft)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/draft/quick', methods=['POST'])
def quick_response():
    """Get a quick response template."""
    if not drafter:
        return jsonify({'error': 'AI Drafter not initialized'}), 500

    try:
        data = request.json
        response_type = data.get('type')
        details = data.get('details', {})

        if not response_type:
            return jsonify({'error': 'type required'}), 400

        response = drafter.draft_quick_response(response_type, details)

        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/email/send', methods=['POST'])
def send_email():
    """Send an email."""
    if not gmail or not gmail.connected:
        return jsonify({'error': 'Gmail not connected'}), 500

    try:
        data = request.json
        to = data.get('to')
        subject = data.get('subject')
        body = data.get('body')
        thread_id = data.get('thread_id')

        if not all([to, subject, body]):
            return jsonify({'error': 'to, subject, and body required'}), 400

        success = gmail.send_email(to, subject, body, thread_id)

        if success:
            # Invalidate cache for immediate UI update
            invalidate_email_cache()
            # Emit WebSocket event
            socketio.emit('email_sent', {'to': to, 'subject': subject})
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'Failed to send email'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/email/<email_id>/label', methods=['POST'])
def label_email(email_id):
    """Apply label to an email."""
    if not gmail or not gmail.connected:
        return jsonify({'error': 'Gmail not connected'}), 500

    try:
        data = request.json
        label = data.get('label')

        if not label:
            return jsonify({'error': 'label required'}), 400

        success = gmail.label_email(email_id, label)

        if success:
            # Invalidate cache for immediate UI update
            invalidate_email_cache()
            socketio.emit('email_labeled', {'email_id': email_id, 'label': label})
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'Failed to label email'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/email/<email_id>/archive', methods=['POST'])
def archive_email(email_id):
    """Archive an email."""
    if not gmail or not gmail.connected:
        return jsonify({'error': 'Gmail not connected'}), 500

    try:
        success = gmail.archive_email(email_id)

        if success:
            # Invalidate cache for immediate UI update
            invalidate_email_cache()
            socketio.emit('email_archived', {'email_id': email_id})
            return jsonify({'success': True})
        else:
            return jsonify({'error': 'Failed to archive email'}), 500

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ============================================================================
# WebSocket Events
# ============================================================================

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    print('Client connected')
    emit('connected', {'status': 'ok'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnect."""
    print('Client disconnected')


@socketio.on('refresh_emails')
def handle_refresh_emails():
    """Handle refresh emails request."""
    try:
        if gmail and gmail.connected:
            emails = gmail.get_unread_emails(limit=50)
            categorized = {}
            for email in emails:
                cat = rules_engine.categorize_email(email)
                if cat not in categorized:
                    categorized[cat] = []
                categorized[cat].append(email)

            emit('emails_refreshed', {
                'total': len(emails),
                'categories': categorized
            })
    except Exception as e:
        emit('error', {'message': str(e)})


# ============================================================================
# Static File Serving (must be LAST to not interfere with API routes)
# ============================================================================

@app.route('/<path:filename>')
def serve_static_files(filename):
    """Serve static files (CSS, JS, images)."""
    # Only serve if not an API route
    if not filename.startswith('api/'):
        try:
            return send_from_directory(app.static_folder, filename)
        except:
            pass
    return jsonify({'error': 'Not found'}), 404


# ============================================================================
# Main
# ============================================================================

def main():
    """Run the Flask server."""
    print("=" * 80)
    print("Executive AI Assistant - Web Dashboard")
    print("=" * 80)
    print()

    # Initialize adapters
    initialize_adapters()

    # Start server
    port = int(os.getenv('FLASK_PORT', 5000))
    host = os.getenv('FLASK_HOST', '0.0.0.0')

    print()
    print(f"🌐 Starting server at http://{host}:{port}")
    print("=" * 80)
    print()

    socketio.run(app, host=host, port=port, debug=True)


if __name__ == '__main__':
    main()
