# Executive AI Assistant - Codebase Exploration Index

**Exploration Completed:** November 9, 2025  
**Status:** Comprehensive (1,385+ lines of documentation)

---

## Quick Navigation

### For Busy Developers
Start here: **[CODEBASE_QUICK_REFERENCE.md](CODEBASE_QUICK_REFERENCE.md)** (5 min read)
- Quick start commands
- Core entry points
- Feature locations
- Common tasks
- API endpoints

### For Deep Understanding
Main reference: **[CODEBASE_MAP_COMPREHENSIVE.md](CODEBASE_MAP_COMPREHENSIVE.md)** (15-20 min read)
- Complete architecture
- All 48 Python + 88 TypeScript files
- Integration flows
- API specifications
- Test strategy
- Mandate compliance

---

## What You'll Find

### Comprehensive Map (1,052 lines)
1. **Project Overview** - Architecture, features, tech stack
2. **Startup & Runtime Scripts** - How start-all.sh and kill-all.sh work
3. **Backend Architecture** - Flask API, 48 Python files, directory structure
4. **Flask API Server** - Port 5002, endpoints, chat implementation
5. **Core Intelligence Modules** - Intent detection, entity resolution, drafting
6. **Frontend Architecture** - React + Electron, 88 TypeScript files
7. **Integration Points** - Email, calendar, chat, WebSocket flows
8. **Test Structure** - Behavioral gates (G1-G14), unit/integration tests
9. **Configuration Files** - Environment variables, dependencies
10. **Mandate Compliance** - G1-G14 requirement tracking
11. **Key File Locations** - Line numbers and file paths
12. **Quick Reference** - Commands, metrics, insights
13. **Summary Statistics** - Codebase composition

### Quick Reference (333 lines)
- Quick start (3 commands to run the app)
- Core entry points (what file, what purpose)
- Key features (where they are in the code)
- Project structure (visual directory tree)
- Core concepts (dualism, intent, entities, metadata)
- Critical files (by function)
- Configuration (env vars, startup order)
- API endpoints (all routes with examples)
- Common tasks (add component, modify chat logic, add pattern, debug)
- Performance notes (latency targets, cache sizes)

---

## File Map

### Backend Architecture (48 Python files)

**API Layer (1 file)**
- `/Users/darrylweng/executive-ai-assistant/src/api/server.py` - Flask server (3,400+ lines)

**Core Intelligence (12 modules)**
- `intent_detector.py` - Multi-intent detection (40+ patterns, 95%+ recall)
- `entity_resolver.py` - Person name → email resolution with disambiguation
- `production_draft_generator.py` - Complete draft generation pipeline
- `email_draft_bundle.py` - Draft data structure with metadata
- `thread_context_extractor.py` - Thread history extraction
- `meeting_proposal_engine.py` - RSVP/scheduling proposals
- `llm_draft_composer.py` - LLM-based draft composition
- `rules_engine.py` - Conditional rule execution
- `calendar_action_executor.py` - Calendar action execution
- `zero_prompt_scheduler.py` - Smart scheduling
- `user_preferences.py` - User preferences
- `prompt_templates.py` - LLM prompt templates

**Integrations (3 adapters)**
- `email_adapter.py` - Gmail integration with retry logic
- `calendar_adapter.py` - Google Calendar integration
- `calendly_adapter.py` - Calendly integration

**Agents (3 files)**
- `classification_agent.py` - Email classification
- `email_sync_agent.py` - Email synchronization
- `action_orchestrator.py` - Action execution orchestration

**MCP Wrappers (3 files)**
- `gmail_mcp_wrapper.py` - Gmail MCP interface
- `gcal_mcp_wrapper.py` - Google Calendar MCP interface
- `mcp_logger.py` - MCP logging utilities

**Services (2 files)**
- `email_cache.py` - SQLite email cache
- `chat_session_service.py` - Chat session management

