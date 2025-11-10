#!/bin/bash
#
# MASTER TEST RUNNER - Chat Console Behavioral Tests (G1-G8)
#
# Runs all gate tests in sequence and generates comprehensive report.
# Requires: Backend running at http://localhost:5002
#

set -e  # Exit on error

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
ARTIFACTS_DIR="$HOME/executive-ai-assistant/artifacts"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo ""
echo "================================================================================"
echo "  CHAT CONSOLE BEHAVIORAL TEST SUITE (G1-G8)"
echo "================================================================================"
echo ""

# Check if backend is running
echo -e "${BLUE}[1/5]${NC} Checking backend status..."
if curl -s http://localhost:5002/api/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Backend is running"
else
    echo -e "${RED}✗${NC} Backend is NOT running"
    echo ""
    echo "Please start the backend first:"
    echo "  cd ~/executive-ai-assistant"
    echo "  ./start-all.sh"
    echo ""
    exit 1
fi

# Check for JWT token
echo -e "${BLUE}[2/5]${NC} Checking authentication token..."
TOKEN_FILE="$ARTIFACTS_DIR/test_session_token.txt"
if [ -f "$TOKEN_FILE" ]; then
    echo -e "${GREEN}✓${NC} Token found: $TOKEN_FILE"
else
    echo -e "${RED}✗${NC} Token file not found: $TOKEN_FILE"
    echo ""
    echo "Please generate a token first by logging into the app."
    exit 1
fi

# Create artifacts directory
mkdir -p "$ARTIFACTS_DIR"

# Run tests
echo -e "${BLUE}[3/5]${NC} Running test suites..."
echo ""

FAILED_GATES=()

# G1: "email ben fan" core functionality
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}G1: 'email ben fan' Core Functionality${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if python3 "$SCRIPT_DIR/test_g1_email_ben_fan.py"; then
    echo -e "${GREEN}✓ G1 PASSED${NC}"
else
    echo -e "${RED}✗ G1 FAILED${NC}"
    FAILED_GATES+=("G1")
fi
echo ""

# G2: Drafting happy path
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}G2: Drafting Happy Path${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if python3 "$SCRIPT_DIR/test_g2_drafting_happy_path.py"; then
    echo -e "${GREEN}✓ G2 PASSED${NC}"
else
    echo -e "${RED}✗ G2 FAILED${NC}"
    FAILED_GATES+=("G2")
fi
echo ""

# G3-G8: Comprehensive suite
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${YELLOW}G3-G8: Comprehensive Suite${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
if python3 "$SCRIPT_DIR/test_g3_g8_comprehensive.py"; then
    echo -e "${GREEN}✓ G3-G8 PASSED${NC}"
else
    echo -e "${RED}✗ G3-G8 FAILED${NC}"
    FAILED_GATES+=("G3-G8")
fi
echo ""

# Generate summary
echo -e "${BLUE}[4/5]${NC} Generating summary report..."

SUMMARY_FILE="$ARTIFACTS_DIR/behavioral_tests_summary.json"

cat > "$SUMMARY_FILE" << EOF
{
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "total_gates": 8,
  "gates_run": 8,
  "failed_gates": $(echo "${FAILED_GATES[@]}" | jq -R -s -c 'split(" ") | map(select(length > 0))'),
  "artifacts": {
    "g1_report": "$ARTIFACTS_DIR/g1_report.json",
    "g1_dashboard_transcript": "$ARTIFACTS_DIR/g1_dashboard_transcript.ndjson",
    "g1_overlay_transcript": "$ARTIFACTS_DIR/g1_overlay_transcript.ndjson",
    "g2_report": "$ARTIFACTS_DIR/g2_report.json",
    "g2_example_drafts": "$ARTIFACTS_DIR/example_drafts.json",
    "g3_g8_report": "$ARTIFACTS_DIR/g3_g8_comprehensive_report.json"
  }
}
EOF

echo -e "${GREEN}✓${NC} Summary saved: $SUMMARY_FILE"

# List all generated artifacts
echo -e "${BLUE}[5/5]${NC} Generated artifacts:"
ls -lh "$ARTIFACTS_DIR"/*report*.json "$ARTIFACTS_DIR"/*transcript*.ndjson "$ARTIFACTS_DIR"/example_drafts.json 2>/dev/null | awk '{print "  "$9" ("$5")"}'

# Final summary
echo ""
echo "================================================================================"
echo "  FINAL RESULTS"
echo "================================================================================"

if [ ${#FAILED_GATES[@]} -eq 0 ]; then
    echo -e "${GREEN}✅ ALL GATES PASSED${NC}"
    echo ""
    echo "Chat console is WORLD-CLASS and ready for production! 🎉"
    exit 0
else
    echo -e "${RED}❌ SOME GATES FAILED${NC}"
    echo ""
    echo "Failed gates: ${FAILED_GATES[*]}"
    echo ""
    echo "Review the detailed reports in:"
    echo "  $ARTIFACTS_DIR/"
    exit 1
fi
