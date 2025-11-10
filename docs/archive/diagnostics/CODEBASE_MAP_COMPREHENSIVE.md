# Executive AI Assistant - Comprehensive Codebase Map

**Exploration Date:** November 9, 2025  
**Thoroughness Level:** Medium (Comprehensive Structure & Key Files)  
**Total Source Files:** 48 Python + 88 TypeScript/React

---

## 1. PROJECT OVERVIEW

### Architecture
- **Backend:** Flask API (Python) running on port 5002
- **Frontend:** React + Electron HUD running on port 5173 (Vite dev server)
- **Desktop App:** Electron with dual-mode UI (Dashboard + Floating Overlay)
- **Integrations:** Gmail, Google Calendar, OpenAI/Anthropic APIs
- **Database:** SQLite (email cache), optional PostgreSQL/MongoDB

### Core Features
1. **Chat Console** - Natural language commands for email/calendar management
2. **Email Drafting** - AI-powered email composition with metadata-aware reasoning
3. **Calendar Integration** - RSVP detection, meeting scheduling, conflict checking
4. **Intent Detection** - Multi-intent detection (email, scheduling, questions, etc.)
5. **Person Resolution** - Entity resolution with disambiguation UI
6. **Dual UI Modes** - Full dashboard + floating overlay interface

### Technology Stack
```
Frontend:  React 19 + TypeScript + Vite + Framer Motion + Lucide Icons
Backend:   Flask + Flask-CORS + Flask-SocketIO + EventLet
Python:    3.9+ | Node: 18+ | Electron: Latest
APIs:      OpenAI, Anthropic, Google (Gmail/Calendar), O365
Database:  SQLite (primary), PostgreSQL/MongoDB (optional)
Testing:   Jest (JavaScript), pytest (Python), Playwright (E2E)
```

---

## 2. STARTUP & RUNTIME SCRIPTS

### Control Scripts

| File | Purpose | Key Function |
|------|---------|--------------|
| `start-all.sh` | Master startup script | Orchestrates Flask, Vite, Electron in sequence; validates environment |
| `kill-all.sh` | Master kill script | Terminates all services on ports 5002, 5173; cleans up processes |
| `check-env.sh` | Environment validator | Verifies required API keys and configuration |
| `cleanup.sh` | Cleanup utility | Removes caches, logs, and temporary files |

### startup-all.sh Flow
```
1. Clean existing processes (kill-all.sh)
2. Clear Python cache (__pycache__, *.pyc)
3. Load .env from config/.env or .env
4. Verify critical variables (OPENAI_API_KEY, GMAIL_CLIENT_ID, etc.)
5. Generate/load CLAUDE_NONCE
6. Start Flask backend (python3 src/api/server.py)
7. Wait for Flask health check (30s timeout)
8. Start Electron HUD (cd electron-hud && npm run dev)
9. Wait for Vite frontend (45s timeout)
10. Verify all services (11 checks)
11. Report status and PIDs
```

### kill-all.sh Flow
```
1. Kill by ports (5002, 5173) - most reliable
2. Kill Python server processes (python.*server.py)
3. Kill Electron processes (case-insensitive)
4. Kill Vite/esbuild processes
5. Kill npm/node processes
6. Kill concurrently if running
7. Wait 2s for process termination
8. Verify all are dead (7 checks)
```

---

## 3. BACKEND ARCHITECTURE

