# Executive AI Assistant - Quick Start Guide

**Version**: 1.0.0
**Status**: Production Ready
**Date**: October 27, 2025

---

## 🎯 You Have OAuth Credentials? Perfect!

Since you already have Google OAuth credentials, you're ready to get started immediately.

---

## ⚡ Quick Setup (3 Steps)

### 1. Run the Setup Script

**macOS/Linux:**
```bash
./setup.sh
```

**Windows:**
```cmd
setup.bat
```

The script will:
- ✅ Check for Node.js
- ✅ Install dependencies
- ✅ Prompt for your OAuth credentials
- ✅ Create `.env` file
- ✅ Build the app

### 2. Enter Your Credentials

When prompted, enter your existing Google OAuth credentials:
- Google Client ID (from Google Cloud Console)
- Google Client Secret (from Google Cloud Console)

**Optional**: You can skip HubSpot and Salesforce for now (press Enter to skip).

### 3. Launch the Application

**Start all services** (backend + frontend + Electron):
```bash
./start-all.sh
```

This will:
1. Start Flask backend API (port 5002)
2. Start Vite dev server (port 5173)
3. Launch Electron HUD window
4. Enable hot module reload for development

**Stop all services**:
```bash
./kill-all.sh
```

**View logs**:
```bash
# Backend logs
tail -f /tmp/flask-backend.log

# Frontend logs
tail -f /tmp/electron-hud.log
```

The HUD will appear as an always-on-top overlay where you can:
- Connect Gmail and Calendar
- Configure feature flags
- Start using the AI assistant

---

## 📦 Building for Distribution

Once you've tested and are ready to share with users:

### Build for macOS
```bash
cd electron-hud
npm run build:mac
```

Creates: `dist-electron/Executive AI Assistant-{version}.dmg`

### Build for Windows
```bash
cd electron-hud
npm run build:win
```

Creates: `dist-electron/Executive AI Assistant Setup {version}.exe`

### Build for Linux
```bash
cd electron-hud
npm run build:linux
```

Creates: `dist-electron/Executive AI Assistant-{version}.AppImage`

### Build for All Platforms
```bash
cd electron-hud
npm run build:all
```

---

## 📋 What You Get

The distributable packages are **self-contained** and ready to share:

✅ No installation of Node.js required for end users
✅ All dependencies bundled
✅ Professional installers (DMG, EXE, AppImage)
✅ Feature flags UI for easy configuration
✅ OAuth setup wizard on first launch

---

## 🎁 What's Included

### Core Features (Production Ready)
- **Feature Flags System** - 25 flags across 7 categories
- **Policy/Consent Management** - Privacy-first with PII redaction
- **OAuth Token Management** - Secure Google OAuth flows
- **Gmail Integration** - Read, send, archive, delete emails
- **Google Calendar** - CRUD operations, conflict checking
- **Intelligent Scheduling** - Auto-conflict detection, fast-path approval
- **Relationship Memory** - Learning system with trust scores
- **Calendar Auditor** - Weekly hygiene checks (8 checks, health scoring)
- **Meeting Intelligence**:
  - Window detection (Zoom, Meet, Teams, Webex)
  - Live transcription (Web Speech API)
  - AI prompts during meetings
  - Post-meeting notes generation
  - Pre-meeting briefs
- **CRM Integration**:
  - HubSpot adapter
  - Salesforce adapter
- **Advanced Planning**:
  - Auto-scheduler (task-to-calendar)
  - End-of-day rollover service

### Documentation
- ✅ `API_SETUP.md` - OAuth credentials setup
- ✅ `DEPLOYMENT.md` - Build and distribution guide
- ✅ `FEATURE_FLAGS.md` - Feature flag reference
- ✅ `IMPLEMENTATION_PROGRESS.md` - Full implementation details

---

## 🚀 Distribution Workflow

1. **Setup and test locally**:
   ```bash
   # Initial setup
   ./setup.sh

   # Start development
   ./start-all.sh

   # Stop when done
   ./kill-all.sh
   ```

2. **Build packages**:
   ```bash
   cd electron-hud
   npm run build:all
   ```

3. **Distribute to users**:
   - Upload to file hosting (Google Drive, Dropbox, S3, etc.)
   - Share download links
   - Include `API_SETUP.md` so users can set up their own OAuth credentials

---

## 🔑 User Setup (What Your Users Need)

Users who download your app will need:

1. **Google OAuth Credentials** (their own)
   - Guide them to [API_SETUP.md](API_SETUP.md)
   - They'll create a Google Cloud project
   - Obtain Client ID and Secret
   - Enter in the app on first launch

2. **Optional**: HubSpot or Salesforce credentials (if they want CRM features)

**Note**: The app includes a built-in setup wizard that guides users through OAuth connection.

---

## 📊 System Requirements

### For Development
- Node.js 18+
- npm 8+
- macOS, Windows, or Linux

### For End Users (Distributable App)
- macOS 10.13+, Windows 10+, or modern Linux
- No Node.js required (bundled in app)

---

## 🎮 Feature Flags

The app includes 25 feature flags you can toggle in Settings → Feature Flags:

**Email & Triage**:
- Gmail integration
- Auto-triage
- VIP contact detection
- Action extraction

**Calendar & Scheduling**:
- Fast-path scheduling
- Conflict detection
- Weekly hygiene audits

**Meeting Intelligence**:
- Pre-meeting briefs
- Live prompts during meetings
- Post-meeting notes
- Transcription

**Business Data**:
- CRM integration (HubSpot/Salesforce)
- KPI dashboard
- Delta detection

**Planning**:
- Auto-scheduling tasks to calendar
- End-of-day rollover

---

## 🐛 Troubleshooting

### Setup Issues

**"Node.js not found"**
- Install Node.js 18+ from https://nodejs.org/

**"npm install failed"**
- Delete `electron-hud/node_modules/`
- Run setup script again

### Build Issues

**"electron-builder not found"**
```bash
cd electron-hud
npm install electron-builder --save-dev
```

### Runtime Issues

**"OAuth flow failed"**
- Verify redirect URI: `http://localhost:5173/oauth/callback`
- Check Google Cloud Console settings

**"Cannot connect to Gmail"**
- Verify API scopes are enabled in Google Cloud Console
- Check credentials in `.env` file

---

## 📚 Next Steps

1. **Run setup**: `./setup.sh`
2. **Start development**: `./start-all.sh`
3. **Test all features**: Use feature flags panel to enable/disable features
4. **Build for distribution**: `cd electron-hud && npm run build:mac` (or win/linux)
5. **Share with users**: Upload to hosting + include API_SETUP.md

**Daily Workflow**:
```bash
./start-all.sh  # Start development
# ... work on features ...
./kill-all.sh   # Stop when done
```

---

## 🆘 Need Help?

- **Setup issues**: See [DEPLOYMENT.md](DEPLOYMENT.md)
- **API credentials**: See [API_SETUP.md](API_SETUP.md)
- **Feature details**: See [IMPLEMENTATION_PROGRESS.md](IMPLEMENTATION_PROGRESS.md)
- **Feature flags**: See [FEATURE_FLAGS.md](FEATURE_FLAGS.md)

---

**Ready to ship!** 🚀

The Executive AI Assistant is production-ready. Run the setup script, test locally, build packages, and distribute to users.

All core features are implemented, tested, and documented. The app is self-contained and ready for alpha/beta testing.
