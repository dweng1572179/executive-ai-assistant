# Web Dashboard - User Guide

## Overview

The Executive AI Assistant Web Dashboard provides a visual interface to:
- View categorized emails
- See upcoming calendar events
- Generate AI drafts
- Take quick actions (archive, label, send)
- Get real-time updates via WebSocket

---

## Starting the Dashboard

### Option 1: Using the start script (Recommended)
```bash
./scripts/start_dashboard.sh
```

### Option 2: Running directly
```bash
python src/api/server.py
```

The dashboard will be available at: **http://localhost:5000**

---

## Features

### 1. Email Categories

The sidebar shows 6 email categories:
- 🚨 **Urgent** - Requires immediate attention
- ⏰ **Time-Sensitive** - Has deadlines or time constraints
- ✅ **Approval Needed** - Requires approval or decision
- 📋 **FYI** - Informational only
- 📌 **Later** - Can be deferred
- 🗑️ **Spam** - Low priority or unwanted

Click any category to filter emails.

### 2. Email List

Displays emails in the selected category. Click an email to:
- View full content
- Draft an AI reply
- Archive the email
- Apply labels

### 3. Calendar Widget

Shows your next 5 upcoming calendar events with:
- Event time and date
- Event title
- Quick overview of your schedule

### 4. AI Draft Generation

When viewing an email, click **"✍️ Draft Reply"** to:
1. Automatically detect email intent (question, meeting request, approval, etc.)
2. Generate a contextual AI reply
3. Include calendar availability for meeting requests
4. Edit the draft before sending
5. Send or save as draft

**Draft Features:**
- Intent detection with confidence score
- Calendar-aware suggestions
- Editable subject and body
- Regenerate with different instructions
- One-click send or save

### 5. Real-Time Updates

The dashboard uses WebSocket for live updates:
- ✅ Email sent notifications
- 📁 Archive confirmations
- 🏷️ Label updates
- 🔄 Auto-refresh on changes

---

## API Endpoints

The backend provides a RESTful API:

### Health Check
```
GET /api/health
```
Returns server status and connected services.

### Emails
```
GET /api/emails
GET /api/emails?category=urgent
GET /api/emails/<email_id>
```

### Calendar
```
GET /api/calendar/events?days=7
GET /api/calendar/conflicts?start=<iso>&end=<iso>
GET /api/calendar/free-slots?date=<iso>&duration=30
```

### AI Drafting
```
POST /api/draft
Body: {
  "email": {...},
  "instructions": "optional custom instructions",
  "include_calendar": true
}

POST /api/draft/quick
Body: {
  "type": "approve|decline|acknowledge|need_info",
  "details": {"subject": "..."}
}
```

### Email Actions
```
POST /api/email/send
Body: {
  "to": "email@example.com",
  "subject": "...",
  "body": "...",
  "thread_id": "optional"
}

POST /api/email/<email_id>/label
Body: {"label": "Donna/Urgent"}

POST /api/email/<email_id>/archive
```

---

## WebSocket Events

### Client → Server
- `connect` - Establish connection
- `refresh_emails` - Request email refresh

### Server → Client
- `connected` - Connection confirmation
- `emails_refreshed` - New email data
- `email_sent` - Email successfully sent
- `email_labeled` - Email labeled
- `email_archived` - Email archived
- `error` - Error message

---

## Configuration

The dashboard reads from `config/.env`:

```env
# Flask Settings
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_SECRET_KEY=your-secret-key

# Gmail API
GMAIL_CLIENT_ID=...
GMAIL_CLIENT_SECRET=...
GMAIL_REFRESH_TOKEN=...

# Google Calendar API
GOOGLE_CALENDAR_CLIENT_ID=...
GOOGLE_CALENDAR_CLIENT_SECRET=...
GOOGLE_CALENDAR_REFRESH_TOKEN=...

# OpenAI
OPENAI_API_KEY=...
AI_MODEL=gpt-4
EMAIL_TONE=professional

# Rules Engine
HIGH_PRIORITY_DOMAINS=company.com,important.com
URGENT_DEADLINE_THRESHOLD=60
NOTIFY_FOR=urgent,time_sensitive,approval
```

---

## Architecture

```
src/api/
  ├── server.py           # Flask backend with API routes

src/ui/dashboard/
  ├── index.html          # Main dashboard UI
  ├── styles.css          # Styling
  └── app.js              # Frontend logic and API calls
```

**Tech Stack:**
- **Backend**: Flask + Flask-SocketIO
- **Frontend**: Vanilla JavaScript + HTML/CSS
- **Real-time**: Socket.IO WebSocket
- **APIs**: Gmail, Google Calendar, OpenAI

---

## Troubleshooting

### Dashboard won't start
- Check that `config/.env` exists and has all required credentials
- Verify Flask is installed: `pip install -r requirements.txt`
- Check port 5000 isn't already in use

### Emails not loading
- Verify Gmail credentials in `.env`
- Check Gmail API is enabled in Google Cloud Console
- Look for errors in server logs

### Calendar not showing
- Verify Calendar credentials in `.env`
- Check Google Calendar API is enabled
- Calendar connection is optional - dashboard works without it

### AI drafts failing
- Check `OPENAI_API_KEY` in `.env`
- Verify you have OpenAI API credits
- Check internet connection

### WebSocket not connecting
- Check browser console for errors
- Verify Socket.IO CDN is accessible
- Try refreshing the page

---

## Security Notes

- Dashboard runs on localhost by default
- Set `FLASK_HOST=127.0.0.1` for local-only access
- Change `FLASK_SECRET_KEY` in production
- Never commit `.env` file to git
- Use HTTPS in production with reverse proxy

---

## Next Steps

After Phase 4 (Web Dashboard), Phase 5 will add:
- Persistent UI overlay (always-on-top)
- System tray integration
- Native notifications
- Auto-start on login
- Offline mode

---

## Feedback

Found a bug or have a feature request?
Open an issue on the GitHub repository.
