#!/bin/bash
# Kill all running dev processes

echo "🔪 Killing all development processes..."

# Kill Electron processes (but not VSCode)
ps aux | grep "electron-hud.*Electron" | grep -v grep | awk '{print $2}' | xargs kill -9 2>/dev/null

# Kill Vite dev server
lsof -ti:5173 | xargs kill -9 2>/dev/null

# Kill any npm dev processes
pkill -f "npm run dev" 2>/dev/null
pkill -f "concurrently" 2>/dev/null
pkill -f "wait-on" 2>/dev/null

sleep 1

echo "✅ All dev processes killed"
echo ""
echo "Run 'npm run dev' to start again"