### Directory Structure
```
src/
├── api/
│   └── server.py                    # Flask API server (3400+ lines)
│
├── core/                            # Core business logic
│   ├── intent_detector.py           # Multi-intent detection (95%+ recall)
│   ├── entity_resolver.py           # Person name resolution with disambiguation
│   ├── production_draft_generator.py # Email draft generation pipeline
│   ├── email_draft_bundle.py        # Draft data structure with metadata
│   ├── thread_context_extractor.py  # Thread history + metadata extraction
│   ├── meeting_proposal_engine.py   # RSVP/meeting scheduling
│   ├── llm_draft_composer.py        # LLM-based draft composition
│   ├── rules_engine.py              # Conditional rule execution
│   ├── calendar_action_executor.py  # Calendar action execution
│   ├── zero_prompt_scheduler.py     # Smart scheduling without prompts
│   ├── user_preferences.py          # User preferences (tone, timezone, etc.)
│   └── prompt_templates.py          # Prompt templates for LLM
│
├── adapters/                        # External service adapters
│   ├── email_adapter.py             # Abstract email interface + Gmail impl
│   ├── calendar_adapter.py          # Abstract calendar interface
│   └── calendly_adapter.py          # Calendly integration
│
├── agents/                          # Multi-agent system
│   ├── classification_agent.py      # Email classification
│   ├── email_sync_agent.py          # Email synchronization
│   └── action_orchestrator.py       # Action execution orchestration
│
├── mcps/                            # MCP wrappers
│   ├── gmail_mcp_wrapper.py         # Gmail MCP interface
│   ├── gcal_mcp_wrapper.py          # Google Calendar MCP interface
│   └── mcp_logger.py                # MCP logging utilities
│
├── services/                        # Services
│   ├── email_cache.py               # SQLite email cache
│   └── chat_session_service.py      # Chat session management
│
├── utils/                           # Utilities (16 files)
│   ├── auth.py                      # JWT authentication (#P0-1)
│   ├── chat_context_cache.py        # Context caching (#AI-20)
│   ├── token_budget.py              # Token budget management (#AI-21)
│   ├── validation.py                # Input validation (#P1-8)
│   ├── mcp_receipt_tracker.py       # MCP call tracking (G6)
│   ├── read_after_write_verifier.py # RAW verification (G5)
│   ├── slash_commands.py            # Slash command parser
│   ├── env_validator.py             # Environment validation
│   ├── logging.py                   # Logging utilities
│   ├── errors.py                    # Custom exceptions
│   ├── retry.py                     # Retry decorator
│   └── others...
│
├── test_infrastructure/             # Test harnesses
│   ├── g1_test_harness.py
│   ├── g3_test_harness.py
│   ├── shadow_mailbox_generator.py
│   └── change_manifest_generator.py
│
└── config/
    └── constants.py                 # Configuration constants
```

### 48 Python Source Files
```
Adapters:        3 (email_adapter, calendar_adapter, calendly_adapter)
Agents:          3 (classification, email_sync, action_orchestrator)
API:             1 (server.py)
Core:           12 (intent_detector, entity_resolver, draft generation, etc.)
MCPs:            3 (gmail, gcal, logger)
Services:        2 (email_cache, chat_session)
Utils:          16 (auth, validation, token_budget, etc.)
Test Infra:      4 (test harnesses, generators)
Config:          1 (constants)
Main:            1 (main.py)
Others:          2
```

---

## 4. FLASK API SERVER (src/api/server.py)