**Utilities (16 files)**
- `auth.py` - JWT authentication
- `validation.py` - Input validation (#P1-8)
- `token_budget.py` - Token budget tracking (#AI-21)
- `chat_context_cache.py` - Context caching (#AI-20)
- `mcp_receipt_tracker.py` - MCP call tracking
- `read_after_write_verifier.py` - RAW verification
- `slash_commands.py` - Slash command parser
- `env_validator.py` - Environment validation
- `logging.py` - Logging utilities
- `errors.py` - Custom exceptions
- `retry.py` - Retry decorator
- `retries.py` - Additional retry logic
- `ics_parser.py` - ICS file parsing
- `validation.py` - Validation utilities
- Others...

**Test Infrastructure (4 files)**
- `g1_test_harness.py` - G1 test framework
- `g3_test_harness.py` - G3 test framework
- `shadow_mailbox_generator.py` - Test data generator
- `change_manifest_generator.py` - Change manifest generator

### Frontend Architecture (88 TypeScript/React files)

**Main Process (3 files)**
- `src/main/main.ts` - Electron app setup (dual windows)
- `src/main/preload.ts` - IPC preload bridge
- `src/main/meetingDetector.ts` - Meeting detection

**React Pages (2 files)**
- `renderer/pages/Dashboard.tsx` - Full dashboard
- `renderer/pages/NewOverlayPage.tsx` - Floating overlay

**Dashboard Components (18 files)**
- `ChatConsole.tsx` - Main chat interface (51KB)
- `CalendarWidget.tsx` - Calendar with RSVP pills (14KB)
- `PriorityQueue.tsx` - Email priority list (23KB)
- `EmailDraftModal.tsx` - Email composer (15KB)
- `ScheduleMeetingModal.tsx` - Meeting scheduler (18KB)
- `EntityResolutionModal.tsx` - Person disambiguation (12KB)
- `QuickScheduleModal.tsx` - Quick scheduling (13KB)
- `BundleActionButtons.tsx` - Action buttons (10KB)
- `MCPReceiptsPanel.tsx` - MCP tracking (7KB)
- `ChatHistoryPanel.tsx` - Chat history (8KB)
- `SuggestionsPanel.tsx` - AI suggestions (12KB)
- `Inspector.tsx` - Debug inspector (7KB)
- `HygienePanel.tsx` - Metadata hygiene (1KB)
- `DigestPanel.tsx` - Digest view (1KB)
- `TodayNext.tsx` - Schedule view (500B)
- Plus modal and other components...

**Other Components (8 files)**
- `EmailThread/EmailThreadModal.tsx` - Thread viewer
- `ReplyModal/ReplyModal.tsx` - Reply composer
- `ReplyModal/MeetingEditor.tsx` - Meeting editor
- `Delegation/DelegationModal.tsx` - Task delegation
- `Snooze/SnoozeMenu.tsx` - Snooze options
- `ConfirmDialog/ConfirmDialog.tsx` - Confirmation
- `Toast/Toast.tsx` - Toast notifications
- `EmailHoverCard/EmailHoverCard.tsx` - Email preview
- `EmptyState/EmptyState.tsx` - Empty states

**Services & Utilities (10+ files)**
- `contexts/EmailContext.tsx` - Email state management
- `services/JWTAuthService.ts` - Authentication
- `services/types.ts` - TypeScript type definitions
- `hooks/useExecutiveAssistant.ts` - Main custom hook
- `hooks/useGhostMode.ts` - Ghost mode hook
- `hooks/usePolicy.ts` - Policy hooks
- `hooks/useToast.ts` - Toast notifications
- `utils/emailPriority.ts` - Email priority scoring
- `utils/timeEstimation.ts` - Time estimation
- `utils/impactScoring.ts` - Impact scoring
- `utils/strategicSuggestions.ts` - AI suggestions
- `utils/cn.ts` - CSS classname utility
- `styles/globals.css` - Global styles
- `styles/scrollbar.css` - Scrollbar styles

### Tests (17+ files)

**Behavioral Tests (5 files)**
- `tests/behavioral/test_g1_email_ben_fan.py` - G1: Core functionality
- `tests/behavioral/test_g2_drafting_happy_path.py` - G2: Drafting
- `tests/behavioral/test_g3_g8_comprehensive.py` - G3-G8: Comprehensive
- `tests/behavioral/test_g9_g14_mandate_gates.py` - G9-G14: Mandates
- `tests/behavioral/test_g12_g14_minimal.py` - G12-G14: Minimal

**Python Unit Tests (7 files)**
- `tests/python_unit/test_auth.py` - Authentication
- `tests/python_unit/test_calendar_adapter.py` - Calendar operations
- `tests/python_unit/test_elite_drafter.py` - Email drafting
- `tests/python_unit/test_email_adapter.py` - Email operations
- `tests/python_unit/test_retry.py` - Retry logic
- `tests/python_unit/test_token_budget.py` - Token budget
- `tests/python_unit/test_validation.py` - Input validation

**Integration Tests (2 files)**
- `tests/integration/test_api_endpoints.py` - API testing
- `tests/integration/test_additional_api_endpoints.py` - Extended tests

**E2E Tests**
- `electron-hud/tests/` - Playwright tests

### Configuration

- `package.json` - Node.js dependencies
- `requirements.txt` - Python dependencies
- `.env` / `config/.env` - Environment variables
- `credentials.json` - OAuth credentials
- `vite.config.ts` - Vite configuration
- `tsconfig.json` - TypeScript configuration
- `pytest.ini` / `jest.config.js` - Test configurations

### Scripts

- `start-all.sh` - Start Flask + Electron
- `kill-all.sh` - Stop all services
- `check-env.sh` - Verify environment
- `cleanup.sh` - Cleanup utilities
- `tests/behavioral/run_all_gates.sh` - Run all test gates

---

## Key Implementation Details

### Chat Endpoint (`src/api/server.py:1731`)
- **Purpose:** Main natural language interface
- **Request:** Message, conversation history, session ID
- **Response:** Assistant message, action preview, metadata evidence, MCP receipts
- **Metadata:** ≥5 items tracked per request
- **Auth:** JWT required
- **Rate limit:** 60 req/hour

### Intent Detection (`src/core/intent_detector.py`)
- **40+ RSVP patterns** covering all variations
- **95%+ recall, 97%+ precision**
- **Multi-intent support** (email can have multiple intents)
- **Confidence scoring** for each intent

### Entity Resolution (`src/core/entity_resolver.py`)
- **3-source priority:** Current thread, recent (30d), contacts
- **3-match algorithm:** Exact email, normalized name, fuzzy (≥0.88)
- **Disambiguation UI** for multiple matches
- **Confidence scores** for match quality

### Draft Generation (`src/core/production_draft_generator.py`)
- **5-step pipeline:** Intent → Context → Proposals → Composition → Validation
- **≥3 metadata items** extracted per draft
- **Calendar integration** for conflict checking
- **User preferences** applied (tone, timezone, signature)

### Dual UI Architecture
- **Dashboard:** Full-size (resizable, titled, always visible)
- **Overlay:** Floating panel (80x80px button → 420x650px expanded)
- **Feature parity:** Both modes share identical React components
- **State sync:** EmailContext keeps both in sync

---

## Getting Started

### 1. Start the App
```bash
cd /Users/darrylweng/executive-ai-assistant
./start-all.sh
```

### 2. Open in Browser
```
http://localhost:5173
```

### 3. Run Tests
```bash
cd tests/behavioral
./run_all_gates.sh
```

### 4. Check Logs
```bash
tail -f /tmp/flask-backend.log      # Backend
tail -f /tmp/electron-hud.log       # Frontend
```

---

## Documentation Structure

### What to Read First
1. This index (you are here)
2. CODEBASE_QUICK_REFERENCE.md (5 min)
3. Specific sections in CODEBASE_MAP_COMPREHENSIVE.md (as needed)

### For Specific Needs

**Want to understand the chat system?**
- Read: Section 4 (Chat Endpoint) in comprehensive map
- Files: src/api/server.py:1731, ChatConsole.tsx

**Want to add email drafting?**
- Read: Section 5 (Core Intelligence Modules) in comprehensive map
- Files: src/core/production_draft_generator.py, src/core/intent_detector.py

**Want to fix a test?**
- Read: Section 8 (Test Structure) in comprehensive map
- Files: tests/behavioral/run_all_gates.sh, test_g*.py

**Want to modify the UI?**
- Read: Section 6 (Frontend Architecture) in comprehensive map
- Files: electron-hud/src/renderer/components/Dashboard/

**Want to add an API endpoint?**
- Read: Section 4 (Flask API Server) in comprehensive map
- File: src/api/server.py

---

## Key Metrics

**Code Size:**
- Python: 48 files, 15,000+ LOC
- TypeScript: 88 files, 45,000+ LOC
- Tests: 17+ files, comprehensive coverage

**Architecture:**
- Dual-mode UI (dashboard + overlay)
- 3-layer backend (API, Core, Adapters)
- 7 React packages
- 8 Python packages

**Performance:**
- Chat latency: < 5 seconds target
- Token budget: Tracked per operation
- Cache: SQLite (email), in-memory (context)
- Rate limit: 60 requests/hour

**Testing:**
- 14 behavioral gates (G1-G14)
- 7 unit test modules
- 2 integration test modules
- Playwright E2E tests

---

## Quick Commands

```bash
# Start
./start-all.sh

# Stop
./kill-all.sh

# Test
cd tests/behavioral && ./run_all_gates.sh

# Logs
tail -f /tmp/flask-backend.log
tail -f /tmp/electron-hud.log

# Health check
curl http://localhost:5002/api/health

# Python tests
npm run test:python

# Watch mode
npm run test:watch

# Coverage
npm run test:coverage
```

---

## Resources

### Generated Documentation
1. **CODEBASE_MAP_COMPREHENSIVE.md** (1,052 lines)
   - Complete architecture and implementation details
   
2. **CODEBASE_QUICK_REFERENCE.md** (333 lines)
   - Quick navigation and common tasks

### Existing Documentation
- **README.md** - Project overview
- **DEV_SETUP.md** - Development environment
- **API_SETUP.md** - API configuration
- **DEPLOYMENT.md** - Deployment instructions
- **DIRECTORY_STRUCTURE.md** - Detailed directory structure
- **tests/behavioral/README.md** - Test documentation

---

## Summary

This codebase exploration provides:
- **Complete file map** of all 48 Python + 88 TypeScript files
- **Entry points** for every major feature
- **Integration flows** for email, calendar, and chat
- **API specifications** for all endpoints
- **Test strategy** with 14 gates
- **Configuration guide** for environment setup
- **Development guide** for common tasks

Total documentation: **1,385+ lines**  
Confidence level: **High** (well-structured, documented codebase)  
Completeness: **Medium** (comprehensive structure, key implementations)

---

**Last Updated:** November 9, 2025  
**Status:** Exploration Complete  
**Next Step:** See CODEBASE_QUICK_REFERENCE.md for quick start
