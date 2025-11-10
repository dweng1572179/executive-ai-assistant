#!/bin/bash
# PERFECT kill script - kills EVERYTHING related to the app

echo "🔪 Killing ALL Executive AI Assistant processes..."
echo ""

# Track what we kill
KILLED_SOMETHING=false

# 1. Kill by ports (most reliable)
echo "1️⃣  Killing processes on ports 5002 and 5173..."
if lsof -ti:5002 >/dev/null 2>&1; then
    lsof -ti:5002 | xargs kill -9 2>/dev/null && echo "   ✅ Killed port 5002" && KILLED_SOMETHING=true
fi
if lsof -ti:5173 >/dev/null 2>&1; then
    lsof -ti:5173 | xargs kill -9 2>/dev/null && echo "   ✅ Killed port 5173" && KILLED_SOMETHING=true
fi

# 2. Kill Python server processes
echo "2️⃣  Killing Python backend..."
PYTHON_PIDS=$(pgrep -f "python.*server.py" 2>/dev/null)
if [ ! -z "$PYTHON_PIDS" ]; then
    echo "$PYTHON_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed Python backend" && KILLED_SOMETHING=true
fi

# 3. Kill ALL python3 processes (aggressive cleanup)
PYTHON3_PIDS=$(pgrep -f "python3.*src/api" 2>/dev/null)
if [ ! -z "$PYTHON3_PIDS" ]; then
    echo "$PYTHON3_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed python3 processes" && KILLED_SOMETHING=true
fi

# 4. Kill Electron processes (case-insensitive, comprehensive)
echo "3️⃣  Killing Electron app..."

# Kill all Electron processes in executive-ai-assistant directory (case-insensitive)
ELECTRON_PIDS=$(pgrep -if "electron.*executive-ai-assistant" 2>/dev/null)
if [ ! -z "$ELECTRON_PIDS" ]; then
    echo "$ELECTRON_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed Electron processes" && KILLED_SOMETHING=true
fi

# Also kill by case-insensitive pattern
pkill -9 -if "electron.*executive-ai-assistant" 2>/dev/null && KILLED_SOMETHING=true

# Kill by exact binary path (more aggressive)
pkill -9 -f "executive-ai-assistant/electron-hud/node_modules/electron" 2>/dev/null && KILLED_SOMETHING=true

# Kill any remaining Electron Helper processes
pkill -9 -if "Electron Helper.*Executive AI Assistant" 2>/dev/null && KILLED_SOMETHING=true

# Kill by application support directory (catches orphaned processes)
pkill -9 -f "Executive AI Assistant" 2>/dev/null && KILLED_SOMETHING=true

# Additional cleanup: kill any Electron process using the app's user-data-dir
ps aux | grep -i "executive ai assistant" | grep -v grep | awk '{print $2}' | xargs kill -9 2>/dev/null && KILLED_SOMETHING=true

# 5. Kill Vite processes
echo "4️⃣  Killing Vite frontend..."
VITE_PIDS=$(pgrep -f "vite" 2>/dev/null)
if [ ! -z "$VITE_PIDS" ]; then
    echo "$VITE_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed Vite" && KILLED_SOMETHING=true
fi

# 6. Kill npm/node processes running in electron-hud
echo "5️⃣  Killing npm/node processes..."
NPM_PIDS=$(pgrep -f "npm.*run.*dev" 2>/dev/null)
if [ ! -z "$NPM_PIDS" ]; then
    echo "$NPM_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed npm" && KILLED_SOMETHING=true
fi

NODE_PIDS=$(pgrep -f "node.*electron-hud" 2>/dev/null)
if [ ! -z "$NODE_PIDS" ]; then
    echo "$NODE_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed node" && KILLED_SOMETHING=true
fi

# Kill esbuild processes (spawned by Vite)
ESBUILD_PIDS=$(pgrep -f "esbuild.*executive-ai-assistant" 2>/dev/null)
if [ ! -z "$ESBUILD_PIDS" ]; then
    echo "$ESBUILD_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed esbuild" && KILLED_SOMETHING=true
fi

# 7. Kill concurrently (if running)
CONCURRENT_PIDS=$(pgrep -f "concurrently" 2>/dev/null)
if [ ! -z "$CONCURRENT_PIDS" ]; then
    echo "$CONCURRENT_PIDS" | xargs kill -9 2>/dev/null && echo "   ✅ Killed concurrently" && KILLED_SOMETHING=true
fi

# 8. Wait for processes to die
echo ""
echo "6️⃣  Waiting for processes to terminate..."
sleep 2

# 9. VERIFY everything is dead
echo "7️⃣  Verifying all processes are dead..."
REMAINING=0

if lsof -ti:5002 >/dev/null 2>&1; then
    echo "   ⚠️  WARNING: Port 5002 still in use!"
    REMAINING=$((REMAINING + 1))
fi

if lsof -ti:5173 >/dev/null 2>&1; then
    echo "   ⚠️  WARNING: Port 5173 still in use!"
    REMAINING=$((REMAINING + 1))
fi

if pgrep -f "python.*server.py" >/dev/null 2>&1; then
    echo "   ⚠️  WARNING: Python backend still running!"
    REMAINING=$((REMAINING + 1))
fi

if pgrep -if "electron.*executive-ai-assistant" >/dev/null 2>&1; then
    echo "   ⚠️  WARNING: Electron still running!"
    REMAINING=$((REMAINING + 1))
fi

if pgrep -f "Executive AI Assistant" >/dev/null 2>&1; then
    echo "   ⚠️  WARNING: Electron Helper processes still running!"
    REMAINING=$((REMAINING + 1))
fi

if pgrep -f "vite" >/dev/null 2>&1; then
    echo "   ⚠️  WARNING: Vite still running!"
    REMAINING=$((REMAINING + 1))
fi

echo ""
if [ $REMAINING -eq 0 ]; then
    echo "=========================================="
    echo "✅ ALL PROCESSES KILLED SUCCESSFULLY"
    echo "=========================================="
    if [ "$KILLED_SOMETHING" = false ]; then
        echo "ℹ️  No processes were running"
    fi
    exit 0
else
    echo "=========================================="
    echo "⚠️  $REMAINING PROCESS(ES) STILL RUNNING"
    echo "=========================================="
    echo ""
    echo "Run this to force kill everything:"
    echo "  sudo lsof -ti:5002 | xargs sudo kill -9"
    echo "  sudo lsof -ti:5173 | xargs sudo kill -9"
    echo "  sudo pkill -9 python3"
    echo "  sudo pkill -9 electron"
    echo "  sudo pkill -9 node"
    exit 1
fi
