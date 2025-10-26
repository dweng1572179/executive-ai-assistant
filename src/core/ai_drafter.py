"""
AI Email Drafter - Generate contextual email replies using AI

This module uses OpenAI/Anthropic to draft intelligent email replies
that match the executive's tone and context.
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta
import re


class AIDrafter:
    """AI-powered email reply drafter."""

    def __init__(self, api_key: str, model: str = "gpt-4", tone: str = "professional"):
        """
        Initialize AI drafter.

        Args:
            api_key: OpenAI API key
            model: Model to use (gpt-4, gpt-3.5-turbo, etc.)
            tone: Writing tone (professional, friendly, concise)
        """
        self.api_key = api_key
        self.model = model
        self.tone = tone
        self.client = None

    def connect(self) -> bool:
        """Initialize OpenAI client."""
        try:
            import openai
            self.client = openai.OpenAI(api_key=self.api_key)
            print("🤖 AIDrafter: Connected to OpenAI API")
            return True
        except ImportError:
            print("❌ AIDrafter: openai package not installed")
            print("   Run: pip install openai")
            return False
        except Exception as e:
            print(f"❌ AIDrafter: Failed to connect - {e}")
            return False

    def analyze_email_intent(self, email: Dict) -> str:
        """
        Analyze email to determine intent.

        Returns: 'question', 'meeting_request', 'approval', 'information', 'other'
        """
        subject = email.get('subject', '').lower()
        body = email.get('body', '').lower()
        text = subject + " " + body

        # Meeting request patterns
        meeting_patterns = [
            r'schedule.*meeting', r'meet.*discuss', r'coffee.*chat',
            r'quick.*call', r'zoom.*meeting', r'reschedule',
            r'available.*time', r'when.*free', r'calendar'
        ]

        # Approval patterns
        approval_patterns = [
            r'approve', r'approval.*needed', r'sign.*off', r'review.*approve',
            r'authorize', r'permission', r'budget.*approval'
        ]

        # Question patterns
        question_patterns = [
            r'\?', r'could.*you', r'would.*you', r'can.*you',
            r'what.*think', r'thoughts.*on', r'opinion.*on'
        ]

        if any(re.search(pattern, text) for pattern in meeting_patterns):
            return 'meeting_request'
        elif any(re.search(pattern, text) for pattern in approval_patterns):
            return 'approval'
        elif any(re.search(pattern, text) for pattern in question_patterns):
            return 'question'
        elif any(word in text for word in ['fyi', 'update', 'inform', 'notice']):
            return 'information'
        else:
            return 'other'

    def draft_reply(self, email: Dict, intent: Optional[str] = None,
                   calendar_availability: Optional[List[Dict]] = None,
                   custom_instructions: str = "") -> Dict:
        """
        Draft an email reply using AI.

        Args:
            email: Email to reply to
            intent: Email intent (auto-detected if None)
            calendar_availability: List of free time slots for meeting requests
            custom_instructions: Additional instructions for the AI

        Returns:
            Dict with 'subject', 'body', 'intent', 'confidence'
        """
        if not self.client:
            print("❌ AIDrafter: Not connected. Call connect() first.")
            return {}

        # Auto-detect intent if not provided
        if intent is None:
            intent = self.analyze_email_intent(email)

        # Get appropriate prompt template
        from src.core.prompt_templates import PromptTemplates
        templates = PromptTemplates(tone=self.tone)

        # Build context
        context = {
            'from': email.get('from', 'Unknown'),
            'subject': email.get('subject', ''),
            'body': email.get('body', ''),
            'intent': intent,
            'calendar_availability': calendar_availability,
            'custom_instructions': custom_instructions
        }

        # Get system prompt and user prompt
        system_prompt = templates.get_system_prompt()
        user_prompt = templates.get_user_prompt(context)

        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )

            # Extract generated reply
            generated_text = response.choices[0].message.content.strip()

            # Parse reply (expect format: SUBJECT: ... BODY: ...)
            subject_match = re.search(r'SUBJECT:\s*(.+?)(?:\n|BODY:)', generated_text, re.IGNORECASE | re.DOTALL)
            body_match = re.search(r'BODY:\s*(.+)', generated_text, re.IGNORECASE | re.DOTALL)

            draft_subject = subject_match.group(1).strip() if subject_match else f"Re: {email.get('subject', '')}"
            draft_body = body_match.group(1).strip() if body_match else generated_text

            # Calculate confidence (simple heuristic based on response length and quality)
            confidence = 0.9 if len(draft_body) > 50 else 0.7

            result = {
                'subject': draft_subject,
                'body': draft_body,
                'intent': intent,
                'confidence': confidence,
                'model': self.model
            }

            print(f"🤖 AIDrafter: Generated {intent} reply (confidence: {confidence:.0%})")
            return result

        except Exception as e:
            print(f"❌ AIDrafter: Failed to generate reply - {e}")
            return {}

    def draft_quick_response(self, response_type: str,
                            details: Optional[Dict] = None) -> Dict:
        """
        Generate a quick templated response.

        Args:
            response_type: 'approve', 'decline', 'acknowledge', 'need_info'
            details: Additional context for the response

        Returns:
            Dict with 'subject', 'body'
        """
        from src.core.prompt_templates import PromptTemplates
        templates = PromptTemplates(tone=self.tone)

        return templates.get_quick_response(response_type, details or {})

    def suggest_meeting_times(self, free_slots: List[Dict], num_suggestions: int = 3) -> str:
        """
        Format calendar availability into meeting time suggestions.

        Args:
            free_slots: List of free time slots from calendar
            num_suggestions: Number of times to suggest

        Returns:
            Formatted string with meeting time options
        """
        if not free_slots:
            return "I don't have any availability in the near term. Let me check my calendar and get back to you."

        suggestions = []
        for i, slot in enumerate(free_slots[:num_suggestions], 1):
            start_time = slot['start'].strftime("%A, %B %d at %I:%M %p")
            duration = slot.get('duration_minutes', 30)
            suggestions.append(f"{i}. {start_time} ({duration} min available)")

        return "I have the following times available:\n" + "\n".join(suggestions)

    def refine_draft(self, draft: str, instructions: str) -> str:
        """
        Refine an existing draft based on user feedback.

        Args:
            draft: Current draft text
            instructions: Refinement instructions (e.g., "make it more concise")

        Returns:
            Refined draft text
        """
        if not self.client:
            print("❌ AIDrafter: Not connected")
            return draft

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"You are an expert email writer. Your tone is {self.tone}."
                    },
                    {
                        "role": "user",
                        "content": f"Refine this email draft according to these instructions:\n\n"
                                  f"INSTRUCTIONS: {instructions}\n\n"
                                  f"DRAFT:\n{draft}\n\n"
                                  f"Provide only the refined email, no explanations."
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )

            refined = response.choices[0].message.content.strip()
            print("🤖 AIDrafter: Draft refined")
            return refined

        except Exception as e:
            print(f"❌ AIDrafter: Failed to refine - {e}")
            return draft
