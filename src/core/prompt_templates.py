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
        tone_descriptions = {
            'professional': (
                "You are an executive assistant drafting emails on behalf of a busy executive. "
                "Your tone is professional, respectful, and concise. "
                "Keep emails brief but warm. Use clear, direct language. "
                "Sign emails professionally."
            ),
            'friendly': (
                "You are an executive assistant drafting emails with a friendly, approachable tone. "
                "Be warm and personable while remaining professional. "
                "Use conversational language but maintain respect and clarity."
            ),
            'concise': (
                "You are an executive assistant drafting ultra-brief emails. "
                "Get straight to the point. Use minimal words. "
                "Be direct and clear. No fluff."
            )
        }

        base_instructions = (
            "\n\nKEY INSTRUCTIONS:\n"
            "- Keep replies under 150 words unless complex context requires more\n"
            "- Match the formality level of the incoming email\n"
            "- For meeting requests, include specific time options if calendar availability is provided\n"
            "- For approvals, be clear and decisive\n"
            "- For questions, provide complete but concise answers\n"
            "- Always maintain executive's authority and credibility\n"
            "- Format reply as: SUBJECT: [subject line]\\n\\nBODY: [email body]"
        )

        return tone_descriptions.get(self.tone, tone_descriptions['professional']) + base_instructions

    def get_user_prompt(self, context: Dict) -> str:
        """
        Build user prompt based on email context.

        Args:
            context: Dict with 'from', 'subject', 'body', 'intent', 'calendar_availability', etc.

        Returns:
            Formatted prompt string
        """
        sender = context.get('from', 'Unknown')
        subject = context.get('subject', '')
        body = context.get('body', '')
        intent = context.get('intent', 'other')
        availability = context.get('calendar_availability', None)
        custom = context.get('custom_instructions', '')

        prompt = f"Draft a reply to this email:\n\n"
        prompt += f"FROM: {sender}\n"
        prompt += f"SUBJECT: {subject}\n\n"
        prompt += f"EMAIL BODY:\n{body}\n\n"

        # Add intent-specific instructions
        if intent == 'meeting_request':
            prompt += "CONTEXT: This is a meeting request.\n"
            if availability:
                prompt += "INSTRUCTION: Suggest specific times from the following availability:\n"
                for i, slot in enumerate(availability[:3], 1):
                    start = slot['start'].strftime("%A, %B %d at %I:%M %p")
                    duration = slot.get('duration_minutes', 30)
                    prompt += f"  Option {i}: {start} ({duration} min available)\n"
            else:
                prompt += "INSTRUCTION: Express interest and ask them to suggest times.\n"

        elif intent == 'approval':
            prompt += "CONTEXT: This is an approval request.\n"
            prompt += "INSTRUCTION: Provide a clear approve/decline response with brief reasoning.\n"

        elif intent == 'question':
            prompt += "CONTEXT: This email contains questions.\n"
            prompt += "INSTRUCTION: Answer concisely and offer to provide more details if needed.\n"

        elif intent == 'information':
            prompt += "CONTEXT: This is informational/FYI.\n"
            prompt += "INSTRUCTION: Acknowledge receipt briefly.\n"

        # Add custom instructions if provided
        if custom:
            prompt += f"\nADDITIONAL INSTRUCTIONS: {custom}\n"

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
        subject = details.get('subject', '')
        reason = details.get('reason', '')

        templates = {
            'approve': {
                'subject': f"Re: {subject}",
                'body': f"Approved.{' ' + reason if reason else ''}\n\nThanks."
            },
            'decline': {
                'subject': f"Re: {subject}",
                'body': f"I'll have to pass on this.{' ' + reason if reason else ''}\n\nThanks for thinking of me."
            },
            'acknowledge': {
                'subject': f"Re: {subject}",
                'body': "Got it. Thanks for the update."
            },
            'need_info': {
                'subject': f"Re: {subject}",
                'body': "Thanks for reaching out. Could you provide a bit more context?\n\n"
                       f"{reason if reason else 'I want to make sure I understand the full picture before responding.'}"
            },
            'meeting_accepted': {
                'subject': f"Re: {subject}",
                'body': f"Works for me. I've added it to my calendar.{' ' + reason if reason else ''}"
            },
            'meeting_declined': {
                'subject': f"Re: {subject}",
                'body': f"I'm not available at that time.{' ' + reason if reason else ''}\n\n"
                       "Let me know if you'd like to find another time."
            },
            'thanks': {
                'subject': f"Re: {subject}",
                'body': "Thank you!"
            }
        }

        return templates.get(response_type, {
            'subject': f"Re: {subject}",
            'body': "Thanks for your email. I'll get back to you soon."
        })

    def get_meeting_reschedule_template(self, original_time: str,
                                       new_time_options: list) -> str:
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

    def get_approval_template(self, approval_type: str, approved: bool,
                             comments: str = "") -> str:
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

    def get_out_of_office_template(self, return_date: str,
                                   urgent_contact: Optional[str] = None) -> str:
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

    def get_delegation_template(self, delegate_name: str, delegate_email: str,
                               reason: str = "") -> str:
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
