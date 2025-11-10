"""
Prompt Templates - Email reply templates and prompts for AI

Provides structured prompts for different email types and tones.
"""

from typing import Dict, Optional


class PromptTemplates:
    """Email prompt templates for AI generation."""

    def __init__(self, tone: str = "professional"):
        """
        Initialize templates with specific tone.

        Args:
            tone: Writing tone - 'professional', 'friendly', 'concise'
        """
        self.tone = tone

    def get_system_prompt(self) -> str:
        """Get system prompt for AI based on tone."""
        return (
            "You are writing an email reply on behalf of an executive. "
            "Read the conversation thread carefully and reply naturally to continue the discussion. "
            "Be professional, direct, and helpful. Keep it concise (under 150 words). "
            "\n\n"
            "CRITICAL SAFETY RULES:\n"
            "❌ NEVER invent specific times (like '2:30 PM') without seeing available time slots\n"
            "❌ NEVER commit to meetings without calendar availability being provided\n"
            "❌ If asked to meet but NO availability shown, say 'What time works best for you?'\n"
            "✅ ONLY suggest specific times if 'Available times:' section is provided below\n"
            "✅ If meeting link is provided, ALWAYS include it in your response\n"
            "✅ If Calendly link provided, encourage them to book directly\n"
            "✅ If Google Meet link provided, include it when proposing a specific time\n"
            "\n\n"
            "MEETING INTENTS:\n"
            "- Meeting Request: They want to schedule → Provide times OR Calendly link\n"
            "- RSVP: They invited you → Accept/Decline clearly with reason\n"
            "- Reschedule: They need to change time → Provide new times OR Calendly link\n"
            "\n"
            "Format as: SUBJECT: [subject]\\n\\nBODY: [your reply]"
        )

    def get_user_prompt(self, context: Dict) -> str:
        """
        Build user prompt based on email context.

        Args:
            context: Dict with 'from', 'subject', 'body', 'intent', 'calendar_availability', etc.

        Returns:
            Formatted prompt string
        """
        sender = context.get("from", "Unknown")
        subject = context.get("subject", "")
        body = context.get("body", "")
        intent = context.get("intent", "other")
        availability = context.get("calendar_availability", None)
        custom = context.get("custom_instructions", "")
        thread_history = context.get("thread_history", [])
        entities = context.get("entities", {})

        # CRITICAL: Show extracted entities FIRST so GPT-4o doesn't miss them
        prompt = ""

        # Highlight key entities extracted from the thread
        if entities:
            important_items = []
            if entities.get("products"):
                important_items.extend(entities["products"])
            if entities.get("amounts"):
                important_items.extend(entities["amounts"])
            if entities.get("key_phrases"):
                important_items.extend(entities["key_phrases"][:5])

            if important_items:
                prompt += f"KEY TOPICS TO ADDRESS: {', '.join(set(important_items))}\n\n"

        # Show conversation thread if available
        if thread_history:
            prompt += f"EMAIL THREAD:\n\n"
            for i, prev_msg in enumerate(thread_history[-5:], 1):  # Last 5 messages
                prev_from = prev_msg.get("from", "Unknown")
                prev_subject = prev_msg.get("subject", "")
                prev_body = prev_msg.get("body", "")[:800]  # Increased from 500 to 800 chars
                prompt += f"[{i}] FROM: {prev_from}\n"
                if prev_subject and prev_subject != subject:
                    prompt += f"    SUBJECT: {prev_subject}\n"
                prompt += f"{prev_body}\n\n"
            prompt += "---\n\n"

        # Show current email
        prompt += f"LATEST EMAIL (reply to this):\n"
        prompt += f"FROM: {sender}\n"
        prompt += f"SUBJECT: {subject}\n\n"
        prompt += f"{body}\n\n"

        # Add context-specific notes (keep minimal)
        context_notes = []

        # Handle different meeting intents
        if intent == "meeting_request" and availability:
            context_notes.append("Available times:")
            for i, slot in enumerate(availability[:3], 1):
                start = slot["start"].strftime("%A, %B %d at %I:%M %p")
                duration = slot.get("duration_minutes", 30)
                context_notes.append(f"  • {start} ({duration} min)")

        elif intent == "meeting_rsvp":
            # Check if meeting details were parsed from ICS
            meeting_details = context.get("meeting_details", {})
            if meeting_details:
                context_notes.append(f"Meeting Invitation:")
                context_notes.append(f"  • Title: {meeting_details.get('title', 'N/A')}")
                if meeting_details.get('start'):
                    start_time = meeting_details['start'].strftime("%A, %B %d at %I:%M %p")
                    context_notes.append(f"  • Time: {start_time}")
                if meeting_details.get('location'):
                    context_notes.append(f"  • Location: {meeting_details.get('location')}")
                context_notes.append(f"  • Respond with: Accept, Decline, or Tentative")

        elif intent == "meeting_reschedule" and availability:
            context_notes.append("New available times:")
            for i, slot in enumerate(availability[:3], 1):
                start = slot["start"].strftime("%A, %B %d at %I:%M %p")
                duration = slot.get("duration_minutes", 30)
                context_notes.append(f"  • {start} ({duration} min)")

        # Add custom instructions if provided
        if custom:
            context_notes.append(f"\nNotes: {custom}")

        if context_notes:
            prompt += "\n" + "\n".join(context_notes) + "\n"

        return prompt

    def get_quick_response(self, response_type: str, details: Dict) -> Dict:
        """
        Get pre-formatted quick responses.

        Args:
            response_type: 'approve', 'decline', 'acknowledge', 'need_info'
            details: Context details (subject, reason, etc.)

        Returns:
            Dict with 'subject' and 'body'
        """
        subject = details.get("subject", "")
        reason = details.get("reason", "")

        templates = {
            "approve": {"subject": f"Re: {subject}", "body": f"Approved.{' ' + reason if reason else ''}\n\nThanks."},
            "decline": {
                "subject": f"Re: {subject}",
                "body": f"I'll have to pass on this.{' ' + reason if reason else ''}\n\nThanks for thinking of me.",
            },
            "acknowledge": {"subject": f"Re: {subject}", "body": "Got it. Thanks for the update."},
            "need_info": {
                "subject": f"Re: {subject}",
                "body": "Thanks for reaching out. Could you provide a bit more context?\n\n"
                f"{reason if reason else 'I want to make sure I understand the full picture before responding.'}",
            },
            "meeting_accepted": {
                "subject": f"Re: {subject}",
                "body": f"Works for me. I've added it to my calendar.{' ' + reason if reason else ''}",
            },
            "meeting_declined": {
                "subject": f"Re: {subject}",
                "body": f"I'm not available at that time.{' ' + reason if reason else ''}\n\n"
                "Let me know if you'd like to find another time.",
            },
            "thanks": {"subject": f"Re: {subject}", "body": "Thank you!"},
        }

        return templates.get(
            response_type, {"subject": f"Re: {subject}", "body": "Thanks for your email. I'll get back to you soon."}
        )

    def get_meeting_reschedule_template(self, original_time: str, new_time_options: list) -> str:
        """
        Generate meeting reschedule email.

        Args:
            original_time: Original meeting time
            new_time_options: List of alternative time options

        Returns:
            Formatted email body
        """
        body = f"I need to reschedule our meeting originally planned for {original_time}.\n\n"

        if new_time_options:
            body += "Would any of these times work instead?\n\n"
            for i, option in enumerate(new_time_options, 1):
                body += f"{i}. {option}\n"
            body += "\nLet me know what works for you."
        else:
            body += "Could you suggest a few alternative times that work for you?\n\n"
            body += "Thanks for your flexibility."

        return body

    def get_approval_template(self, approval_type: str, approved: bool, comments: str = "") -> str:
        """
        Generate approval response.

        Args:
            approval_type: Type of approval (budget, document, proposal, etc.)
            approved: Whether approved or not
            comments: Additional comments

        Returns:
            Formatted email body
        """
        if approved:
            body = f"I've reviewed the {approval_type} and approve moving forward."
        else:
            body = f"I've reviewed the {approval_type} and have some concerns before approving."

        if comments:
            body += f"\n\n{comments}"

        if approved:
            body += "\n\nPlease proceed."
        else:
            body += "\n\nLet's discuss further."

        return body

    def get_out_of_office_template(self, return_date: str, urgent_contact: Optional[str] = None) -> str:
        """
        Generate out-of-office auto-reply.

        Args:
            return_date: Date of return
            urgent_contact: Alternative contact for urgent matters

        Returns:
            Formatted out-of-office message
        """
        body = f"Thank you for your email. I'm currently out of office and will return on {return_date}.\n\n"
        body += "I'll have limited access to email during this time.\n\n"

        if urgent_contact:
            body += f"For urgent matters, please contact {urgent_contact}.\n\n"

        body += f"I'll respond to your message when I return on {return_date}."

        return body

    def get_delegation_template(self, delegate_name: str, delegate_email: str, reason: str = "") -> str:
        """
        Generate delegation email.

        Args:
            delegate_name: Name of person to delegate to
            delegate_email: Email of delegate
            reason: Reason for delegation

        Returns:
            Formatted delegation message
        """
        body = f"I'm connecting you with {delegate_name} ({delegate_email}) "
        body += "who can help with this request.\n\n"

        if reason:
            body += f"{reason}\n\n"

        body += f"{delegate_name}, please take this from here.\n\n"
        body += "Thanks to both."

        return body
