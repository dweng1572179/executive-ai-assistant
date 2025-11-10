# 📁 Executive AI Assistant - Directory Structure

**Last Updated:** 2025-11-08
**Status:** Organized and Clean

---

## Root Directory

```
executive-ai-assistant/
├── 📄 README.md                          # Main project documentation
├── 📄 QUICK_START.md                     # Quick start guide
├── 📄 CLEANUP_SUMMARY.md                 # Latest cleanup summary
│
├── 📁 src/                                # Backend Python source code
├── 📁 electron-hud/                       # Frontend Electron application
├── 📁 config/                             # Configuration files
├── 📁 data/                               # Application data
├── 📁 tests/                              # Test suites
├── 📁 artifacts/                          # Reports and test artifacts
├── 📁 scripts/                            # Utility scripts
├── 📁 archive/                            # Archived files
│
├── 🔧 kill-all.sh                         # Stop all services
├── 🔧 start-all.sh                        # Start all services
├── 🔧 check-env.sh                        # Environment verification
├── 🔧 cleanup.sh                          # General cleanup
│
├── 📦 package.json                        # Node.js dependencies
├── 📦 requirements.txt                    # Python dependencies
└── 🔐 credentials.json                    # API credentials
```

---

## Documentation Files (Root)

### Getting Started
- **README.md** - Project overview and main entry point
- **QUICK_START.md** - How to start the application
- **DEV_SETUP.md** - Development environment setup
- **API_SETUP.md** - API and service configuration
- **DEPLOYMENT.md** - Deployment instructions

### Current Status & Features
- **MANDATE_EXECUTION_COMPLETE.md** - Latest mandate completion status
- **MEETING_FEATURES_IMPLEMENTATION.md** - Meeting features documentation
- **OVERLAY_USAGE_GUIDE.md** - Overlay usage guide
- **SLASH_COMMANDS.md** - Available slash commands

### Recent Changes & Fixes
- **CHAT_CONSOLE_DIAGNOSIS.md** - Chat console diagnostics
- **CHAT_CONSOLE_FIXES_SUMMARY.md** - Recent chat fixes
- **ELECTRON_FIXES.md** - Recent Electron fixes
- **STARTUP_CHANGES.md** - Startup process improvements

### Maintenance
- **CLEANUP_SUMMARY.md** - Cleanup actions and archived files
- **AI_COST_AUDIT.md** - AI API cost tracking

---

## Key Directories

### 📁 src/
Backend Python application code.

**Structure:**
```
src/
├── api/
│   └── server.py              # Main Flask API server
├── agents/
│   ├── intent_classifier.py   # Intent detection
│   ├── elite_drafter.py       # Email drafting engine
│   └── ...
├── adapters/
│   ├── email_adapter.py       # Gmail integration
│   ├── calendar_adapter.py    # Google Calendar integration
│   └── ...
└── utils/
    └── ...                    # Utility functions
```

**Key Files:**
- `api/server.py:1760-3365` - Chat endpoint with metadata tracking
- `agents/elite_drafter.py` - Production email drafting
- `adapters/email_adapter.py` - Gmail API integration
- `adapters/calendar_adapter.py` - Calendar API integration

---

### 📁 electron-hud/
Frontend Electron application (HUD).

**Structure:**
```
electron-hud/
├── src/
│   ├── main/                  # Electron main process
│   └── renderer/              # React frontend
│       ├── components/
│       │   ├── Dashboard/     # Main dashboard
│       │   │   ├── ChatConsole.tsx
│       │   │   ├── CalendarWidget.tsx
│       │   │   ├── PriorityQueue.tsx
│       │   │   └── ...
│       │   └── Modals/
│       │       ├── EmailDraftModal.tsx
│       │       ├── ScheduleMeetingModal.tsx
│       │       └── ...
│       ├── services/          # API clients
│       └── contexts/          # React contexts
├── tests/                     # Playwright E2E tests
├── package.json
└── vite.config.ts
```

**Key Components:**
- `ChatConsole.tsx` (1341 lines) - Main chat interface
- `CalendarWidget.tsx` (463 lines) - Calendar with RSVP pills
- `EmailDraftModal.tsx` - Email drafting modal
- `ScheduleMeetingModal.tsx` - Meeting scheduler

---

### 📁 artifacts/
Test results, reports, and gate verification artifacts.

**Active Files:**
```
artifacts/
├── COMPREHENSIVE_GATE_REPORT.md    # Complete gate verification (Nov 8)
├── FINAL_GATE_REPORT.md            # E2E test results (Nov 8)
├── MANDATE_GATE_REPORT.md          # Backend test results (Nov 8)
│
├── gate_tests/                      # Active gate test scripts
│   ├── test_harness.py             # HTTP client framework
│   ├── g1_email_ben_fan.py         # G1 verification
│   ├── g2_drafting_happy_path.py   # G2 verification
│   ├── g10_important_meetings.py   # G10 verification
│   └── quick_diagnostic.py         # System health check
│
├── g0-g2 test scripts/             # Current gate verification
├── FINAL_GATES_SUMMARY.json        # Gate status summary
└── baseline_health.json            # System baseline
```

---

### 📁 scripts/
Organized utility scripts.

