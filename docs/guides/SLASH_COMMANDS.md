# Slash Commands - Quick Reference

Slash commands are **shortcuts** for ultra-efficient chat interactions. Instead of typing full sentences, use a `/command` to instantly trigger actions.

## 🎯 Why Slash Commands?

**Natural Language (slow)**:
```
"Can you draft an email to john@example.com saying we need to reschedule?"
```

**Slash Command (fast)**:
```
/draft john@example.com We need to reschedule
```

**Result**: Same action, 60% less typing! ⚡

---

## 📧 Email Commands

### `/draft recipient message`
Draft an email immediately. No confirmation needed when you provide both recipient and message.

**Examples**:
```
/draft john@example.com Hey, are you free tomorrow?
/draft alice@company.com, bob@company.com Meeting moved to 3pm
/draft team Can we push the deadline by 2 days?
```

### `/reply [message]`
Reply to the currently selected email.

**Examples**:
```
/reply Thanks for the update!
/reply Will do, thanks
/reply   (opens reply draft)
```

---

## 📅 Calendar Commands

### `/schedule person when`
Schedule a meeting with someone.

**Examples**:
```
/schedule Alice tomorrow 2pm
/schedule with Bob next Tuesday at 10am
/schedule team meeting Friday 3pm
```

---

## 📊 Information Commands

### `/summarize [topic]`
Get a quick summary. No confirmation needed.

**Examples**:
```
/summarize              (summarize urgent emails)
/summarize Alice        (summarize emails with Alice)
/summarize Q4 planning  (summarize emails about Q4 planning)
```

### `/search query`
Search your emails instantly.

**Examples**:
```
/search quarterly report
/search invoice from Alice
/search meeting notes
```

---

## ✅ Quick Actions

### `/done [email_id]`
Mark email as done. No confirmation needed for speed.

**Examples**:
```
/done           (done with current email)
/done abc123    (done with specific email)
```

### `/delete [email_id]`
Delete an email. **Requires confirmation** for safety.

**Examples**:
```
/delete         (delete current email)
/delete abc123  (delete specific email)
```

---

## ❓ Help

### `/help`
Show all available commands with examples.

---

## 🔑 Key Benefits

1. **Speed**: 50-70% less typing than natural language
2. **Clarity**: Explicit intent, no ambiguity
3. **Muscle Memory**: Same commands work everywhere (dashboard, overlay)
4. **Smart Expansion**: Commands expand into natural language for AI processing
5. **Safety Flags**: Destructive actions still require confirmation

---

## 🎨 How It Works

```
User types:     /draft john@example.com Hey there
                       ↓
Parsed:         command="draft"
                args="john@example.com Hey there"
                       ↓
Expanded:       "Draft an email to john@example.com saying: Hey there"
                       ↓
AI processes:   Understands intent perfectly
                       ↓
Result:         Email drafted immediately
```

---

## 💡 Pro Tips

1. **Autocomplete**: Type `/` to see all available commands
2. **Mix & Match**: You can use slash commands AND natural language in the same session
3. **No Confirmation**: `/done` and `/summarize` skip confirmations for speed
4. **Confirmations**: `/delete` always asks to confirm (safety first)
5. **Current Context**: `/reply` and `/done` work on currently selected email

---

## 🚀 Coming Soon

- `/delegate person task` - Delegate task to someone
- `/followup email days` - Set follow-up reminder
- `/snooze email days` - Snooze email
- Custom commands - Define your own shortcuts

---

## 📖 API Endpoint

Get available commands programmatically:

```bash
GET /api/chat/commands
```

Returns:
```json
{
  "commands": [
    {
      "name": "draft",
      "usage": "/draft recipient message",
      "description": "Draft email immediately",
      "example": "/draft john@example.com Hey, are you free tomorrow?"
    },
    ...
  ],
  "help": "Full help text"
}
```

---

**Remember**: Slash commands are optional! You can always use natural language. They're just a faster way to do common things. 🎯
