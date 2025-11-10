# Executive AI Assistant - Quick Reference Guide

**Complete Codebase Exploration - November 9, 2025**

This document provides quick access to the most important files and entry points.

---

## Quick Start

### Starting the App
```bash
cd /Users/darrylweng/executive-ai-assistant
./start-all.sh
```

### Stopping the App
```bash
./kill-all.sh
```

### Running Tests
```bash
# Behavioral tests (G1-G14)
cd tests/behavioral && ./run_all_gates.sh

# Python unit tests
npm run test:python

# E2E tests
cd electron-hud && npm run test:e2e
```

### Accessing the App
- **Frontend:** http://localhost:5173
- **API Server:** http://localhost:5002
- **Health Check:** curl http://localhost:5002/api/health

---

## Core Entry Points

### Backend

| File | Purpose | Lines |
|------|---------|-------|
| `/Users/darrylweng/executive-ai-assistant/src/api/server.py` | Flask API server | 3400+ |
| `/Users/darrylweng/executive-ai-assistant/src/api/server.py:1731` | Chat endpoint | Main handler |
| `/Users/darrylweng/executive-ai-assistant/src/main.py` | Application entry | Setup |

### Frontend

| File | Purpose | Size |
|------|---------|------|
| `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/App.tsx` | React root | Entry |
| `/Users/darrylweng/executive-ai-assistant/electron-hud/src/main/main.ts` | Electron main | 2 windows |
| `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/components/Dashboard/ChatConsole.tsx` | Chat UI | 51KB |
| `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/pages/NewOverlayPage.tsx` | Overlay UI | 30KB |

---

## Key Features & Where They Live

### Chat Console
- **Frontend:** `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/components/Dashboard/ChatConsole.tsx`
- **Backend:** `/Users/darrylweng/executive-ai-assistant/src/api/server.py:1731` (chat endpoint)
- **Integration:** Metadata tracking, action previews, draft generation

### Email Drafting
- **Generator:** `/Users/darrylweng/executive-ai-assistant/src/core/production_draft_generator.py`
- **Intent Detection:** `/Users/darrylweng/executive-ai-assistant/src/core/intent_detector.py`
- **Context Extraction:** `/Users/darrylweng/executive-ai-assistant/src/core/thread_context_extractor.py`
- **LLM Composition:** `/Users/darrylweng/executive-ai-assistant/src/core/llm_draft_composer.py`

### Person Resolution
- **Entity Resolver:** `/Users/darrylweng/executive-ai-assistant/src/core/entity_resolver.py`
- **Disambiguation UI:** `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/components/Dashboard/EntityResolutionModal.tsx`

### Calendar Integration
- **Adapter:** `/Users/darrylweng/executive-ai-assistant/src/adapters/calendar_adapter.py`
- **MCP Wrapper:** `/Users/darrylweng/executive-ai-assistant/src/mcps/gcal_mcp_wrapper.py`
- **Widget:** `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/components/Dashboard/CalendarWidget.tsx`
- **Meeting Engine:** `/Users/darrylweng/executive-ai-assistant/src/core/meeting_proposal_engine.py`

### Email Management
- **Adapter:** `/Users/darrylweng/executive-ai-assistant/src/adapters/email_adapter.py`
- **MCP Wrapper:** `/Users/darrylweng/executive-ai-assistant/src/mcps/gmail_mcp_wrapper.py`
- **Cache:** `/Users/darrylweng/executive-ai-assistant/src/services/email_cache.py`
- **Sync Agent:** `/Users/darrylweng/executive-ai-assistant/src/agents/email_sync_agent.py`

### Intent Detection
- **Module:** `/Users/darrylweng/executive-ai-assistant/src/core/intent_detector.py`
- **Patterns:** 40+ RSVP patterns, multi-intent support
- **Accuracy:** 95%+ recall, 97%+ precision

---

## Project Structure

