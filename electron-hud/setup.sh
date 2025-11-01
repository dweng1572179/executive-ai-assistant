#!/bin/bash

# Executive AI Assistant HUD - Setup Script
# This script starts both the Flask backend and Electron HUD

echo "🚀 Starting Executive AI Assistant HUD..."

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if config/.env exists
if [ ! -f "/Users/darrylweng/executive-ai-assistant/config/.env" ]; then
    echo -e "${YELLOW}⚠️  Warning: config/.env not found${NC}"
    echo "   Backend may not work without credentials"
fi

# Start Flask backend
echo -e "${BLUE}Starting Flask backend...${NC}"
cd /Users/darrylweng/executive-ai-assistant
python src/api/server.py > /tmp/hud-backend.log 2>&1 &
BACKEND_PID=$!
echo -e "${GREEN}✓ Backend started (PID: $BACKEND_PID)${NC}"

# Wait a moment for backend to start
echo "   Waiting for backend to initialize..."
sleep 3

# Start Electron HUD
echo -e "${BLUE}Starting Electron HUD...${NC}"
cd /Users/darrylweng/executive-ai-assistant/electron-hud
npm run dev > /tmp/hud-frontend.log 2>&1 &
FRONTEND_PID=$!
echo -e "${GREEN}✓ Frontend started (PID: $FRONTEND_PID)${NC}"

echo ""
echo -e "${GREEN}🎉 HUD is starting up!${NC}"
echo ""
echo "Backend PID:  $BACKEND_PID (http://localhost:5001)"
echo "Frontend PID: $FRONTEND_PID"
echo ""
echo "Logs:"
echo "  Backend:  tail -f /tmp/hud-backend.log"
echo "  Frontend: tail -f /tmp/hud-frontend.log"
echo ""
echo "To stop everything: ./kill.sh"
echo "To close the app: Click the X button in the header"