**Structure:**
```
scripts/
├── README.md                       # Scripts documentation
│
├── cleanup/                        # Cleanup utilities (10 files)
│   ├── cleanup_calendar.py
│   ├── cleanup_test_*.py
│   ├── delete_*.py
│   └── ...
│
├── verification/                   # Verification scripts (8 files)
│   ├── check_*.py
│   ├── verify_*.py
│   ├── inspect_*.py
│   └── list_*.py
│
├── debug/                          # Debug utilities (2 files)
│   ├── debug_events.py
│   └── debug_full_response.py
│
└── test-runners/                   # Test execution (6 files)
    ├── run_g1_gate.py
    ├── run_g3_gate.py
    ├── run_integration_tests.py
    ├── test_email_ben_fan.py
    └── ...
```

**Total:** 37 Python scripts organized

---

### 📁 tests/
Comprehensive test suites.

**Structure:**
```
tests/
├── README.md
│
├── behavioral/                     # Behavioral/gate tests
│   ├── test_g1_email_ben_fan.py
│   ├── test_g2_drafting_happy_path.py
│   └── test_g3_g8_comprehensive.py
│
├── integration/                    # Integration tests
│   ├── test_api_endpoints.py
│   └── test_additional_api_endpoints.py
│
├── python_unit/                    # Python unit tests
│   ├── test_retry.py
│   ├── test_validation.py
│   ├── test_auth.py
│   └── ...
│
├── component/                      # React component tests
│   └── ChatConsole.test.tsx
│
└── unit/                           # TypeScript unit tests
    ├── utils/parseDateTime.test.ts
    └── sanity.test.ts
```

---

### 📁 archive/
Historical files and old reports (preserved but not active).

**Structure:**
```
archive/
└── 2025-11-08-cleanup/             # Latest cleanup archive
    ├── README.md                   # Archive documentation
    ├── session-summaries/          # 9 old session reports
    ├── final-reports/              # 17 superseded reports
    ├── phase-docs/                 # 5 Phase 5 docs
    ├── gate-reports/               # 13 individual gate reports
    ├── changelogs/                 # 2 old changelogs
    ├── startup-docs/               # 3 old startup docs
    └── test-results/               # 20+ test artifacts
```

**Archive Date:** 2025-11-08
**Files Archived:** 69 files
**Size:** 1.4MB

---

## Configuration Files

### Root Level
- `package.json` - Node.js dependencies and scripts
- `requirements.txt` - Python dependencies
- `credentials.json` - Google API credentials (gitignored in production)
- `.env.template` - Environment variables template

### config/
- `.env` - Environment configuration (gitignored)
- Database configuration
- Service configurations

---

## Operational Scripts (Root Level)

### Essential Scripts (Keep in Root)
```bash
# Service Management
./start-all.sh         # Start all services (Flask + Electron + Vite)
./kill-all.sh          # Stop all services cleanly
./cleanup.sh           # General cleanup

# Environment
./check-env.sh         # Verify environment variables
```

### Organized Scripts (in scripts/)
All utility scripts have been moved to `scripts/` directory with categorization.

---

## File Counts

### Documentation
- Root markdown files: 14 files
- Artifacts reports: 3 current reports
- Archived docs: 69 files

### Source Code
- Backend (src/): ~50 Python files
- Frontend (electron-hud/src/): ~100 TypeScript/React files

### Scripts
- Root operational scripts: 4 shell scripts
- Organized utility scripts: 37 Python scripts
- Test scripts: 20+ test files

### Tests
- Behavioral tests: 3 files
- Integration tests: 2 files
- Python unit tests: 7 files
- Component tests: 1 file
- E2E tests (Playwright): 2 spec files

---

## Navigation Guide

### I want to...

**Start the application**
→ `QUICK_START.md` or run `./start-all.sh`

**Understand the project**
→ `README.md`

**Set up development environment**
→ `DEV_SETUP.md` and `API_SETUP.md`

**Check recent changes**
→ `CLEANUP_SUMMARY.md`, `CHAT_CONSOLE_FIXES_SUMMARY.md`

**See test results**
→ `artifacts/COMPREHENSIVE_GATE_REPORT.md`

**Find a utility script**
→ `scripts/` (organized by category)

**Run tests**
→ `tests/` or use scripts in `scripts/test-runners/`

**Deploy the application**
→ `DEPLOYMENT.md`

---

## Cleanup History

### 2025-11-08 Cleanup
- **Archived:** 69 obsolete/duplicate files
- **Organized:** 37 Python scripts into categories
- **Removed:** Duplicate test results
- **Result:** Clean, navigable directory structure

See `CLEANUP_SUMMARY.md` for full details.

---

## Best Practices

### Adding New Files

**Documentation:**
- Important docs → Root directory (*.md)
- Session reports → `artifacts/`
- Gate reports → `artifacts/` (or consolidate into existing reports)

**Code:**
- Backend → `src/`
- Frontend → `electron-hud/src/`
- Tests → `tests/`

**Scripts:**
- Utility scripts → `scripts/` (categorized)
- Operational scripts → Root (only if essential)

**Temporary Files:**
- Test output → Auto-cleanup or archive
- Logs → `/tmp` or archive

### Regular Maintenance
1. Archive old session reports monthly
2. Consolidate duplicate reports
3. Remove unused test artifacts
4. Update this DIRECTORY_STRUCTURE.md

---

**Last Cleanup:** 2025-11-08
**Directory Status:** ✅ Organized and Production-Ready
**Archived Files:** Safe in `archive/2025-11-08-cleanup/`
