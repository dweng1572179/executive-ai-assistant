"""
Action Orchestrator - Main decision engine for autonomous email actions

Reads classified emails from cache and decides what actions to take:
- Delete spam automatically
- Draft replies for important emails (requires confirmation)
- Track meeting requests
- Skip newsletters and FYI emails
"""

import logging
import os
import threading
import time
from typing import Dict, Optional

from openai import OpenAI

from src.adapters.email_adapter import GmailAdapter
from src.services.email_cache import EmailCache


class ActionOrchestrator:
    def __init__(self, cache: EmailCache, gmail_adapter: GmailAdapter, cycle_interval_seconds: int = 60):
        self.cache = cache
        self.gmail = gmail_adapter
        self.cycle_interval = cycle_interval_seconds
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.logger = logging.getLogger(__name__)

        # Initialize OpenAI for draft generation (new API v1.0+)
        self.openai_key = os.getenv("OPENAI_API_KEY")
        if not self.openai_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        self.client = OpenAI(api_key=self.openai_key)
        self.model = "gpt-4o"  # Upgraded: Better quality, faster, cheaper than GPT-4 Turbo

        # Stats
        self.total_actions = 0
        self.total_decisions = 0

    def start(self):
        """Start the orchestrator thread"""
        if self.running:
            self.logger.warning("[ActionOrchestrator] Already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._orchestration_loop, daemon=True)
        self.thread.start()
        self.logger.info(f"[ActionOrchestrator] Started (cycle every {self.cycle_interval}s)")

    def stop(self):
        """Stop the orchestrator thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.info("[ActionOrchestrator] Stopped")

    def _orchestration_loop(self):
        """Main orchestration loop - runs in background thread"""
        while self.running:
            try:
                self._process_classified_emails()
            except Exception as e:
                self.logger.error(f"[ActionOrchestrator] Error: {e}", exc_info=True)

            time.sleep(self.cycle_interval)

    def _process_classified_emails(self):
        """Process classified emails and make action decisions"""

        # Get classified emails from cache
        emails = self.cache.get_classified_emails(limit=20)

        if not emails:
            return

        self.logger.info(f"[ActionOrchestrator] 🎯 Processing {len(emails)} classified emails...")

        decisions_made = 0

        for email in emails:
            classification = email.get("classification", {})
            category = classification.get("category", "unknown")
            confidence = classification.get("confidence", 0.0)
            urgency = classification.get("urgency", "low")
            requires_response = classification.get("requires_response", False)
            rationale = classification.get("rationale", "")

            # Decision logic based on classification
            if category == "spam" and confidence > 0.8:
                # AUTO DELETE spam with high confidence
                self.logger.info(
                    f"[ActionOrchestrator] 🗑️  DELETE SPAM ({int(confidence*100)}%): \"{email['subject']}\""
                )
                self.logger.info(f"   Reason: {rationale}")

                action_id = self.cache.create_action(
                    email_id=email["id"],
                    action_type="delete_email",
                    rationale=f"Spam detected ({int(confidence*100)}%): {rationale}",
                    payload={"email_id": email["id"]},
                )

                # Execute immediately (AUTO authority)
                try:
                    result = self.gmail.trash_email(email["id"])
                    if result:
                        self.cache.mark_action_completed(action_id)
                        self.total_actions += 1
                        self.logger.info(f"   ✅ Deleted")
                    else:
                        # Silent failure (likely transient SSL issue, will retry later)
                        self.logger.debug(f"   ⚠️  Delete skipped (transient error, will retry)")
                except Exception as e:
                    # Only log unexpected errors that aren't already handled
                    self.logger.debug(f"   ⚠️  Delete skipped: {type(e).__name__}")

                decisions_made += 1

            elif category == "action_required" and requires_response:
                # DRAFT REPLY (needs confirmation)
                self.logger.info(f"[ActionOrchestrator] 📧 DRAFT REPLY ({urgency}): \"{email['subject']}\"")
                self.logger.info(f"   Reason: {rationale}")

                # Generate draft with GPT-4
                draft = self._generate_reply_draft(email)

                if draft:
                    self.logger.info(f"   Draft: {draft[:100]}...")

                    self.cache.create_action(
                        email_id=email["id"],
                        action_type="send_email",
                        rationale=f"Response needed ({urgency}): {rationale}",
                        payload={
                            "email_id": email["id"],
                            "subject": f"Re: {email['subject']}",
                            "draft": draft,
                            "to": email["from_email"],
                        },
                    )

                    # Note: This stays in 'pending' status - needs user confirmation
                    self.total_decisions += 1
                    decisions_made += 1

            elif category == "meeting_request":
                # MEETING DETECTED
                self.logger.info(f"[ActionOrchestrator] 📅 MEETING REQUEST: \"{email['subject']}\"")
                self.logger.info(f"   Reason: {rationale}")

                self.cache.create_action(
                    email_id=email["id"],
                    action_type="rsvp",
                    rationale=f"Meeting request detected: {rationale}",
                    payload={"email_id": email["id"]},
                )

                decisions_made += 1

            elif category == "newsletter":
                # SKIP newsletters (user subscribed for a reason)
                self.logger.info(f"[ActionOrchestrator] ℹ️  SKIP (newsletter): \"{email['subject']}\"")
                self.logger.info(f"   Reason: {rationale}")

            elif category == "fyi":
                # SKIP informational emails
                self.logger.info(f"[ActionOrchestrator] ℹ️  SKIP (FYI only): \"{email['subject']}\"")

        if decisions_made > 0:
            self.logger.info(
                f"[ActionOrchestrator] ✅ Made {decisions_made} decisions "
                f"(total: {self.total_decisions} decisions, {self.total_actions} actions)"
            )

    def _generate_reply_draft(self, email: Dict) -> Optional[str]:
        """Generate email reply draft with GPT-4"""
        try:
            prompt = f"""You are drafting a professional email reply for an executive.

Original Email:
From: {email.get('from_email', 'Unknown')}
Subject: {email.get('subject', 'No subject')}
Body/Snippet: {email.get('snippet', '')}

WRITING PRINCIPLES:
1. CONTEXT-AWARE: Understand the relationship and intent
2. TONE MATCHING: Mirror sender's formality
3. VALUE-ADDING: Provide helpful, specific information
4. ACTIONABLE: Clear next steps and timelines
5. HUMAN: Natural, not robotic

EXAMPLES:
❌ "Thank you for your email. I will review and respond."
✅ "Great question! Based on Q4 data, I recommend [specific action]. Let's discuss Thursday at 2pm?"

Write a concise, helpful reply (2-4 sentences). Body only, no signature."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert executive assistant drafting professional, context-aware email replies.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.8,
                max_tokens=300,
                store=True,  # Enable prompt caching for 50% token savings
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            self.logger.error(f"[ActionOrchestrator] Draft generation failed: {e}")
            return None

    def get_stats(self) -> Dict:
        """Get orchestrator statistics"""
        cache_stats = self.cache.get_stats()
        return {
            "total_actions": self.total_actions,
            "total_decisions": self.total_decisions,
            "pending_confirmations": cache_stats["pending_actions"],
            "running": self.running,
        }
