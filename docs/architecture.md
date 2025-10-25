# Architecture

## Overview

The Executive AI Assistant is designed as a modular system with clear separation of concerns:

```
┌─────────────────────────────────────────────────┐
│              UI Overlay Layer                    │
│  (Always-on panel, notifications, quick actions) │
└─────────────────┬───────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────┐
│           Core Business Logic                    │
│  ┌──────────────┐  ┌─────────────────────────┐  │
│  │ Rules Engine │  │  Learning Module        │  │
│  │ - Categorize │  │  - Track user actions   │  │
│  │ - Prioritize │  │  - Update preferences   │  │
│  │ - Route      │  │  - Improve over time    │  │
│  └──────────────┘  └─────────────────────────┘  │
└─────────────────┬───────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────┐
│              Adapter Layer                       │
│  ┌──────────────┐  ┌─────────────────────────┐  │
│  │ Email        │  │  Calendar               │  │
│  │ - Gmail      │  │  - Google Calendar      │  │
│  │ - O365       │  │  - O365 Calendar        │  │
│  └──────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

## Components

### 1. UI Overlay Layer
- **Purpose**: Persistent on-screen presence
- **Features**:
  - Status indicators (OK, Needs Review, Urgent)
  - Quick actions (Approve, Reschedule, Reply, Snooze, Archive, Delete)
  - Minimal footprint when idle
  - Expandable for details
- **Tech**: Electron (cross-platform) or native OS widgets

### 2. Core Business Logic

#### Rules Engine
- Categorizes incoming emails into buckets
- Applies urgency/importance scoring
- Enforces user-defined policies
- Handles confirmation workflows
- Located: `src/core/rules_engine.py`

#### Learning Module
- Tracks user interactions (clicks, overrides, response times)
- Updates preference weights continuously
- Maintains privacy (PII redaction)
- Exports learned preferences
- Located: `src/core/learning.py` (to be implemented)

### 3. Adapter Layer

#### Email Adapter
- Abstract interface: `EmailAdapter`
- Implementations: `GmailAdapter`, `Office365Adapter`
- Mock for testing: `MockEmailAdapter`
- Operations: read, send, delete, archive, label
- Located: `src/adapters/email_adapter.py`

#### Calendar Adapter
- Abstract interface: `CalendarAdapter`
- Implementations: `GoogleCalendarAdapter`, `Office365CalendarAdapter`
- Mock for testing: `MockCalendarAdapter`
- Operations: read events, create, update, check conflicts
- Located: `src/adapters/calendar_adapter.py`

## Data Flow

### Incoming Email Processing

```
1. Email arrives → Adapter polls/webhook receives
2. Rules Engine categorizes and scores
3. Learning Module adjusts based on user history
4. If meets notification threshold → UI displays alert
5. User takes action → Learning Module records
6. Adapter executes action (archive, reply, etc.)
7. Audit trail logs the transaction
```

### Urgent Reschedule Example

```
1. Email: "Move 4:00 PM meeting to 4:30 PM" (received 3:35 PM)
2. Rules Engine: categorize as "time_sensitive" (threshold: 60 min)
3. Calendar Adapter: check conflicts at 4:30 PM
4. UI: "Meeting moved in 25 mins. No conflicts. OK to reschedule?"
5. User: clicks "Approve"
6. Calendar Adapter: updates event
7. Email Adapter: sends confirmation reply
8. Audit trail: logs approval and actions
```

## Security & Privacy

- **Encryption**: All sensitive config stored encrypted
- **Secrets Management**: Environment variables, never hardcoded
- **PII Redaction**: Logs redact names, emails, content
- **Principle of Least Privilege**: Minimal OAuth scopes
- **Audit Trail**: Full history with timestamps and rationale
- **No Third-Party Sharing**: Data stays local or in user's approved services

## Configuration

- Environment-based: `config/.env`
- User preferences: stored in local database
- Learning data: isolated from config, exportable
- See: `docs/configuration.md` for details

## Future Extensions

- Slack/Teams integration for notifications
- Voice assistant integration (Siri, Alexa)
- Mobile app with push notifications
- Multi-user support (for EA teams)
- Integration with task management (Asana, Jira)
