# Executive AI Assistant - Quick Start Guide

## 🚀 Starting the Application

**PERFECT startup script with full verification:**

```bash
./start-all.sh
```

Or using npm:
```bash
npm start
```

**What it does:**
- ✅ Kills any existing processes (prevents port conflicts)
- ✅ Clears Python cache
- ✅ Loads environment from `config/.env` or `.env`
- ✅ Verifies critical environment variables
- ✅ Starts Flask backend with health check
- ✅ Starts Electron HUD with Vite frontend
- ✅ Verifies ALL services are running
- ✅ Shows detailed status and troubleshooting if anything fails
- ✅ Exits with error code if any service fails

**Exit codes:**
- `0` = All services started successfully
- `1` = One or more services failed to start

---

## 🛑 Stopping the Application

**PERFECT kill script that verifies everything is dead:**

```bash
./kill-all.sh
```

Or using npm:
```bash
npm stop
```

**What it does:**
- ✅ Kills processes on ports 5002 and 5173
- ✅ Kills Python backend processes
- ✅ Kills Electron app processes
- ✅ Kills Vite frontend processes
- ✅ Kills npm/node/concurrently processes
- ✅ Waits for processes to terminate
- ✅ Verifies everything is actually dead
- ✅ Reports warnings if anything is still running

**Exit codes:**
- `0` = All processes killed successfully
- `1` = Some processes still running (shows manual kill commands)

---

## 🧹 Cleanup (If experiencing issues)

```bash
./cleanup.sh
```

This will:
- Kill all processes
- Clear Python cache
- Clear Node cache
- Remove temp files

Then restart with `./start-all.sh`

---

## ✅ Environment Check

Before starting, verify your environment:

```bash
./check-env.sh
```

This checks that all required environment variables are set from `config/.env`.

---

## 📋 .env File Locations

The application looks for environment variables in these locations (in priority order):

1. **`config/.env`** ← Primary location (backend settings)
2. **`.env`** ← Fallback location (if config/.env doesn't exist)
3. **`electron-hud/.env`** ← Frontend settings (Electron app)

**Most users should put their credentials in `config/.env`**

---

## 📋 Services Started

When you run `./start-all.sh`, the following services start:

1. **Flask Backend** → http://localhost:5002
   - API server for AI operations
   - Logs: \`tail -f /tmp/flask-backend.log\`

2. **Vite Frontend** → http://localhost:5173
   - Development server for React UI
   - Part of Electron HUD

3. **Electron App**
   - Desktop application window
   - Logs: \`tail -f /tmp/electron-hud.log\`

---

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check the logs
tail -f /tmp/flask-backend.log

# Verify environment
./check-env.sh

# Clean and restart
./cleanup.sh
./start-all.sh
```

### Frontend won't load
```bash
# Check Electron logs
tail -f /tmp/electron-hud.log

# Verify port 5173 is free
lsof -ti:5173

# Kill and restart
./kill-all.sh
./start-all.sh
```

### Port already in use
```bash
# Kill everything
./kill-all.sh

# Or manually kill specific port
lsof -ti:5002 | xargs kill -9
lsof -ti:5173 | xargs kill -9
```

### Environment variables not loading
```bash
# Check which .env file is being used
./check-env.sh

# Make sure config/.env exists
ls -la config/.env

# If missing, create it from template
cp .env.template config/.env
# Edit config/.env with your credentials
```

---

## 🔧 First-Time Setup

If this is your first time running the application:

1. **Install dependencies:**
   ```bash
   # Backend dependencies
   pip install -r requirements.txt

   # Frontend dependencies
   cd electron-hud
   npm install
   cd ..
   ```

2. **Set up environment variables:**
   ```bash
   # Copy template
   cp .env.template config/.env
   
   # Edit with your credentials
   nano config/.env
   # or
   code config/.env
   ```

3. **Verify configuration:**
   ```bash
   ./check-env.sh
   ```

4. **Start the application:**
   ```bash
   ./start-all.sh
   ```

---

## 📦 Available Scripts

| Script | Purpose |
|--------|---------|
| \`npm start\` | Start all services |
| \`npm stop\` | Stop all services |
| \`npm run clean\` | Deep cleanup |
| \`npm run check\` | Check environment |
| \`npm test\` | Run all tests |
| \`npm run test:e2e\` | Run end-to-end tests |
| \`npm run test:behavioral\` | Run behavioral tests |

---

## ⚡ Development Tips

- **Fast restart:** \`./kill-all.sh && ./start-all.sh\`
- **View logs:** \`tail -f /tmp/flask-backend.log /tmp/electron-hud.log\`
- **Check processes:** \`lsof -ti:5002 && lsof -ti:5173\`
- **Environment check:** \`./check-env.sh\`
- **Python packages:** \`pip list | grep -E '(flask|google|openai)'\`

---

## 📚 Additional Resources

- Full setup guide: \`STARTUP_TROUBLESHOOTING.md\`
- API documentation: \`API_SETUP.md\`
- Architecture: \`README.md\`
- Recent changes: \`STARTUP_CHANGES.md\`
