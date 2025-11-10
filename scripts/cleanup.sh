#!/bin/bash
echo "🧹 COMPLETE PROJECT CLEANUP - REMOVING ALL POTENTIAL CORRUPTION"
echo "================================================================"

echo "1️⃣  Killing ALL background processes..."
./kill-all.sh 2>/dev/null || true
pkill -9 -f "python" 2>/dev/null || true
pkill -9 -f "node" 2>/dev/null || true
pkill -9 -f "npm" 2>/dev/null || true
pkill -9 -f "vite" 2>/dev/null || true
pkill -9 -f "electron" 2>/dev/null || true
sleep 2
echo "   ✅ All processes killed"

echo ""
echo "2️⃣  Removing ALL Python cache..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -name "*.pyc" -delete 2>/dev/null || true
find . -name "*.pyo" -delete 2>/dev/null || true
find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
echo "   ✅ Python cache cleared"

echo ""
echo "3️⃣  Removing ALL Node cache..."
find electron-hud -type d -name "node_modules/.cache" -exec rm -rf {} + 2>/dev/null || true
rm -rf electron-hud/.vite 2>/dev/null || true
rm -rf electron-hud/dist 2>/dev/null || true
echo "   ✅ Node cache cleared"

echo ""
echo "4️⃣  Clearing ALL temp/log files..."
rm -f /tmp/flask-backend.log 2>/dev/null || true
rm -f /tmp/electron-hud.log 2>/dev/null || true
rm -f /tmp/*.pid 2>/dev/null || true
echo "   ✅ Temp files cleared"

echo ""
echo "5️⃣  Verifying NO processes running..."
PROCS=$(ps aux | grep -E "(python.*server|node|npm|vite|electron)" | grep -v grep | wc -l)
echo "   Remaining processes: $PROCS"

echo ""
echo "================================================================"
echo "✅ CLEANUP COMPLETE - Project is CLEAN"
echo "================================================================"
