#!/bin/bash
# Start the Executive AI Assistant Overlay Application

echo "========================================================================"
echo "Executive AI Assistant - Overlay Application"
echo "========================================================================"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
OVERLAY_DIR="$PROJECT_ROOT/src/overlay"

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Error: Node.js is not installed!"
    echo "Please install Node.js from https://nodejs.org/"
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ Error: npm is not installed!"
    echo "Please install npm (comes with Node.js)"
    exit 1
fi

echo "✓ Node.js and npm are installed"
echo ""

# Navigate to overlay directory
cd "$OVERLAY_DIR"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing Electron dependencies (first time only)..."
    npm install
    echo ""
fi

# Check if Flask backend is running
echo "🔍 Checking if Flask backend is running..."
if curl -s http://localhost:5000/api/health > /dev/null 2>&1; then
    echo "✓ Flask backend is running"
else
    echo "⚠️  Warning: Flask backend is not running!"
    echo "   Please start it first: ./scripts/start_dashboard.sh"
    echo ""
    read -p "Do you want to continue anyway? (y/n): " continue_choice
    if [ "$continue_choice" != "y" ]; then
        echo "Cancelled."
        exit 0
    fi
fi

echo ""
echo "🚀 Starting overlay application..."
echo "========================================================================"
echo ""

# Start Electron app
npm start
