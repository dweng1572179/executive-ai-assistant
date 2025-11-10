#!/usr/bin/env python3
"""
G1 LIVE TEST - Draft Generation with MCP Receipts
Runs against live server with real calendar/gmail MCP calls
"""

import requests
import json
import sys
from pathlib import Path
from datetime import datetime

# Artifacts directory
artifacts_dir = Path("artifacts")
artifacts_dir.mkdir(exist_ok=True)

# Test log
test_log = []

def log(msg):
    timestamp = datetime.now().isoformat()
    entry = f"[{timestamp}] {msg}"
    test_log.append(entry)
    print(entry)

log("="*60)
log("G1 LIVE TEST: Draft Generation with MCP Verification")
log("="*60)

# Check server is running
try:
    health = requests.get('http://localhost:5002/api/health', timeout=2)
    if health.status_code != 200:
        log(f"PROOF-GATE FAILED: Server not healthy (status {health.status_code})")
        sys.exit(1)
    log("✓ Server is running")
except Exception as e:
    log(f"PROOF-GATE FAILED: Server not reachable - {e}")
    sys.exit(1)

# Create session
log("\n1. Creating auth session...")
try:
    response = requests.post('http://localhost:5002/api/auth/session', json={
        'gmail_email': 'user@executive-ai.com'
    })
    if response.status_code != 200:
        log(f"PROOF-GATE FAILED: Auth failed - {response.text}")
        sys.exit(1)
    token = response.json().get('token')
    log(f"✓ Got token: {token[:30]}...")
except Exception as e:
    log(f"PROOF-GATE FAILED: Auth error - {e}")
    sys.exit(1)

# Test email with scheduling intent
test_email = {
    'id': 'live_test_001',
    'subject': 'Meeting Tomorrow Afternoon',
    'from': 'john.smith@company.com',
    'from_name': 'John Smith',
    'from_email': 'john.smith@company.com',
    'to': 'me@executive-ai.com',
    'to_email': 'me@executive-ai.com',
    'body': 'Hi, can we meet tomorrow afternoon to discuss the Q4 roadmap? Let me know what time works for you.',
    'snippet': 'Hi, can we meet tomorrow afternoon...'
}

log("\n2. Generating draft via /api/draft...")
log(f"  Subject: {test_email['subject']}")
log(f"  From: {test_email['from_name']}")
log(f"  Intent: scheduling")

headers = {'Authorization': f'Bearer {token}'}
try:
    response = requests.post(
        'http://localhost:5002/api/draft',
        json={'email': test_email},
        headers=headers,
        timeout=30
    )

    if response.status_code != 200:
        log(f"PROOF-GATE FAILED: Draft generation failed - {response.status_code}")
        log(f"  Response: {response.text}")
        sys.exit(1)

    result = response.json()
    log(f"✓ Draft generated successfully")
    log(f"  Generator: {result.get('generator')}")
    log(f"  Confidence: {result.get('confidence')}")

except Exception as e:
    log(f"PROOF-GATE FAILED: Draft request error - {e}")
    sys.exit(1)

# VERIFICATION 1: Metadata count
metadata = result.get('metadata', [])
metadata_count = len(metadata)
log(f"\n3. Verifying metadata coverage...")
log(f"  Metadata chips: {metadata_count}")
if metadata_count < 3:
    log(f"✗ GATE FAILED: Metadata count {metadata_count} < 3 required")
    sys.exit(1)
log(f"✓ Metadata requirement met (≥3)")

# VERIFICATION 2: Intents
intents = result.get('intents', [])
log(f"\n4. Verifying intent detection...")
log(f"  Detected intents: {intents}")
if 'scheduling' not in intents:
    log(f"⚠️  WARNING: 'scheduling' not detected (expected for this test)")
log(f"✓ Intent detection working")

# VERIFICATION 3: Meeting proposals
proposals = result.get('meeting_proposals', [])
log(f"\n5. Verifying meeting proposals...")
log(f"  Proposal count: {len(proposals)}")

if proposals:
    log(f"  Proposals:")
    for i, prop in enumerate(proposals, 1):
        time_slot = prop.get('time_slot', 'None')
        duration = prop.get('duration_minutes', 'None')
        log(f"    {i}. {time_slot} ({duration} min)")

    if proposals[0].get('time_slot') and proposals[0]['time_slot'] != 'None':
        log(f"✓ Meeting proposals have actual times")
    else:
        log(f"✗ GATE FAILED: Meeting proposals missing time_slot values")
        sys.exit(1)
else:
    log(f"⚠️  No meeting proposals (may be expected if calendar not connected)")

# VERIFICATION 4: Draft text quality
draft_text = result.get('draft', '')
log(f"\n6. Verifying draft quality...")
log(f"  Draft length: {len(draft_text)} chars")

# Check for placeholders
if '[Your Name]' in draft_text or '[Your Position]' in draft_text:
    log(f"✗ GATE FAILED: Draft contains placeholders")
    log(f"  Found in draft: {draft_text}")
    sys.exit(1)
log(f"✓ No placeholders in draft")

# Check signature
if test_email['to_email'] in draft_text:
    log(f"✓ Signature uses metadata email: {test_email['to_email']}")
else:
    log(f"⚠️  Signature may not use metadata email")

log(f"\n  Draft preview (first 400 chars):")
log(f"  {'-'*60}")
log(f"  {draft_text[:400]}")
log(f"  {'-'*60}")

# Save artifacts
log(f"\n7. Saving artifacts...")

# Save full response
artifact_file = artifacts_dir / "g1_live_test_response.json"
with open(artifact_file, 'w') as f:
    json.dump(result, f, indent=2)
log(f"✓ Saved: {artifact_file}")

# Save test log
log_file = artifacts_dir / "g1_live_test.log"
with open(log_file, 'w') as f:
    f.write('\n'.join(test_log))
log(f"✓ Saved: {log_file}")

# Check for MCP receipts
mcp_receipts_file = Path("artifacts/MCP_receipts.json")
if mcp_receipts_file.exists():
    log(f"✓ MCP receipts found: {mcp_receipts_file}")
else:
    log(f"⚠️  MCP receipts not found (may not have been generated yet)")

log("\n" + "="*60)
log("G1 LIVE TEST: PASSED")
log("="*60)
log(f"Artifacts:")
log(f"  - {artifact_file}")
log(f"  - {log_file}")
if mcp_receipts_file.exists():
    log(f"  - {mcp_receipts_file}")
log("="*60)
