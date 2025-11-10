# Scripts Directory

Utility scripts for the Executive AI Assistant project.

## Directory Structure

### cleanup/
Calendar and test data cleanup scripts:
- `cleanup_calendar.py` - Clean up calendar events
- `cleanup_test_*.py` - Various test event cleanup scripts
- `delete_*.py` - Delete test events
- `final_calendar_cleanup.py` - Final calendar cleanup

### verification/
Scripts to verify system state:
- `check_*.py` - Check various system components
- `verify_*.py` - Verification scripts  
- `inspect_*.py` - Inspection utilities
- `list_*.py` - List calendar events

### debug/
Debugging utilities:
- `debug_events.py` - Debug calendar events
- `debug_full_response.py` - Debug API responses

### test-runners/
Test execution scripts:
- `run_g1_gate.py` - Run G1 gate test
- `run_g3_gate.py` - Run G3 gate test
- `run_integration_tests.py` - Run integration tests
- `run_python_tests.py` - Run Python unit tests
- `test_email_ben_fan.py` - Email drafting test
- `generate_shadow_mailbox.py` - Generate test mailbox

## Root-Level Scripts

Essential operational scripts remain in project root:
- `kill-all.sh` - Stop all services
- `start-all.sh` - Start all services
- `check-env.sh` - Verify environment configuration
- `cleanup.sh` - General cleanup

---

*Organized: 2025-11-08*
