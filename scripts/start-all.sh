#!/bin/bash
# PERFECT start script - reliably starts ALL services with verification

cd "$(dirname "$0")"

echo "=========================================="
echo "🚀 Executive AI Assistant - Starting All Services"
echo "=========================================="
echo ""

# Track what we successfully start
STARTED_FLASK=false
STARTED_VITE=false
STARTED_ELECTRON=false
FLASK_PID=""
HUD_PID=""

# 1. Kill any existing processes
echo "1️⃣  Cleaning up existing processes..."
if ./kill-all.sh >/dev/null 2>&1; then
    echo "   ✅ Cleanup complete"
else
    # kill-all.sh might fail if nothing to kill (exit 0) or processes remain (exit 1)
    # We can continue either way, but warn if processes remain
    if lsof -ti:5002 >/dev/null 2>&1 || lsof -ti:5173 >/dev/null 2>&1; then
        echo "   ⚠️  Some processes may still be running"
        echo "   Run: ./kill-all.sh manually to debug"
        exit 1
    else
        echo "   ✅ No processes to clean up"
    fi
fi

# 2. Clear Python cache
echo "2️⃣  Clearing Python cache..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true
find . -type f -name "*.pyo" -delete 2>/dev/null || true
echo "   ✅ Python cache cleared"

# 3. Load environment variables
echo "3️⃣  Loading environment..."
ENV_LOADED=false

if [ -f config/.env ]; then
    set -a
    source config/.env
    set +a
    echo "   ✅ Environment loaded from config/.env"
    ENV_LOADED=true
elif [ -f .env ]; then
    set -a
    source .env
    set +a
    echo "   ✅ Environment loaded from .env"
    ENV_LOADED=true
else
    echo "   ⚠️  WARNING: No .env file found!"
    echo "   Expected location: config/.env or .env"
    echo "   Run: ./check-env.sh to verify configuration"
    echo ""
    # Don't exit, but warn - let user decide
    if [ -t 0 ]; then
        # Interactive mode - ask user
        read -p "   Continue without .env? (y/N): " CONTINUE
        if [[ ! $CONTINUE =~ ^[Yy]$ ]]; then
            echo ""
            echo "❌ Startup cancelled - please create config/.env first"
            exit 1
        fi
    else
        # Non-interactive mode - exit
        echo "❌ Cannot start without .env file in non-interactive mode"
        exit 1
    fi
fi

# 4. Verify critical environment variables
echo "4️⃣  Verifying environment variables..."
MISSING_VARS=0
REQUIRED_VARS=("OPENAI_API_KEY" "GMAIL_CLIENT_ID" "GMAIL_CLIENT_SECRET")

for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        echo "   ❌ Missing: $var"
        ((MISSING_VARS++))
    fi
done

if [ $MISSING_VARS -gt 0 ]; then
    echo "   ⚠️  $MISSING_VARS required variable(s) missing"
    echo "   Run: ./check-env.sh for details"
    if [ -t 0 ]; then
        read -p "   Continue anyway? (y/N): " CONTINUE
        if [[ ! $CONTINUE =~ ^[Yy]$ ]]; then
            exit 1
        fi
    else
        echo "❌ Cannot start with missing variables in non-interactive mode"
        exit 1
    fi
else
    echo "   ✅ All critical variables present"
fi

# 5. Generate/load CLAUDE_NONCE
echo "5️⃣  Setting up CLAUDE_NONCE..."
if [ -f "artifacts/CLAUDE_NONCE.txt" ]; then
    export CLAUDE_NONCE=$(cat artifacts/CLAUDE_NONCE.txt)
    echo "   🔒 CLAUDE_NONCE loaded: ${CLAUDE_NONCE:0:8}..."
else
    export CLAUDE_NONCE=$(uuidgen)
    mkdir -p artifacts
    echo "$CLAUDE_NONCE" > artifacts/CLAUDE_NONCE.txt
    echo "   🔒 CLAUDE_NONCE generated: ${CLAUDE_NONCE:0:8}..."
fi

# 6. Start Flask backend
echo "6️⃣  Starting Flask backend..."
export FLASK_ENV=production
export FLASK_DEBUG=0
export PYTHONDONTWRITEBYTECODE=1

# Clear old logs
> /tmp/flask-backend.log

# Start Flask
python3 -B src/api/server.py > /tmp/flask-backend.log 2>&1 &
FLASK_PID=$!

# Verify process started
sleep 1
if ps -p $FLASK_PID > /dev/null 2>&1; then
    echo "   Backend PID: $FLASK_PID"
else
    echo "   ❌ Flask process died immediately!"
    echo "   Check logs: tail -f /tmp/flask-backend.log"
    exit 1
fi

# 7. Wait for Flask to be healthy
echo "7️⃣  Waiting for Flask health check..."
for i in {1..30}; do
    if curl -s http://localhost:5002/api/health > /dev/null 2>&1; then
        echo "   ✅ Flask backend healthy!"
        STARTED_FLASK=true
        break
    fi

    # Check if process is still alive
    if ! ps -p $FLASK_PID > /dev/null 2>&1; then
        echo "   ❌ Flask process died during startup!"
        echo "   Check logs: tail -f /tmp/flask-backend.log"
        echo ""
        echo "Last 20 lines of log:"
        tail -20 /tmp/flask-backend.log
        exit 1
    fi

    if [ $i -eq 30 ]; then
        echo "   ❌ Flask health check timeout (30s)"
        echo "   Process is running but not responding"
        echo "   Check logs: tail -f /tmp/flask-backend.log"
        echo ""
        echo "Last 20 lines of log:"
        tail -20 /tmp/flask-backend.log
        exit 1
    fi

    if [ $((i % 5)) -eq 0 ]; then
        echo "   Waiting... ($i/30s)"
    fi
    sleep 1