```
/Users/darrylweng/executive-ai-assistant/
├── src/                              # Backend (48 Python files)
│   ├── api/server.py                 # Flask server (3400+ lines)
│   ├── core/                         # Intelligence (12 modules)
│   ├── adapters/                     # Gmail, Calendar, Calendly
│   ├── agents/                       # Email sync, classification
│   ├── mcps/                         # MCP wrappers
│   ├── services/                     # Email cache, sessions
│   ├── utils/                        # Auth, validation, retry, etc.
│   └── test_infrastructure/          # Test harnesses
│
├── electron-hud/                     # Frontend (88 TypeScript files)
│   ├── src/main/                     # Electron main process
│   ├── src/renderer/                 # React frontend
│   │   ├── components/Dashboard/     # Dashboard (18 components)
│   │   ├── pages/                    # Dashboard & Overlay
│   │   ├── hooks/                    # Custom hooks
│   │   ├── utils/                    # Utilities
│   │   └── contexts/                 # State management
│   └── tests/                        # Playwright E2E
│
├── tests/                            # Test suites
│   ├── behavioral/                   # Gates G1-G14
│   ├── python_unit/                  # Python unit tests
│   ├── integration/                  # API integration
│   ├── e2e/                          # End-to-end
│   └── component/                    # Component tests
│
├── config/                           # Configuration
├── data/                             # Application data
├── artifacts/                        # Test reports & artifacts
├── start-all.sh                      # Master startup
├── kill-all.sh                       # Master shutdown
├── check-env.sh                      # Environment check
├── cleanup.sh                        # Cleanup utility
├── package.json                      # Node dependencies
├── requirements.txt                  # Python dependencies
└── CODEBASE_MAP_COMPREHENSIVE.md     # Full exploration (1052 lines)
```

---

## Core Concepts

### Dual UI Architecture
- **Dashboard:** Full-featured window (resizable, titled)
- **Overlay:** Floating panel (80x80px button, 420x650px expanded)
- Both share identical React components via context
- Full feature parity between modes

### Intent Detection
- **Targets:** 95%+ recall, 97%+ precision
- **Intents:** Email drafting, scheduling, RSVP, questions, etc.
- **Patterns:** 40+ RSVP patterns covering all variations
- **Multi-intent:** Emails can have multiple intents

### Entity Resolution
- **Sources:** Current thread, recent (30d), contacts
- **Matching:** Exact email, normalized name, fuzzy (≥0.88)
- **Disambiguation:** Shows multiple matches with confidence
- **Confidence:** 0-100 scale with context

### Metadata-Maximal Reasoning
- **Guarantee:** ≥5 metadata items per request
- **Tracking:** Request context, service status, intents, entities, MCP calls
- **Evidence:** Returned in every chat response
- **Auditing:** Full trace of reasoning process

### Authority Levels
- **AUTONOMOUS:** Execute without confirmation
- **CONFIRM:** Show preview, require approval
- **SUGGEST:** Show options, let user choose

---

## Critical Files by Function

### Authentication
- `/Users/darrylweng/executive-ai-assistant/src/utils/auth.py` - JWT implementation

