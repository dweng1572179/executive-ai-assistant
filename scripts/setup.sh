#!/bin/bash
# One-time setup script for Executive AI Assistant

echo "========================================================================"
echo "Executive AI Assistant - First-Time Setup"
echo "========================================================================"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# Check Python
echo "Step 1: Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed!"
    echo "Please install Python 3.9+ from https://www.python.org/"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "✓ Found Python $PYTHON_VERSION"
echo ""

# Check pip
echo "Step 2: Checking pip..."
if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null; then
    echo "❌ Error: pip is not installed!"
    echo "Please install pip (comes with Python)"
    exit 1
fi
echo "✓ Found pip"
echo ""

# Install Python dependencies
echo "Step 3: Installing Python dependencies..."
echo "This may take a few minutes..."
pip install -r requirements.txt
if [ $? -eq 0 ]; then
    echo "✓ Python dependencies installed successfully"
else
    echo "❌ Failed to install Python dependencies"
    exit 1
fi
echo ""

# Check Node.js (optional for overlay)
echo "Step 4: Checking Node.js (for overlay app)..."
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    echo "✓ Found Node.js $NODE_VERSION"

    # Install Node.js dependencies
    echo ""
    echo "Step 5: Installing Node.js dependencies for overlay..."
    cd "$PROJECT_ROOT/src/overlay"
    npm install
    if [ $? -eq 0 ]; then
        echo "✓ Node.js dependencies installed successfully"
    else
        echo "⚠️  Warning: Failed to install Node.js dependencies"
        echo "   Overlay app won't work, but CLI and web dashboard will"
    fi
    cd "$PROJECT_ROOT"
else
    echo "⚠️  Node.js not found - Overlay app won't be available"
    echo "   Install from https://nodejs.org/ if you want the overlay"
    echo "   CLI tools and web dashboard will still work!"
fi
echo ""

# Check config
echo "Step 6: Checking configuration..."
if [ -f "config/.env" ]; then
    echo "✓ Found config/.env"

    # Check for required keys
    if grep -q "GMAIL_CLIENT_ID" config/.env && \
       grep -q "OPENAI_API_KEY" config/.env; then
        echo "✓ Configuration looks good"
    else
        echo "⚠️  Warning: config/.env may be incomplete"
        echo "   Make sure you have:"
        echo "   - GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN"
        echo "   - GOOGLE_CALENDAR_CLIENT_ID, GOOGLE_CALENDAR_CLIENT_SECRET, GOOGLE_CALENDAR_REFRESH_TOKEN"
        echo "   - OPENAI_API_KEY"
    fi
else
    echo "⚠️  Warning: config/.env not found!"
    echo "   Copy config/env.example to config/.env and fill in your credentials"
fi
echo ""

echo "========================================================================"
echo "✅ Setup Complete!"
echo "========================================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Test your connections:"
echo "   python scripts/test_gmail_connection.py"
echo "   python scripts/test_calendar_connection.py"
echo "   python scripts/test_ai_drafter.py"
echo ""
echo "2. Start the web dashboard:"
echo "   ./scripts/start_dashboard.sh"
echo ""
if command -v node &> /dev/null; then
    echo "3. Start the overlay app (optional):"
    echo "   ./scripts/start_overlay.sh"
    echo ""
fi
echo "4. Or use CLI tools:"
echo "   python scripts/categorize_inbox.py"
echo "   python scripts/auto_label_inbox.py"
echo "   python scripts/draft_reply.py"
echo ""
echo "For more details, see:"
echo "   - QUICKSTART.md"
echo "   - README.md"
echo "   - docs/web_dashboard.md"
echo "   - docs/overlay_app.md"
echo ""
echo "========================================================================"
