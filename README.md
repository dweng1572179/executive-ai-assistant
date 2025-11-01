# Executive AI Assistant

A full-featured executive assistant with scheduling, email triage, meeting intelligence, and business data integration—all delivered through a persistent HUD overlay.

## 🎯 Product Vision

This assistant extends beyond basic inbox management to provide **"Howie" parity** and differentiated features:

- **Email-Native Scheduling**: Reschedule meetings in <60s with AI-powered time proposals
- **Cross-Inbox Triage**: Gmail, Outlook, Yahoo with smart bundling and action extraction
- **Meeting Overlay**: Live transcription, AI prompts, and post-call structured notes
- **Business Data Hub**: Real-time KPIs from Shopify, Stripe, HubSpot, Salesforce, Notion, Slack
- **Priority Intelligence**: 6-signal scoring engine with auto-scheduling to calendar
- **Enterprise Safety**: Granular privacy controls, audit trails, SOC 2 posture

See **[CLAUDE.md](./CLAUDE.md)** for complete product specification and requirements.

---

## 🏗️ Architecture

```
executive-ai-assistant/
├── electron-hud/          # React + TypeScript + Electron HUD (PRIMARY)
│   ├── src/
│   │   ├── main/          # Electron main process (window management)
│   │   ├── renderer/      # React UI components
│   │   │   ├── components/  # 16 UI components
│   │   │   ├── services/    # Business logic (scheduling, email, meeting, etc.)
│   │   │   └── hooks/       # React state management
│   │   └── preload.ts     # Secure IPC bridge
│   ├── README.md          # Technical documentation
│   └── START_HERE.md      # Quick launch guide
│
├── src/                   # Python backend services
│   ├── adapters/          # Email & Calendar API adapters
│   ├── core/              # AI drafter, rules engine
│   ├── api/               # Flask API server
│   └── main.py           # Backend entry point
│
├── config/                # Environment configuration
├── tests/                 # Test suite
├── archive/               # Legacy code (archived Python HUD)
├── CLAUDE.md             # 📋 Product spec & requirements
└── MIGRATION_GUIDE.md    # Python HUD → React HUD transition

```

**Current Stack:**
- **Frontend**: React 18 + TypeScript + Electron 33 + Tailwind CSS
- **Backend**: Python 3.10 + Flask + OpenAI/Anthropic
- **Integrations**: Gmail, Google Calendar, (Outlook/O365 coming soon)

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Install Electron HUD dependencies
cd electron-hud
npm install
```

### 2. Configure Environment

```bash
# Copy example config
cp config/env.example config/.env

# Edit config/.env with:
# - Gmail API credentials
# - Google Calendar API credentials
# - OpenAI/Anthropic API keys
```

### 3. Launch the Application

```bash
# Start all services (backend + frontend + Electron)
./start-all.sh
```

This will:
1. Start Flask backend API (port 5002)
2. Start Vite dev server (port 5173)
3. Launch Electron HUD window
4. Enable hot module reload for development

```bash
# Stop all services
./kill-all.sh
```

**Logs:**
- Backend: `tail -f /tmp/flask-backend.log`
- Electron HUD: `tail -f /tmp/electron-hud.log`

See **[electron-hud/START_HERE.md](./electron-hud/START_HERE.md)** for detailed launch instructions.

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd+Shift+G` | Toggle Ghost Mode (click-through) |
| `Cmd+Shift+H` | Hide/Show HUD |
| `Escape` | Exit Ghost Mode |
| `Cmd+K` | Focus search (coming soon) |

---

## 🎨 HUD Information Architecture

### Header
- Status indicator (OK/Needs Attention)
- Now/Next preview
- Search/quick-jump
- Profile menu (quiet hours, preferences)

### Suggestions
- AI-powered next actions with rationale
- One-tap buttons: Approve, Reschedule, Reply, Archive

### Notifications
- Urgent & time-sensitive cards
- Meeting changes, deadline alerts, VIP mentions

### Chat
- Ask/decide/delegate interface
- Context pills: Gmail, Calendar, People, Docs, CRM
- Draft preview with Edit/Send

### Footer
- Quiet hours toggle
- Ghost/Peek mode switcher
- Dock edge controls
- Theme toggle (dark/light)

---

## 📊 Implementation Status

| Milestone | Status | Features |
|-----------|--------|----------|
| **M1: Scheduling** | ✅ 70% | Detection, fast-path, booking links (API integration needed) |
| **M2: Inbox Command** | ✅ 60% | Bundling, task extraction (Gmail API needed) |
| **M3: Meeting Overlay** | ⚠️ 50% | UI complete, transcription integration needed |
| **M4: Business Data Hub** | ✅ 40% | Shopify/Stripe demo, adapter framework ready |
| **M5: Priority & Planning** | ✅ 80% | 6-signal engine, morning briefs, timebox plans |

**Next Priorities:**
1. Gmail/Google Calendar API integration
2. Meeting transcription (Whisper.cpp or AssemblyAI)
3. Privacy/consent/audit infrastructure
4. HubSpot, Salesforce, Notion adapters
5. Voice input capability

See [Implementation Roadmap](#-implementation-roadmap) in CLAUDE.md for details.

---

## 🔒 Privacy & Safety

- **Explicit Consent**: Visual consent banners for meeting recording/transcription
- **Granular Privacy Controls**: Per-action confirmation policies
- **Audit Trail**: Timestamp, actor, action, rationale logged locally
- **PII Redaction**: SSNs, credit cards, API keys redacted from logs
- **Zero-Retention Mode**: Optional on-device-only processing
- **SOC 2 Roadmap**: Security documentation and DLP hooks in progress

---

## 🧪 Testing

```bash
# Run unit tests
npm test

# Run Electron HUD in dev mode
cd electron-hud && npm run dev

# Build production version
npm run build
```

---

## 📚 Documentation

- **[CLAUDE.md](./CLAUDE.md)** - Complete product spec and requirements
- **[electron-hud/README.md](./electron-hud/README.md)** - Technical implementation details
- **[electron-hud/START_HERE.md](./electron-hud/START_HERE.md)** - Quick launch guide
- **[MIGRATION_GUIDE.md](./MIGRATION_GUIDE.md)** - Python HUD → React HUD transition

---

## 🤝 Contributing

This project follows:
- **Non-Regression Contract**: Overlay invariants must always pass
- **Modular Architecture**: Adapter pattern for integrations
- **Type Safety**: Full TypeScript with strict mode
- **Accessibility**: WCAG AA compliance

Before contributing:
1. Read CLAUDE.md for product requirements
2. Run overlay acceptance tests
3. Ensure type safety (no `any` types)
4. Test keyboard navigation

---

## 📝 License

MIT License - see [LICENSE](./LICENSE) file for details.

---

## 💬 Support

- Check **[electron-hud/START_HERE.md](./electron-hud/START_HERE.md)** for troubleshooting
- Open a GitHub issue for bugs or feature requests
- Review **[CLAUDE.md](./CLAUDE.md)** for product scope questions