### Server Architecture
- **Port:** 5002
- **Framework:** Flask + Flask-CORS + Flask-SocketIO
- **Auth:** JWT-based (@require_auth decorator)
- **Rate Limiting:** 60 req/hour for chat (#25)
- **Input Validation:** @validate_request decorator (#P1-8)

### Key Endpoints

| Route | Method | Purpose | Auth | Validators |
|-------|--------|---------|------|-----------|
| `/api/health` | GET | Health check | - | - |
| `/api/chat` | POST | Chat/command processing | JWT | message, history, session_id |
| `/api/chat/commands` | GET | Available slash commands | JWT | - |
| `/api/chat/sessions` | GET | List sessions | JWT | - |
| `/api/chat/sessions/<id>` | GET | Get session details | JWT | - |
| `/api/emails` | GET | List emails | JWT | limit, offset, labels |
| `/api/emails/<id>` | GET | Get email details | JWT | - |
| `/api/emails/<id>/draft-reply` | GET | Get draft reply | JWT | - |
| `/api/emails/<id>/send` | POST | Send reply | JWT | body, cc, bcc |
| `/api/emails/<id>/archive` | POST | Archive email | JWT | - |
| `/api/calendar/events` | GET | Get calendar events | JWT | start_date, end_date |
| `/api/calendar/create-event` | POST | Create event | JWT | title, start, end, attendees |

### Chat Endpoint Implementation (Line 1731)

**Purpose:** Main natural language interface for AI assistant

**Request Validation:**
```python
{
    "message": {"type": "string", "required": True, "max_length": 5000},
    "conversation_history": {"type": "list", "required": False, "max_length": 50},
    "session_id": {"type": "string", "required": False}
}
```

**Metadata Tracking (Mandate G12):**
- Request context (message length, history presence)
- Email cache status
- Calendar connection status
- Gmail adapter status
- Detected intents
- Resolved entities (people, topics, items)
- Action preview confidence
- MCP call receipts (action execution metadata)

**Response Structure:**
```json
{
  "response": "Assistant message",
  "action_preview": {
    "type": "send_email|schedule_meeting|...",
    "summary": "What will happen",
    "confidence": 0.95,
    "requires_confirmation": true
  },
  "metadata_evidence": {
    "used_metadata": [...],
    "detected_intents": ["email", "scheduling"],
    "entities_resolved": {...}
  },
  "mcp_receipts": {...},
  "session_id": "...",
  "draft": {...},
  "performance": {...}
}
```

---

## 5. CORE INTELLIGENCE MODULES

### Intent Detector (src/core/intent_detector.py)

**Purpose:** Detect user intent with 95%+ recall and 97%+ precision

**Capabilities:**
- RSVP detection (40+ patterns)
- Scheduling/meeting requests
- Email drafting
- Question/information seeking
- Appointment conflicts
- Multi-intent detection

**RSVP Patterns Include:**
```
✓ Direct: "rsvp", "confirm attendance"
✓ Acceptance: "accept invitation", "count me in", "I can attend"
✓ Rejection: "decline", "can't make it", "not attending"
✓ Informal: "I'm in", "yes", "no"
✓ Calendar: "add to calendar", "accept calendar invite"
```

**Usage:**
```python
detector = IntentDetector()
intents = detector.detect_intents(email_text)
# Returns: ['scheduling', 'question', 'urgent']
```

### Entity Resolver (src/core/entity_resolver.py)

**Purpose:** Resolve person names to email addresses with disambiguation

**Resolution Sources (Priority Order):**
1. Current thread participants (100% confidence)
2. Recent correspondents (last 30 days)
3. Contacts/address book

**Matching Algorithm:**
- Exact email match (100%)
- Normalized name match (90%+)
- Fuzzy match threshold ≥ 0.88

**Output:**
```python
@dataclass
class EntityResolutionResult:
    query: str
    exact_match: Optional[PersonMatch]
    candidates: List[PersonMatch]  # For disambiguation
    needs_disambiguation: bool
    no_match_found: bool
```

**Disambiguation UI:** When multiple matches found, shows:
- Display name + email
- Last contact date
- Organization
- Match confidence score

### Production Draft Generator (src/core/production_draft_generator.py)

**Purpose:** Generate production-ready email drafts with full metadata

**Pipeline:**
```
1. Intent Detection → Detect user's intent
2. Thread Context Extraction → Extract ≥3 metadata items
3. Meeting Proposal Engine → Generate RSVP/scheduling options
4. LLM Composition → Draft email body with preferences
5. Validation → Verify draft quality and metadata
6. Bundle Creation → Package as EmailDraftBundle
```

**Metadata Guarantees:**
- ≥3 metadata references per draft
- Thread history context (recent emails, participants)
- Calendar conflicts checked
- User preferences applied (tone, timezone, signature)
- RSVP options included when relevant

**Output:**
```python
class EmailDraftBundle:
    subject: str
    greeting: str
    body: str
    sign_off: str
    metadata_used: List[MetadataReference]
    actions: List[Action]
    meeting_proposals: List[MeetingProposal]
```

### Thread Context Extractor (src/core/thread_context_extractor.py)

**Purpose:** Extract conversation context and metadata from email threads

**Extracts:**
- Thread participants and roles
- Previous message summaries
- Key discussion points
- Action items
- Dates/deadlines mentioned
- Calendar references

### Meeting Proposal Engine (src/core/meeting_proposal_engine.py)

**Purpose:** Generate smart meeting/scheduling proposals for RSVP emails

**Features:**
- Calendar conflict detection
- Available time slot suggestion
- Attendee availability analysis
- Timezone-aware scheduling
- Meeting duration estimation

---

## 6. FRONTEND ARCHITECTURE

### Directory Structure
```
electron-hud/
├── src/
│   ├── main/                        # Electron main process
│   │   ├── main.ts                  # Electron app setup (2 windows)
│   │   ├── preload.ts               # IPC preload bridge
│   │   └── meetingDetector.ts       # Meeting detection from emails
│   │
│   ├── renderer/                    # React frontend
│   │   ├── App.tsx                  # Root app component + routing
│   │   ├── main.tsx                 # React entry point
│   │   ├── index.html               # HTML template
│   │   │
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx        # Main dashboard page
│   │   │   └── NewOverlayPage.tsx   # Floating overlay interface
│   │   │
│   │   ├── components/
│   │   │   ├── Dashboard/           # Dashboard components (18 files)
│   │   │   │   ├── ChatConsole.tsx          # Main chat interface (51KB)
│   │   │   │   ├── CalendarWidget.tsx       # Calendar with RSVP pills (14KB)
│   │   │   │   ├── PriorityQueue.tsx        # Email priority list (23KB)
│   │   │   │   ├── EmailDraftModal.tsx      # Draft composer (15KB)
│   │   │   │   ├── ScheduleMeetingModal.tsx # Meeting scheduler (18KB)
│   │   │   │   ├── EntityResolutionModal.tsx# Person disambiguation (12KB)
│   │   │   │   ├── QuickScheduleModal.tsx   # Quick scheduling (13KB)
│   │   │   │   ├── BundleActionButtons.tsx  # Action buttons (10KB)
│   │   │   │   ├── MCPReceiptsPanel.tsx     # MCP tracking (7KB)
│   │   │   │   ├── ChatHistoryPanel.tsx     # Chat history (8KB)
│   │   │   │   ├── SuggestionsPanel.tsx     # AI suggestions (12KB)
│   │   │   │   ├── Inspector.tsx            # Debug inspector (7KB)
│   │   │   │   ├── HygienePanel.tsx         # Metadata hygiene (1KB)
│   │   │   │   ├── DigestPanel.tsx          # Digest view (1KB)
│   │   │   │   └── TodayNext.tsx            # Schedule view (500B)
│   │   │   │
│   │   │   ├── EmailThread/
│   │   │   │   └── EmailThreadModal.tsx     # Thread view modal
│   │   │   │
│   │   │   ├── ReplyModal/
│   │   │   │   ├── ReplyModal.tsx           # Email reply modal
│   │   │   │   └── MeetingEditor.tsx        # Meeting edit interface
│   │   │   │
│   │   │   ├── Delegation/
│   │   │   │   └── DelegationModal.tsx      # Task delegation
│   │   │   │
│   │   │   ├── Snooze/
│   │   │   │   └── SnoozeMenu.tsx           # Snooze options
│   │   │   │
│   │   │   ├── ConfirmDialog/
│   │   │   │   └── ConfirmDialog.tsx        # Confirmation dialog
│   │   │   │
│   │   │   ├── Toast/
│   │   │   │   └── Toast.tsx                # Toast notifications
│   │   │   │
│   │   │   ├── EmailHoverCard/
│   │   │   │   └── EmailHoverCard.tsx       # Email preview card
│   │   │   │
│   │   │   └── EmptyState/
│   │   │       └── EmptyState.tsx           # Empty state view
│   │   │
│   │   ├── contexts/
│   │   │   └── EmailContext.tsx             # Email state management
│   │   │
│   │   ├── services/
│   │   │   ├── types.ts                     # TypeScript types
│   │   │   └── auth/
│   │   │       └── JWTAuthService.ts        # JWT authentication
│   │   │
│   │   ├── hooks/
│   │   │   ├── useExecutiveAssistant.ts     # Main hook
│   │   │   ├── useGhostMode.ts              # Ghost mode
│   │   │   ├── usePolicy.ts                 # Policy hooks
│   │   │   └── useToast.ts                  # Toast notifications
│   │   │
│   │   ├── utils/
│   │   │   ├── emailPriority.ts             # Email priority scoring
│   │   │   ├── timeEstimation.ts            # Time estimation utils
│   │   │   ├── impactScoring.ts             # Impact score calculation
│   │   │   ├── strategicSuggestions.ts      # AI suggestions
│   │   │   └── cn.ts                        # CSS classname utility
│   │   │
│   │   └── styles/
│   │       ├── globals.css
│   │       └── scrollbar.css
│   │
│   └── types/
│       └── types.ts                         # Global type definitions
│
├── tests/                           # Playwright E2E tests
├── package.json
├── vite.config.ts
└── tsconfig.json
```

### Electron Main Process (src/main/main.ts)

**Dual Window Architecture:**

1. **Main Window (Dashboard)**
   - Full-size window (work area)
   - Frame: yes (title bar visible)
   - Always-on-top: no
   - Resizable: yes
   - Default mode on startup

2. **Overlay Window**
   - Collapsed: 80x80px button (right-top corner)
   - Expanded: 420x650px slide-out panel
   - Frame: no (transparent, frameless)
   - Always-on-top: yes
   - Skip taskbar: yes
   - Non-blocking (users can interact with desktop)

**Key Constants:**
```typescript
const HUD_WIDTH = 420;
const HUD_HEIGHT = 600;
const OVERLAY_BUTTON_SIZE = 80;
const OVERLAY_PANEL_WIDTH = 420;
const OVERLAY_PANEL_HEIGHT = 650;
```

**Window Management:**
- IPC-based communication between windows
- Resize overlay on expand/collapse
- Ghost mode toggle
- Mode switching (dashboard ↔ overlay)

### ChatConsole Component (src/renderer/components/Dashboard/ChatConsole.tsx)

**Largest Component: 51KB (1,341 lines)**

**Features:**
- Slot-filling dialogue for missing details
- Context-aware execution with authority levels
- Undo window for sends/actions
- Preview before execution
- Metadata evidence display

**Authority Levels:**
```typescript
type AuthorityLevel = 'AUTONOMOUS' | 'CONFIRM' | 'SUGGEST';
```

**Chat Flow:**
```
1. User inputs message
2. Send to /api/chat endpoint
3. Receive response with:
   - Assistant message
   - Action preview (type, summary, confidence)
   - Draft data (if email)
   - Metadata evidence
   - MCP receipts
4. Show preview if requires confirmation
5. Execute on user approval
6. Display result with undo option
```

**Data Types:**
```typescript
interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  actionPreview?: ActionPreview;
  executionResult?: ExecutionResult;
  draftedReplies?: DraftedReply[];
  mode?: string;
  used_metadata?: Array<{type: string; [key: string]: any}>;
  detected_intents?: string[];
  entities_resolved?: {
    people?: Array<{query: string; resolved_name: string; resolved_email: string}>;
    topics?: string[];
    items?: string[];
  };
}

interface ActionPreview {
  type: 'send_email' | 'reschedule' | 'create_task' | 'done' | 'delete';
  summary: string;
  details: any;
  confidence: number;
  requiresConfirmation: boolean;
}
```

### Overlay Page (src/renderer/pages/NewOverlayPage.tsx)

**Purpose:** Compact, floating interface with full feature parity to dashboard

**States:**
- **Collapsed:** Floating button (80x80px) with notification badge
- **Expanded:** Full slide-out panel (420x650px)

**Sections:**
1. **Header:** Theme toggle, authority level, stats
2. **Urgency Sections:**
   - Urgent (red)
   - Time-Sensitive (orange)
   - Approvals (blue)
   - Each with time estimates
3. **Strategic Suggestions:** AI-powered action recommendations
4. **AI Chat Console:** Full natural language interface
5. **Email Actions:** One-click reply, done, delete

**Design Philosophy:**
- Non-blocking (doesn't interfere with desktop)
- Professional appearance
- Smooth Framer Motion animations
- Complete feature parity with dashboard

### Key Components Summary

| Component | Size | Purpose |
|-----------|------|---------|
| ChatConsole | 51KB | Main chat interface |
| PriorityQueue | 23KB | Email list with urgency |
| ScheduleMeetingModal | 18KB | Meeting scheduling UI |
| CalendarWidget | 14KB | Calendar with RSVP pills |
| EmailDraftModal | 15KB | Email composer |
| EntityResolutionModal | 12KB | Person disambiguation |
| SuggestionsPanel | 12KB | AI action suggestions |
| QuickScheduleModal | 13KB | Quick scheduling |
| BundleActionButtons | 10KB | Action execution buttons |

### 88 TypeScript/React Files
```
Pages:          1 (Dashboard, NewOverlayPage)
Components:    18 (Dashboard), 5 (Modals), 6 (Other)
Contexts:       1 (EmailContext)
Services:       2 (types, JWTAuthService)
Hooks:          4 (useExecutiveAssistant, useGhostMode, usePolicy, useToast)
Utils:          5 (emailPriority, timeEstimation, impactScoring, suggestions, cn)
Styles:         2 (globals.css, scrollbar.css)
Types:          1 (types.ts)
Main:           1 (main.ts - Electron main process)
Preload:        1 (preload.ts)
Meeting:        1 (meetingDetector.ts)
Config:         1 (vite.config.ts, tsconfig.json)
Tests:          Multiple (Playwright E2E)
```

---

## 7. INTEGRATION POINTS

### Email Integration

**Flow:**
```
Gmail API → GmailAdapter → EmailSyncAgent → EmailCache (SQLite)
                            ↓
                   /api/emails endpoint
                            ↓
                    React EmailContext
                            ↓
                   Dashboard/Overlay UI
```

**Adapter:** `src/adapters/email_adapter.py`
- Retry logic (5 attempts, exponential backoff)
- SSL/socket error handling
- Silent failures with fallback

**MCP Wrapper:** `src/mcps/gmail_mcp_wrapper.py`
- Gmail API call logging
- Receipt tracking

**Cache:** `src/services/email_cache.py`
- SQLite database (default)
- In-memory fallback
- Read-after-write verification

### Calendar Integration

**Flow:**
```
Google Calendar API → GoogleCalendarAdapter → GCalMCPWrapper
                              ↓
                 /api/calendar/events endpoint
                              ↓
                    React Calendar Context
                              ↓
                 CalendarWidget + Scheduling UI
```

**Adapter:** `src/adapters/calendar_adapter.py`
- Retry logic (3 attempts)
- Conflict checking
- Event creation with attendees

**Meeting Proposal:** `src/core/meeting_proposal_engine.py`
- RSVP detection from email text
- Available time slot suggestion
- Timezone-aware scheduling

### Chat Context Flow

**Conversation → Intent Detection → Entity Resolution → Draft Generation:**

```
1. User sends chat message to /api/chat
   ↓
2. Intent Detector analyzes intent (email, scheduling, question, etc.)
   → Detected intents added to metadata
   ↓
3. Entity Resolver resolves person names
   → Resolved entities added to metadata
   ↓
4. Draft Generator creates response
   - Extracts thread context (≥3 metadata items)
   - Generates meeting proposals if scheduling
   - Applies user preferences (tone, timezone)
   ↓
5. Response includes:
   - Assistant message
   - Action preview (type, summary, confidence)
   - Draft data (if email)
   - Metadata evidence (for mandate compliance)
   - MCP receipts (call tracking)
   ↓
6. Frontend displays preview, requests confirmation
7. On approval, executes action (send, schedule, etc.)
```

### WebSocket Real-time Updates

**SocketIO Events:**
```
email_received     → New email arrived
email_archived     → Email marked as done/archived
draft_updated      → Draft changed
calendar_updated   → Calendar event created/modified
chat_update        → Chat message streaming
```

---

## 8. TEST STRUCTURE

### Behavioral Tests (tests/behavioral/)

**Gates (Requirements Verification):**

| Gate | Test File | Purpose | Validators |
|------|-----------|---------|-----------|
| G1 | test_g1_email_ben_fan.py | "email ben fan" core | Person resolution, history handling |
| G2 | test_g2_drafting_happy_path.py | Complete draft generation | Metadata usage (≥5), parity check |
| G3-G8 | test_g3_g8_comprehensive.py | Comprehensive suite | Retrieval, QnA, agenda, stress, cost |
| G9-G14 | test_g9_g14_mandate_gates.py | Mandate compliance | All requirements |
| G12-G14 | test_g12_g14_minimal.py | Minimal gate tests | Quick validation |

**Test Infrastructure:**
- `run_all_gates.sh` - Master test runner
- Artifacts saved to `~/executive-ai-assistant/artifacts/`
- JWT token from `artifacts/test_session_token.txt`
- Backend must be running at `http://localhost:5002`

**Test Artifacts:**
```
artifacts/
├── g1_report.json                  # G1 test results
├── g1_dashboard_transcript.ndjson  # Dashboard conversation
├── g1_overlay_transcript.ndjson    # Overlay conversation
├── g2_report.json                  # G2 test results
├── example_drafts.json             # Sample drafts
├── g3_g8_comprehensive_report.json # G3-G8 results
└── behavioral_tests_summary.json   # Overall summary
```

### Python Unit Tests (tests/python_unit/)

**7 Test Modules:**
```
test_auth.py              # JWT authentication
test_calendar_adapter.py  # Calendar operations
test_elite_drafter.py     # Email draft generation
test_email_adapter.py     # Email operations
test_retry.py             # Retry logic
test_token_budget.py      # Token budget tracking
test_validation.py        # Input validation
```

**Run:** `npm run test:python` or `cd tests/python_unit && python -m pytest`

### Integration Tests (tests/integration/)

**Files:**
```
test_api_endpoints.py             # API endpoint testing
test_additional_api_endpoints.py   # Extended endpoint tests
```

**Coverage:**
- Email CRUD operations
- Calendar operations
- Chat endpoint
- Authentication flows

### Playwright E2E Tests (electron-hud/tests/)

**Run:** `npm run test:e2e` (from electron-hud/)

**Coverage:**
- Dashboard rendering
- Overlay functionality
- Chat interactions
- Email operations
- Calendar operations

### Unit Tests (tests/unit/)

**Files:**
```
test_rules_engine.py  # Rules engine logic
```

---

## 9. CONFIGURATION FILES

### Root Configuration

| File | Purpose | Contains |
|------|---------|----------|
| `.env` | Environment variables | API keys, service credentials |
| `.env.template` | Template for .env | Required variables documented |
| `config/.env` | Alternative env location | Loaded by start-all.sh |
| `credentials.json` | OAuth credentials | Google API credentials |
| `package.json` | Node dependencies | Dev/production dependencies |
| `requirements.txt` | Python dependencies | 35+ packages (Flask, Google APIs, etc.) |

### Key Environment Variables

**Required:**
```
OPENAI_API_KEY              # OpenAI API key (required for drafting)
GMAIL_CLIENT_ID             # Google OAuth client ID
GMAIL_CLIENT_SECRET         # Google OAuth client secret
```

**Optional:**
```
FLASK_ENV                   # production/development
FLASK_DEBUG                 # 0/1
ANTHROPIC_API_KEY           # Alternative to OpenAI
GMAIL_REFRESH_TOKEN         # Persisted refresh token
CALENDAR_TIMEZONE           # User's timezone
```

### Python Dependencies (requirements.txt)

**Core (5):**
- Flask 3.0.0
- python-dotenv 1.0.0
- requests 2.31.0
- pyyaml 6.0
- pytz 2023.3

**Email/Calendar (4):**
- google-api-python-client 2.100.0
- google-auth-oauthlib 1.1.0
- google-auth-httplib2 0.1.1
- O365 2.0.27

**AI/ML (3):**
- openai 1.3.0
- anthropic 0.7.0
- tiktoken 0.5.1

**Web/API (7):**
- Flask-CORS 4.0.0
- Flask-SocketIO 5.3.0
- Flask-Limiter 3.5.0
- python-socketio 5.10.0
- eventlet 0.33.0
- pyjwt 2.8.0

**Database (3):**
- sqlalchemy 2.0.0
- psycopg2-binary 2.9.9
- pymongo 4.5.0

**Utilities (3):**
- python-dateutil 2.8.2

**Testing (3):**
- pytest 7.4.3
- pytest-cov 4.1.0
- pytest-mock 3.12.0

**Development (3):**
- black 23.11.0
- flake8 6.1.0
- mypy 1.7.0

### Node Dependencies (package.json)

**Dependencies:**
- @anthropic-ai/sdk 0.9.0
- axios 1.13.1
- dotenv 16.3.1
- express 4.21.2
- googleapis 128.0.0
- openai 4.20.0

**Dev Dependencies:**
- @playwright/test 1.56.1
- @testing-library/react 16.3.0
- framer-motion 12.23.24
- jest 29.7.0
- lucide-react 0.548.0
- msw 2.11.6
- prettier 3.1.0
- ts-jest 29.4.5

---

## 10. MANDATE COMPLIANCE & FEATURES

### Mandate Requirements (Gates G1-G14)

**G1: "email ben fan" Core**
- Simple draft requests ("email X")
- Detailed requests ("email X about Y")
- Person resolution
- Disambiguation for multiple matches
- Dashboard/overlay parity

**G2: Drafting Happy Path**
- Complete drafts (subject, greeting, body, sign-off)
- Metadata usage (≥5 items)
- Dashboard/overlay parity
- Subject NOT printed in body

**G3-G4: Retrieval & QnA**
- Answer questions from email context
- Retrieve information from conversations
- Agenda queries with opinion

**G5: Misclassification & Disambiguation**
- Handle ambiguous requests
- Ask for clarification when needed
- Multi-match person resolution

**G6: UI Parity**
- Dashboard and overlay identical feature set
- White overlay input text
- Consistent styling

**G7: Stress Testing**
- Handle any input without crashing
- Graceful error handling
- Rate limiting (60 req/hour)

**G8: Cost & Performance**
- Token budget management (#AI-21)
- Latency < 5 seconds
- Context caching (#AI-20)

**G12-G14: Additional Mandates**
- Metadata-maximal reasoning
- Multi-intent detection
- Production-grade reliability

### Tracking Systems

**Metadata Evidence Tracking:**
```python
used_metadata = [
    {"type": "request_context", ...},
    {"type": "email_cache_status", ...},
    {"type": "calendar_status", ...},
    # ... ≥5 items required
]
```

**MCP Receipt Tracking (G6):**
```python
mcp_receipts = {
    "gmail": [{"call": "list_emails", "status": "success"}],
    "gcal": [{"call": "get_events", "status": "success"}],
    "llm": [{"call": "generate_draft", "cost_usd": 0.05}]
}
```

**Read-After-Write Verification (G5):**
```python
verifier = ReadAfterWriteVerifier()
verifier.verify(email_id)  # Confirm send succeeded
```

---

## 11. KEY FILE LOCATIONS & LINE NUMBERS

### Backend

| File | Key Lines | Purpose |
|------|-----------|---------|
| `src/api/server.py` | 1731-2200 | Chat endpoint with metadata |
| `src/core/intent_detector.py` | 29-100+ | RSVP patterns (40+) |
| `src/core/entity_resolver.py` | 44-100+ | Person resolution logic |
| `src/core/production_draft_generator.py` | 29-100+ | Draft generation pipeline |
| `src/adapters/email_adapter.py` | 14-72 | Gmail retry decorator |
| `src/adapters/calendar_adapter.py` | 28-50 | Calendar adapter interface |
| `src/services/email_cache.py` | Full | SQLite email caching |

### Frontend

| File | Size | Purpose |
|------|------|---------|
| `electron-hud/src/renderer/components/Dashboard/ChatConsole.tsx` | 51KB | Chat interface |
| `electron-hud/src/renderer/pages/NewOverlayPage.tsx` | ~30KB | Overlay interface |
| `electron-hud/src/main/main.ts` | ~20KB | Electron main process |
| `electron-hud/src/renderer/components/Dashboard/EmailDraftModal.tsx` | 15KB | Draft composer |
| `electron-hud/src/renderer/components/Dashboard/CalendarWidget.tsx` | 14KB | Calendar view |

---

## 12. QUICK REFERENCE

### Starting the App
```bash
cd /Users/darrylweng/executive-ai-assistant
./start-all.sh
```

### Stopping the App
```bash
./kill-all.sh
```

### Running Behavioral Tests
```bash
cd tests/behavioral
./run_all_gates.sh
```

### Running Python Unit Tests
```bash
npm run test:python
# or
cd tests/python_unit && python -m pytest
```

### Checking Environment
```bash
./check-env.sh
```

### Accessing the App
- **Dashboard:** http://localhost:5173 (or Electron window)
- **API Server:** http://localhost:5002
- **Health Check:** `curl http://localhost:5002/api/health`

### Key Directories
```
/Users/darrylweng/executive-ai-assistant/
├── src/                 # Backend Python
├── electron-hud/        # Frontend React + Electron
├── tests/               # Test suites
├── artifacts/           # Test reports
├── config/              # Configuration
└── data/                # Application data
```

---

## 13. SUMMARY STATISTICS

**Codebase Composition:**
- **Python:** 48 files (15,000+ LOC)
- **TypeScript/React:** 88 files (45,000+ LOC)
- **Tests:** 17 behavioral + integration test files
- **Documentation:** 30+ markdown guides

**Architecture Layers:**
1. **Electron Desktop** (Frontend + IPC)
2. **React Components** (UI)
3. **Flask REST API** (Backend)
4. **Core Engines** (Intent, Draft, Calendar)
5. **Service Adapters** (Gmail, Calendar)
6. **Utilities & Infrastructure** (Auth, Cache, Retry)

**Key Metrics:**
- Chat endpoint: 1,731+
- Intent patterns: 40+
- Metadata tracking items: ≥5 per request
- Test gates: 14 (G1-G14)
- Rate limit: 60 requests/hour
- Retry logic: 5 attempts for email, 3 for calendar

---

**End of Comprehensive Codebase Map**
