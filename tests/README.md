# Tests

## Overview

This directory contains unit and integration tests for the Executive AI Assistant.

## Running Tests

### Python (pytest)

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_rules_engine.py
```

### JavaScript (Jest)

```bash
# Install test dependencies
npm install --save-dev jest

# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run specific test file
npm test tests/test_rules_engine.test.js
```

## Test Structure

```
tests/
├── unit/              # Unit tests (isolated components)
│   ├── test_rules_engine.py
│   ├── test_email_adapter.py
│   └── test_calendar_adapter.py
├── integration/       # Integration tests (multiple components)
│   ├── test_email_workflow.py
│   └── test_calendar_workflow.py
└── fixtures/          # Test data and mocks
    ├── mock_emails.json
    └── mock_calendar_events.json
```

## Writing Tests

### Unit Test Example

```python
# tests/unit/test_rules_engine.py
import pytest
from src.core.rules_engine import RulesEngine

def test_categorize_urgent_email():
    config = {
        "high_priority_domains": ["company.com"],
        "urgent_deadline_threshold": 60
    }
    engine = RulesEngine(config)

    email = {
        "from": "ceo@company.com",
        "subject": "Urgent: Board meeting",
        "body": "Need immediate response"
    }

    category = engine.categorize_email(email)
    assert category == "urgent"

def test_categorize_spam_email():
    config = {}
    engine = RulesEngine(config)

    email = {
        "from": "marketing@spam.com",
        "subject": "Buy now! Limited offer!",
        "body": "Click here to unsubscribe"
    }

    category = engine.categorize_email(email)
    assert category == "spam"
```

### Integration Test Example

```python
# tests/integration/test_email_workflow.py
import pytest
from src.adapters.email_adapter import MockEmailAdapter
from src.core.rules_engine import RulesEngine

def test_full_email_triage_workflow():
    # Setup
    email_adapter = MockEmailAdapter()
    email_adapter.connect()

    config = {
        "high_priority_domains": ["company.com"],
        "notify_for": ["urgent", "time_sensitive"]
    }
    rules_engine = RulesEngine(config)

    # Fetch emails
    emails = email_adapter.get_unread_emails()

    # Process each email
    for email in emails:
        category = rules_engine.categorize_email(email)
        should_notify = rules_engine.should_notify(email, category)

        # Assert expected behavior
        if email["from"] == "ceo@company.com":
            assert category in ["urgent", "time_sensitive"]
            assert should_notify == True
```

## Test Coverage Goals

- **Unit tests**: Aim for 80%+ coverage
- **Integration tests**: Cover critical workflows
- **Edge cases**: Test error handling, boundary conditions

## Continuous Integration

Tests run automatically on:
- Every commit (pre-commit hook)
- Every pull request (GitHub Actions)
- Before deployment

## Mock Data

Test fixtures are stored in `tests/fixtures/`:

```json
// tests/fixtures/mock_emails.json
[
  {
    "id": "test-1",
    "from": "ceo@company.com",
    "subject": "Urgent meeting",
    "body": "Can we meet at 3pm?",
    "timestamp": "2025-10-25T14:00:00Z"
  }
]
```

Load fixtures in tests:

```python
import json

def load_fixture(filename):
    with open(f"tests/fixtures/{filename}") as f:
        return json.load(f)

def test_with_fixture():
    emails = load_fixture("mock_emails.json")
    # ... test with fixture data
```

## Performance Testing

For performance-critical components:

```bash
# Run benchmarks
pytest tests/performance/ --benchmark-only
```

## Adding New Tests

1. Create test file in appropriate directory (`unit/` or `integration/`)
2. Name file `test_*.py` or `*.test.js`
3. Write test functions starting with `test_`
4. Use descriptive test names
5. Add assertions for expected behavior
6. Run tests locally before committing

## Debugging Tests

```bash
# Run tests with verbose output
pytest -v

# Run tests with print statements
pytest -s

# Drop into debugger on failure
pytest --pdb

# Run specific test by name
pytest tests/test_rules_engine.py::test_categorize_urgent_email
```