done

# 8. Start Electron HUD (includes Vite)
echo "8️⃣  Starting Electron HUD..."

# Clear old logs
> /tmp/electron-hud.log

cd electron-hud

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "   ⚠️  node_modules not found in electron-hud/"
    echo "   Run: cd electron-hud && npm install"
    cd ..
    exit 1
fi

npm run dev > /tmp/electron-hud.log 2>&1 &
HUD_PID=$!

# Verify process started
sleep 1
if ps -p $HUD_PID > /dev/null 2>&1; then
    echo "   HUD PID: $HUD_PID"
else
    echo "   ❌ Electron HUD process died immediately!"
    echo "   Check logs: tail -f /tmp/electron-hud.log"
    cd ..
    exit 1
fi

cd ..

# 9. Wait for Vite to be ready
echo "9️⃣  Waiting for Vite frontend..."
for i in {1..45}; do
    if curl -s http://localhost:5173/ > /dev/null 2>&1; then
        echo "   ✅ Vite frontend ready!"
        STARTED_VITE=true
        break
    fi

    # Check if process is still alive
    if ! ps -p $HUD_PID > /dev/null 2>&1; then
        echo "   ❌ Electron HUD process died during startup!"
        echo "   Check logs: tail -f /tmp/electron-hud.log"
        echo ""
        echo "Last 20 lines of log:"
        tail -20 /tmp/electron-hud.log
        exit 1
    fi

    if [ $i -eq 45 ]; then
        echo "   ⚠️  Vite health check timeout (45s)"
        echo "   This might be normal - Vite can be slow"
        echo "   Check logs: tail -f /tmp/electron-hud.log"
        STARTED_VITE=false
        break
    fi

    if [ $((i % 5)) -eq 0 ]; then
        echo "   Waiting... ($i/45s)"
    fi
    sleep 1
done

# 10. Wait for Electron window to appear
echo "🔟  Waiting for Electron window..."
sleep 3

# Check if Electron process exists (case-insensitive)
if pgrep -if "electron.*executive-ai-assistant" > /dev/null 2>&1; then
    echo "   ✅ Electron window launched!"
    STARTED_ELECTRON=true
else
    echo "   ⚠️  Electron window may not have appeared"
    echo "   Check logs: tail -f /tmp/electron-hud.log"
    STARTED_ELECTRON=false
fi

# 11. VERIFY all services are running
echo ""
echo "1️⃣1️⃣  Verifying all services..."
FAILURES=0

# Check Flask
if lsof -ti:5002 >/dev/null 2>&1 && ps -p $FLASK_PID > /dev/null 2>&1; then
    echo "   ✅ Flask backend running (PID: $FLASK_PID, Port: 5002)"
else
    echo "   ❌ Flask backend NOT running!"
    ((FAILURES++))
fi

# Check Vite
if lsof -ti:5173 >/dev/null 2>&1; then
    echo "   ✅ Vite frontend running (Port: 5173)"
else
    echo "   ⚠️  Vite frontend NOT running!"
    ((FAILURES++))
fi

# Check Electron HUD process
if ps -p $HUD_PID > /dev/null 2>&1; then
    echo "   ✅ Electron HUD running (PID: $HUD_PID)"
else
    echo "   ⚠️  Electron HUD process NOT running!"
    ((FAILURES++))
fi

# Check Electron window (case-insensitive)
if pgrep -if "electron.*executive-ai-assistant" > /dev/null 2>&1; then
    echo "   ✅ Electron window active"
else
    echo "   ⚠️  Electron window NOT detected!"
    # Don't count as failure - window might be minimized
fi

# 12. Final status
echo ""
echo "=========================================="

if [ $FAILURES -eq 0 ]; then
    echo "✅ ALL SERVICES STARTED SUCCESSFULLY"
    echo "=========================================="
    echo ""
    echo "📡 Services:"
    echo "  Backend:  http://localhost:5002 (PID: $FLASK_PID)"
    echo "  Frontend: http://localhost:5173"
    echo "  Electron: Running (HUD PID: $HUD_PID)"
    echo ""
    echo "📋 Logs:"
    echo "  Backend:      tail -f /tmp/flask-backend.log"
    echo "  Electron HUD: tail -f /tmp/electron-hud.log"
    echo ""
    echo "🛑 To stop:   ./kill-all.sh"
    echo "🧹 To clean:  ./cleanup.sh"
    echo "🔍 To check:  ./check-env.sh"
    echo ""
    exit 0
else
    echo "⚠️  STARTUP INCOMPLETE - $FAILURES SERVICE(S) FAILED"
    echo "=========================================="
    echo ""
    echo "Running services:"
    if [ "$STARTED_FLASK" = true ]; then
        echo "  ✅ Flask backend: http://localhost:5002"
    else
        echo "  ❌ Flask backend FAILED"
    fi

    if [ "$STARTED_VITE" = true ]; then
        echo "  ✅ Vite frontend: http://localhost:5173"
    else
        echo "  ❌ Vite frontend FAILED"
    fi

    if [ "$STARTED_ELECTRON" = true ]; then
        echo "  ✅ Electron HUD running"
    else
        echo "  ❌ Electron HUD FAILED"
    fi

    echo ""
    echo "📋 Check logs for details:"
    echo "  tail -f /tmp/flask-backend.log"
    echo "  tail -f /tmp/electron-hud.log"
    echo ""
    echo "🔧 Troubleshooting:"
    echo "  1. Run: ./cleanup.sh"
    echo "  2. Run: ./check-env.sh"
    echo "  3. Check: npm install in electron-hud/"
    echo "  4. Try: ./start-all.sh again"
    echo ""
    exit 1
fi
