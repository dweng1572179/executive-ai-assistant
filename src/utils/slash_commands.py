#!/usr/bin/env python3
"""
Slash Commands for Chat Console
Provides efficient shortcuts for common actions

Usage:
    /draft recipient message - Draft email immediately
    /reply - Reply to current email
    /schedule person when - Schedule meeting
    /summarize - Summarize urgent emails
    /done email_id - Mark email as done
    /delete email_id - Delete email
    /search query - Search emails
"""

import re
from typing import Optional, Dict, Any, Tuple


class SlashCommand:
    """Represents a parsed slash command"""
    def __init__(self, command: str, args: str = "", raw_input: str = ""):
        self.command = command
        self.args = args
        self.raw_input = raw_input


def parse_slash_command(message: str) -> Optional[SlashCommand]:
    """
    Parse a slash command from user input.

    Returns SlashCommand if message starts with /, otherwise None.

    Examples:
        "/draft john@example.com Hey, are you free tomorrow?"
            -> SlashCommand(command="draft", args="john@example.com Hey, are you free tomorrow?")
        "/schedule with Alice tomorrow at 2pm"
            -> SlashCommand(command="schedule", args="with Alice tomorrow at 2pm")
        "/summarize"
            -> SlashCommand(command="summarize", args="")
    """
    if not message.strip().startswith('/'):
        return None

    # Remove leading slash and split
    without_slash = message.strip()[1:]

    # Split on first whitespace
    parts = without_slash.split(None, 1)

    if not parts:
        return None

    command = parts[0].lower()
    args = parts[1] if len(parts) > 1 else ""

    return SlashCommand(command=command, args=args, raw_input=message)


def expand_slash_command(cmd: SlashCommand) -> Dict[str, Any]:
    """
    Expand a slash command into a structured action.

    Returns a dict with:
        - action: The action type (draft, reply, schedule, etc.)
        - params: Parameters extracted from the command
        - natural_language: Expanded natural language version for AI processing
    """
    command = cmd.command
    args = cmd.args

    if command == "draft":
        # Parse: /draft recipient message
        # Example: /draft john@example.com Hey, are you free?
        # Example: /draft email ben fan for acquisition proposal
        if not args.strip():
            return {
                "action": "error",
                "message": "Usage: /draft recipient message\nExample: /draft john@example.com Hey there!"
            }

        # Clean up args - remove leading action verbs
        cleaned_args = args.strip()
        action_verbs = ['email', 'send', 'to']
        for verb in action_verbs:
            if cleaned_args.lower().startswith(verb + ' '):
                cleaned_args = cleaned_args[len(verb):].strip()
                break

        # Strategy 1: Look for email address (contains @)
        email_match = re.search(r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', cleaned_args)
        if email_match:
            recipient = email_match.group(1)
            # Message is everything after the email
            message = cleaned_args[email_match.end():].strip()
            # Remove leading prepositions
            for prep in ['for', 'about', 'regarding', 'saying', 'that']:
                if message.lower().startswith(prep + ' '):
                    message = message[len(prep):].strip()
                    break
        else:
            # Strategy 2: Look for name + message separator
            # Matches: "Name" or "First Last" + separator keyword + message
            name_pattern = re.match(
                r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s+(?:for|about|regarding|saying|that|on)\s+(.+)',
                cleaned_args,
                re.IGNORECASE
            )
            if name_pattern:
                recipient = name_pattern.group(1).strip()
                message = name_pattern.group(2).strip()
            else:
                # Strategy 3: Fall back to first word/phrase as recipient
                match = re.match(r'([^\s]+)\s+(.+)', cleaned_args, re.DOTALL)
                if match:
                    recipient = match.group(1)
                    message = match.group(2)
                else:
                    return {
                        "action": "error",
                        "message": "Usage: /draft recipient message\nExample: /draft john@example.com Hey there!"
                    }

        if recipient and message:
            return {
                "action": "draft",
                "params": {
                    "recipient": recipient,
                    "content": message
                },
                "natural_language": f"Draft an email to {recipient} saying: {message}",
                "skip_confirmation": False
            }
        else:
            return {
                "action": "error",
                "message": "Usage: /draft recipient message\nExample: /draft john@example.com Hey there!"
            }

    elif command == "reply":
        # /reply [message]
        if args:
            return {
                "action": "reply",
                "params": {
                    "content": args
                },
                "natural_language": f"Reply to the current email saying: {args}",
                "skip_confirmation": False
            }
        else:
            return {
                "action": "reply",
                "params": {},
                "natural_language": "Reply to the current email",
                "skip_confirmation": False
            }

    elif command == "schedule":
        # /schedule [with] person [at/on] time
        # Examples:
        #   /schedule with Alice tomorrow at 2pm
        #   /schedule Alice next Tuesday
        return {
            "action": "schedule",
            "params": {
                "raw_instruction": args
            },
            "natural_language": f"Schedule a meeting {args}",
            "skip_confirmation": False
        }

    elif command == "summarize":
        # /summarize [topic/person]
        if args:
            return {
                "action": "summarize",
                "params": {
                    "topic": args
                },
                "natural_language": f"Summarize emails about {args}",
                "skip_confirmation": True  # Summaries are safe
            }
        else:
            return {
                "action": "summarize",
                "params": {},
                "natural_language": "Summarize urgent emails",
                "skip_confirmation": True
            }

    elif command == "done":
        # /done [email_id]
        return {
            "action": "done",
            "params": {
                "email_id": args.strip() if args else None
            },
            "natural_language": f"Mark email {args} as done" if args else "Mark current email as done",
            "skip_confirmation": True
        }

    elif command == "delete":
        # /delete [email_id]
        return {
            "action": "delete",
            "params": {
                "email_id": args.strip() if args else None
            },
            "natural_language": f"Delete email {args}" if args else "Delete current email",
            "skip_confirmation": False  # Deletions require confirmation
        }

    elif command == "search":
        # /search query
        return {
            "action": "search",
            "params": {
                "query": args
            },
            "natural_language": f"Search emails for: {args}",
            "skip_confirmation": True
        }

    elif command == "help":
        # /help
        return {
            "action": "help",
            "params": {},
            "message": get_help_text(),
            "skip_confirmation": True
        }

    else:
        return {
            "action": "error",
            "message": f"Unknown command: /{command}. Type /help for available commands."
        }


def get_help_text() -> str:
    """Return help text for all available slash commands"""
    return """**Available Slash Commands:**

📧 **Email Actions**
  `/draft recipient message` - Draft email immediately
  `/reply [message]` - Reply to current email

📅 **Calendar**
  `/schedule person when` - Schedule meeting (e.g., /schedule Alice tomorrow 2pm)

📊 **Information**
  `/summarize [topic]` - Summarize emails (all urgent if no topic)
  `/search query` - Search emails

✅ **Quick Actions**
  `/done [email_id]` - Mark email as done
  `/delete [email_id]` - Delete email

❓ **Help**
  `/help` - Show this help message

**Tips:**
- Slash commands are shortcuts - you can always use natural language too!
- Commands like /done and /summarize skip confirmations for speed
- Use /draft for the fastest email composition
"""


def get_available_commands() -> list:
    """Return list of available command names for autocomplete"""
    return [
        "draft",
        "reply",
        "schedule",
        "summarize",
        "done",
        "delete",
        "search",
        "help"
    ]
