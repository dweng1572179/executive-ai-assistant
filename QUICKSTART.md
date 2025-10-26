# Executive AI Assistant - Quick Start Guide

## First-Time Setup (Do Once)

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Expected output:**
```
Successfully installed flask-3.1.2 openai-2.6.0 google-api-python-client-2.100.0 ...
```

### 2. Install Node.js Dependencies (for Overlay)

```bash
cd src/overlay
npm install
cd ../..
```

**Expected output:**
```
added 200 packages in 30s
```

### 3. Verify Configuration

```bash
# Check that config/.env exists
ls -la config/.env
```

You should already have this file with all your credentials from initial setup.

---

## Starting the System

### Full Setup (Dashboard + Overlay)

**Terminal 1 - Flask Backend:**
```bash
./scripts/start_dashboard.sh
```

Wait for:
```
🌐 Starting server at http://0.0.0.0:5000
```

**Terminal 2 - Electron Overlay:**
```bash
./scripts/start_overlay.sh
```

---

## Quick Test Commands

After installation, verify everything works:

```bash
# Test Gmail connection
python scripts/test_gmail_connection.py

# Test Calendar connection
python scripts/test_calendar_connection.py

# Test AI drafter
python scripts/test_ai_drafter.py

# Categorize your inbox
python scripts/categorize_inbox.py
```

---

## Troubleshooting

### "Command not found: pip"

Install Python first:
- macOS: `brew install python3`
- Windows: Download from python.org
- Linux: `sudo apt install python3-pip`

### "Command not found: npm"

Install Node.js first:
- Download from https://nodejs.org/
- Or use `brew install node` (macOS)

### "Module not found" errors

```bash
# Reinstall Python dependencies
pip install -r requirements.txt

# Reinstall Node.js dependencies
cd src/overlay && npm install && cd ../..
```

### Flask won't start

Check port 5000 isn't already in use:
```bash
lsof -i :5000
# Kill any process using it
kill -9 <PID>
```

### Overlay won't connect

1. Make sure Flask backend is running first
2. Check API URL in overlay settings (should be http://localhost:5000)

---

## Daily Usage

Once everything is installed, you just need:

```bash
# Terminal 1
./scripts/start_dashboard.sh

# Terminal 2 (optional, for overlay)
./scripts/start_overlay.sh
```

That's it! 🎉
