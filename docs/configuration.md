# Configuration Guide

## Overview

The Executive AI Assistant is configured via environment variables stored in `config/.env`. This guide walks through all configuration options.

## Setup

1. Copy the example configuration:
   ```bash
   cp config/env.example config/.env
   ```

2. Edit `config/.env` with your values

3. Restart the assistant to apply changes

## Configuration Sections

### Email Provider

Choose between Gmail/Google Workspace or Office 365.

#### Gmail/Google Workspace

```bash
EMAIL_PROVIDER=gmail
GMAIL_CLIENT_ID=your-client-id.apps.googleusercontent.com
GMAIL_CLIENT_SECRET=your-client-secret
GMAIL_REFRESH_TOKEN=your-refresh-token
```

**How to get Gmail credentials**:
1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project or select existing
3. Enable Gmail API
4. Create OAuth 2.0 credentials
5. Download credentials and extract client ID/secret
6. Use OAuth playground or helper script to get refresh token

#### Office 365

```bash
EMAIL_PROVIDER=office365
O365_CLIENT_ID=your-o365-client-id
O365_CLIENT_SECRET=your-o365-client-secret
O365_TENANT_ID=your-tenant-id
O365_REFRESH_TOKEN=your-refresh-token
```

**How to get O365 credentials**:
1. Go to [Azure Portal](https://portal.azure.com)
2. Register a new application
3. Grant Mail.Read, Mail.Send permissions
4. Create client secret
5. Use OAuth flow to get refresh token

### Calendar Provider

Similar to email, choose your calendar provider.

```bash
CALENDAR_PROVIDER=google  # or: office365
GOOGLE_CALENDAR_CLIENT_ID=...
GOOGLE_CALENDAR_CLIENT_SECRET=...
GOOGLE_CALENDAR_REFRESH_TOKEN=...
```

### AI Model

Configure the AI model for drafting emails and analyzing content.

```bash
AI_MODEL_PROVIDER=openai  # Options: openai, anthropic, local
OPENAI_API_KEY=sk-your-api-key
AI_MODEL_NAME=gpt-4-turbo  # or: gpt-3.5-turbo, claude-3-opus
AI_TEMPERATURE=0.7  # 0.0-1.0, lower = more deterministic
```

**Recommended models**:
- **GPT-4 Turbo**: Best quality, good for complex drafting
- **GPT-3.5 Turbo**: Faster, cheaper, good for simple tasks
- **Claude 3 Opus**: Excellent at following tone/style

### User Preferences

Customize how the assistant behaves for you.

#### Verbosity Mode

```bash
VERBOSITY_MODE=adaptive  # Options: minimal, adaptive, exhaustive
```

- **minimal**: Show only urgent items, terse summaries
- **adaptive**: Learn your preference over time
- **exhaustive**: Show all details, full context

#### Notification Settings

```bash
NOTIFY_FOR=urgent,blocking,approvals_required
```

Comma-separated list. Options:
- `urgent`: High-priority senders, urgent keywords
- `blocking`: Time-sensitive issues
- `approvals_required`: Items needing your approval
- `fyi`: Informational updates
- `all`: Notify for everything

#### Quiet Hours

```bash
QUIET_HOURS_ENABLED=true
QUIET_HOURS_START=22:00  # 10:00 PM
QUIET_HOURS_END=07:00    # 7:00 AM
```

During quiet hours:
- Non-urgent notifications suppressed
- Urgent/emergency items still notify
- Queued items shown in morning digest

### Confirmation Policies

Control when the assistant asks for confirmation.

```bash
# Send emails
CONFIRM_SEND_EMAILS=ask-unless-trusted-contact
# Options: ask, ask-unless-trusted-contact, auto

# Delete emails
CONFIRM_DELETE_EMAILS=ask
# Options: ask, auto

# Calendar changes
CONFIRM_CALENDAR_CHANGES=ask-unless-trivial-shift
# Options: ask, ask-unless-trivial-shift, auto
```

**Trusted Contacts**:
```bash
TRUSTED_CONTACTS=ceo@company.com,trusted@partner.com
```

Emails to/from trusted contacts can bypass confirmation (if policy allows).

### Categorization Rules

Fine-tune how emails are categorized.

```bash
# Time threshold for "urgent" (in minutes)
URGENT_DEADLINE_THRESHOLD=60

# Threshold for meeting change alerts (in minutes)
MEETING_CHANGE_THRESHOLD=60

# High-priority domains (comma-separated)
HIGH_PRIORITY_DOMAINS=company.com,importantclient.com
```

### UI Configuration

Customize the overlay interface.

```bash
UI_MODE=overlay  # Options: overlay, sidebar, popup
UI_POSITION=top-right  # Options: top-left, top-right, bottom-left, bottom-right
UI_THEME=light  # Options: light, dark, auto
```

### Learning & Analytics

```bash
LEARNING_ENABLED=true
PII_REDACTION_ENABLED=true
AUDIT_TRAIL_ENABLED=true
LOG_LEVEL=info  # Options: debug, info, warn, error
```

### Database

Store preferences and learning data.

```bash
DB_TYPE=sqlite  # Options: sqlite, postgres, mongodb
DB_PATH=./data/assistant.db  # For SQLite

# PostgreSQL (if using)
# DB_HOST=localhost
# DB_PORT=5432
# DB_NAME=executive_assistant
# DB_USER=your-db-user
# DB_PASSWORD=your-db-password
```

### Security

```bash
# Generate with: openssl rand -hex 32
ENCRYPTION_KEY=your-32-byte-hex-key
SESSION_SECRET=your-session-secret
```

**Generate secure keys**:
```bash
openssl rand -hex 32
```

### Development

```bash
NODE_ENV=development  # Options: development, production, test
PORT=3000
DEBUG=false
```

## Testing Your Configuration

Run the assistant in test mode:

```bash
python src/main.py --test-config
```

This will validate:
- Email provider connection
- Calendar provider connection
- AI model API key
- Database connectivity
- All required fields present

## Common Issues

### "Authentication failed" for Gmail/O365
- Check that client ID/secret are correct
- Ensure refresh token is valid (they can expire)
- Verify API is enabled in Cloud Console/Azure Portal

### "API key invalid" for AI model
- Check for typos in API key
- Verify API key has sufficient quota
- Ensure correct provider selected (openai vs anthropic)

### "Database connection failed"
- For SQLite: ensure `data/` directory exists
- For PostgreSQL: verify host, port, credentials
- Check firewall/network settings

## Advanced Configuration

See `docs/advanced_config.md` for:
- Custom categorization rules
- Email templates
- Learning model tuning
- Multi-user setups
