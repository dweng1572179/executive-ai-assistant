#!/bin/bash
# Start the Executive AI Assistant Web Dashboard

echo "========================================================================"
echo "Executive AI Assistant - Web Dashboard"
echo "========================================================================"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Check if .env file exists
if [ ! -f "$PROJECT_ROOT/config/.env" ]; then
    echo "❌ Error: config/.env file not found!"
    echo "Please run: python scripts/get_google_tokens.py"
    exit 1
fi

echo "✓ Found config/.env"
echo ""

# Start the Flask server
echo "🚀 Starting dashboard server..."
echo "   Dashboard will be available at: http://localhost:5000"
echo ""
echo "Press Ctrl+C to stop"
echo "========================================================================"
echo ""

cd "$PROJECT_ROOT"
python src/api/server.py