### Input Validation
- `/Users/darrylweng/executive-ai-assistant/src/utils/validation.py` - Request validation (#P1-8)

### Token Budget
- `/Users/darrylweng/executive-ai-assistant/src/utils/token_budget.py` - Cost tracking (#AI-21)

### Caching
- `/Users/darrylweng/executive-ai-assistant/src/utils/chat_context_cache.py` - Context cache (#AI-20)
- `/Users/darrylweng/executive-ai-assistant/src/services/email_cache.py` - SQLite email cache

### Error Handling & Retry
- `/Users/darrylweng/executive-ai-assistant/src/utils/retry.py` - Retry decorator
- `/Users/darrylweng/executive-ai-assistant/src/adapters/email_adapter.py:14-72` - Gmail retry logic

### MCP Integration
- `/Users/darrylweng/executive-ai-assistant/src/utils/mcp_receipt_tracker.py` - Call tracking
- `/Users/darrylweng/executive-ai-assistant/src/utils/read_after_write_verifier.py` - RAW verification

### Testing Infrastructure
- `/Users/darrylweng/executive-ai-assistant/tests/behavioral/run_all_gates.sh` - Master test runner
- `/Users/darrylweng/executive-ai-assistant/tests/behavioral/test_g1_email_ben_fan.py` - Core functionality
- `/Users/darrylweng/executive-ai-assistant/tests/behavioral/test_g2_drafting_happy_path.py` - Drafting
- `/Users/darrylweng/executive-ai-assistant/tests/behavioral/test_g3_g8_comprehensive.py` - Full suite

---

## Configuration & Environment

### Environment Variables (Required)
```
OPENAI_API_KEY              # ChatGPT access
GMAIL_CLIENT_ID             # Google OAuth
GMAIL_CLIENT_SECRET         # Google OAuth secret
```

### Startup Order
1. **Kill existing processes** (kill-all.sh)
2. **Clear Python cache**
3. **Load environment** (.env or config/.env)
4. **Verify variables**
5. **Start Flask** (port 5002)
6. **Wait for health** (30s timeout)
7. **Start Electron** (npm run dev)
8. **Wait for Vite** (45s timeout)
9. **Verify all services**

### Key Ports
- **5002** - Flask API server
- **5173** - Vite dev server (React frontend)

---

## API Endpoints

### Chat
- **POST** `/api/chat` - Natural language interface
  - Request: `{message, conversation_history?, session_id?}`
  - Response: `{response, action_preview, metadata_evidence, mcp_receipts, draft?, ...}`

### Emails
- **GET** `/api/emails` - List emails (limit, offset, labels)
- **GET** `/api/emails/<id>` - Get email
- **GET** `/api/emails/<id>/draft-reply` - Get draft
- **POST** `/api/emails/<id>/send` - Send reply
- **POST** `/api/emails/<id>/archive` - Archive

### Calendar
- **GET** `/api/calendar/events` - Get events (start_date, end_date)
- **POST** `/api/calendar/create-event` - Create event

### Utilities
- **GET** `/api/health` - Health check
- **GET** `/api/chat/commands` - Get slash commands
- **GET** `/api/chat/sessions` - List sessions

---

## Common Tasks

### Add a New Component
1. Create file in `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/components/`
2. Import in relevant container component
3. Export from index if needed
4. Style with globals.css or inline CSS-in-JS

### Modify Chat Logic
1. Update `/Users/darrylweng/executive-ai-assistant/src/api/server.py:1731` (chat endpoint)
2. Add metadata tracking if needed
3. Update frontend types in `/Users/darrylweng/executive-ai-assistant/electron-hud/src/renderer/services/types.ts`
4. Update ChatConsole component UI if needed

### Add Intent Pattern
1. Edit `/Users/darrylweng/executive-ai-assistant/src/core/intent_detector.py`
2. Add pattern to appropriate RSVP_PATTERNS list (line 30+)
3. Run unit tests to verify

### Debug an Issue
1. Check `/tmp/flask-backend.log` for backend errors
2. Check `/tmp/electron-hud.log` for frontend errors
3. Use DevTools in Electron (Cmd+Shift+I)
4. Check network tab for API calls

### Run Tests
```bash
# All behavioral tests
cd tests/behavioral && ./run_all_gates.sh

# Specific gate (e.g., G1)
python3 tests/behavioral/test_g1_email_ben_fan.py

# Python unit tests
cd tests/python_unit && python -m pytest

# Watch mode
npm run test:watch

# With coverage
npm run test:coverage
```

---

## Performance Notes

- **Chat latency:** Target < 5 seconds
- **Token budget:** Tracked per operation
- **Context cache:** 50-message limit with LRU eviction
- **Email cache:** SQLite (disk) with in-memory fallback
- **Rate limit:** 60 requests/hour for chat (#25)
- **Retry logic:** Exponential backoff with jitter (5 attempts for email, 3 for calendar)

---

## For More Details

**See the full exploration:**
- `/Users/darrylweng/executive-ai-assistant/CODEBASE_MAP_COMPREHENSIVE.md` (1052 lines)

This comprehensive map includes:
- 13 major sections
- Every file location and purpose
- Integration flow diagrams
- API endpoint specifications
- Test structure and gates
- Mandate compliance tracking
- Line numbers and code snippets
- Architecture decisions and patterns

---

**Last Updated:** November 9, 2025  
**Codebase Status:** Comprehensive exploration complete  
**Files Examined:** 48 Python + 88 TypeScript + 17 test files
