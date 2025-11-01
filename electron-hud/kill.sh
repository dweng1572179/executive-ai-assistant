#!/bin/bash

# Executive AI Assistant HUD - Kill Script
# This script forcefully terminates all HUD-related processes

# Colors for output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo -e "${YELLOW}🛑 Stopping Executive AI Assistant HUD...${NC}"

# Kill Flask backend
echo -e "${RED}Killing Flask backend...${NC}"
pkill -f "python.*server.py" && echo -e "${GREEN}✓ Backend stopped${NC}" || echo "  (not running)"

# Kill Electron processes
echo -e "${RED}Killing Electron...${NC}"
pkill -f "Electron" && echo -e "${GREEN}✓ Electron stopped${NC}" || echo "  (not running)"

# Kill Vite dev server
echo -e "${RED}Killing Vite...${NC}"
pkill -f "vite" && echo -e "${GREEN}✓ Vite stopped${NC}" || echo "  (not running)"

# Kill npm/node processes related to the HUD
echo -e "${RED}Killing npm/concurrently...${NC}"
pkill -f "concurrently" && echo -e "${GREEN}✓ Concurrently stopped${NC}" || echo "  (not running)"

# Kill any remaining node processes from electron-hud directory
echo -e "${RED}Killing other HUD processes...${NC}"
ps aux | grep "electron-hud" | grep -v grep | awk '{print $2}' | xargs -r kill -9 2>/dev/null && echo -e "${GREEN}✓ Cleaned up remaining processes${NC}" || echo "  (none found)"

# Clean up log files
echo -e "${RED}Cleaning up log files...${NC}"
rm -f /tmp/hud-backend.log /tmp/hud-frontend.log && echo -e "${GREEN}✓ Logs cleaned${NC}" || echo "  (no logs found)"

echo ""
echo -e "${GREEN}✅ All HUD processes stopped!${NC}"
