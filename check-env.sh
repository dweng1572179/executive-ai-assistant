#!/bin/bash
# Quick environment variable checker

echo "=========================================="
echo "Environment Variable Check"
echo "=========================================="
echo ""

# Load environment from config/.env if it exists
if [ -f config/.env ]; then
    set -a
    source config/.env
    set +a
    echo "📂 Loaded: config/.env"
    echo ""
elif [ -f .env ]; then
    set -a
    source .env
    set +a
    echo "📂 Loaded: .env"
    echo ""
else
    echo "⚠️  No .env file found in config/ or root directory"
    echo ""
fi

# Required variables
REQUIRED_VARS=(
    "GMAIL_CLIENT_ID"
    "GMAIL_CLIENT_SECRET"
    "GMAIL_REFRESH_TOKEN"
    "GOOGLE_CALENDAR_CLIENT_ID"
    "GOOGLE_CALENDAR_CLIENT_SECRET"
    "GOOGLE_CALENDAR_REFRESH_TOKEN"
    "OPENAI_API_KEY"
)

# Optional variables
OPTIONAL_VARS=(
    "FLASK_SECRET_KEY"
    "FLASK_PORT"
    "FLASK_HOST"
    "CORS_ORIGINS"
    "ANTHROPIC_API_KEY"
)

missing_count=0
set_count=0

echo "Required Variables:"
for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        echo "  ❌ $var - NOT SET"
        ((missing_count++))
    else
        echo "  ✅ $var - SET"
        ((set_count++))
    fi
done

echo ""
echo "Optional Variables:"
for var in "${OPTIONAL_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        echo "  ⚪ $var - NOT SET (optional)"
    else
        echo "  ✅ $var - SET"
    fi
done

echo ""
echo "=========================================="
echo "Summary:"
echo "  Required: $set_count/${#REQUIRED_VARS[@]} set"
echo "  Missing: $missing_count"
echo "=========================================="

if [ $missing_count -eq 0 ]; then
    echo ""
    echo "✅ All required variables are set!"
    echo "You can now run: ./start-all.sh"
    exit 0
else
    echo ""
    echo "❌ Missing $missing_count required variable(s)"
    echo ""
    echo "To fix:"
    echo "  1. Create a .env file with the missing variables"
    echo "  2. Run: export \$(cat .env | xargs)"
    echo "  3. Try again: ./check-env.sh"
    echo ""
    echo "For detailed setup instructions, see: STARTUP_TROUBLESHOOTING.md"
    exit 1
fi
