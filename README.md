# Executive AI Assistant

An AI-powered executive assistant that lives persistently on-screen, continuously screens your inbox and notifications, and surfaces only what matters—adapting to each executive's workstyle over time.

## Vision

This assistant behaves like a real EA would:
- **Persistent & Proactive**: Always-on overlay UI that summarizes salient/urgent items
- **Learning & Adaptive**: Learns your preferences (importance, urgency, verbosity)
- **Action-Oriented**: End-to-end email triage, calendar management, draft replies
- **Time-Aware**: Real-time screening with escalation for time-sensitive issues

## Key Capabilities

### Email Management
- Screen and rank incoming emails by importance
- Auto-categorize into: Urgent, Time-Sensitive, Approval Needed, FYI, Later, Spam/Trash
- Delete, archive, label, move, draft, and send emails (with confirmation policies)
- Draft replies in executive's tone with recommended actions

### Calendar Intelligence
- Read availability and check conflicts
- Create and modify calendar invites
- Propose reschedule windows considering attendee timezones
- Handle urgent meeting changes (e.g., "Meeting moved in 25 mins—approve?")

### Smart Notifications
- Surface only urgent/blocking/approval-required items
- Suppress duplicates and marketing noise
- Respect quiet hours and confirmation policies
- Learn from your clicks, overrides, and response times

## Quick Start

### Prerequisites
- Node.js 18+ or Python 3.10+
- Gmail/Google Workspace or Office 365 account
- Google Calendar or Office 365 Calendar

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/executive-ai-assistant.git
cd executive-ai-assistant

# Install dependencies
npm install  # or: pip install -r requirements.txt

# Configure environment
cp config/env.example config/.env
# Edit config/.env with your credentials

# Run development server
npm run dev  # or: python src/main.py
```

### Configuration

Edit `config/.env` to set:
- Email provider credentials (Gmail/O365 API keys)
- Calendar integration tokens
- AI model preferences
- Notification rules and trusted contacts

See `docs/configuration.md` for detailed setup instructions.

## User Preferences

The assistant adapts to your workstyle:

- **Verbosity Mode**: `minimal` | `adaptive` | `exhaustive`
- **Notify For**: urgent, blocking, approvals_required
- **Confirmation Policy**: Customizable rules for sending emails, deleting, calendar changes
- **Trusted Contacts**: Auto-approve actions for specified contacts

## Example Workflows

### Time-Pressing Reschedule
```
Incoming: "Can we move 4:00 PM meeting to 4:30 PM?" (received at 3:35 PM)
→ Assistant checks calendar for conflicts
→ "Acme sync moved 4:00 → 4:30 (in 25 mins). No conflicts. OK to reschedule?"
→ [Approve] [Suggest Alt] [Decline]
→ Auto-updates calendar and sends confirmation
```

### Daily Digest
Every weekday morning:
- Top urgent threads
- Pending approvals
- Upcoming deadlines
- Today's calendar risks/conflicts
- Quick replies (1-tap send)

## Architecture

```
/src          - Core application code
/docs         - Design notes and workflows
/config       - Configuration files and env templates
/tests        - Unit and integration tests
```

## Privacy & Security

- **PII Redaction**: Sensitive data redacted in logs
- **No Third-Party Sharing**: All data stays local or in your approved services
- **Audit Trail**: Full logging of actions with rationale
- **Principle of Least Privilege**: Minimal permissions requested

## Development Status

This project is in active development. See `docs/roadmap.md` for planned features.

## Contributing

Contributions welcome! Please read `docs/contributing.md` for guidelines.

## License

MIT License - see LICENSE file for details.

## Support

For issues or questions, please open a GitHub issue or refer to `docs/troubleshooting.md`.
