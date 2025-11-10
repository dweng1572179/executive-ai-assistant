"""
Classification Agent - Background worker for batch email classification

Uses GPT-4 to intelligently classify emails with context awareness.
Processes unclassified emails in batches for efficiency.
"""

import json
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional

from openai import OpenAI

from src.services.email_cache import EmailCache


class ClassificationAgent:
    def __init__(self, cache: EmailCache, check_interval_seconds: int = 30, max_workers: int = 4):
        self.cache = cache
        self.check_interval = check_interval_seconds
        self.max_workers = max_workers  # Parallel classification workers (#17)
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.logger = logging.getLogger(__name__)

        # Initialize OpenAI (new API v1.0+)
        self.openai_key = os.getenv("OPENAI_API_KEY")
        if not self.openai_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        self.client = OpenAI(api_key=self.openai_key)
        self.model = "gpt-4o-mini"  # Upgraded: 67x cheaper, faster, same quality for classification

    def start(self):
        """Start the background classification thread"""
        if self.running:
            self.logger.warning("[ClassificationAgent] Already running")
            return

        self.running = True
        self.thread = threading.Thread(target=self._classification_loop, daemon=True)
        self.thread.start()
        self.logger.info(f"[ClassificationAgent] Started (check every {self.check_interval}s)")

    def stop(self):
        """Stop the background classification thread"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.info("[ClassificationAgent] Stopped")

    def _classification_loop(self):
        """Main classification loop - runs in background thread"""
        while self.running:
            try:
                self._classify_pending_emails()
            except Exception as e:
                self.logger.error(f"[ClassificationAgent] Error: {e}", exc_info=True)

            time.sleep(self.check_interval)

    def _classify_pending_emails(self):
        """Find and classify unclassified emails with parallel processing (#17)"""
        # Get unclassified emails from cache (up to 200 for parallel processing)
        unclassified = self.cache.get_unclassified_emails(limit=200)

        if not unclassified:
            return

        self.logger.info(f"[ClassificationAgent] 🧠 Classifying {len(unclassified)} emails...")

        # Split into batches of 50 for parallel processing
        batch_size = 50
        email_batches = [unclassified[i : i + batch_size] for i in range(0, len(unclassified), batch_size)]

        try:
            all_classifications = []

            # Process batches in parallel (#17 - Performance optimization)
            if len(email_batches) > 1:
                self.logger.info(f"[ClassificationAgent] Processing {len(email_batches)} batches in parallel...")

                with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                    # Submit all batches for parallel processing
                    future_to_batch = {executor.submit(self._batch_classify, batch): batch for batch in email_batches}

                    # Collect results as they complete
                    for future in as_completed(future_to_batch):
                        future_to_batch[future]
                        try:
                            classifications = future.result()
                            # Convert to list format for batch upsert
                            for email_id, classification in classifications.items():
                                all_classifications.append(
                                    (
                                        email_id,
                                        classification.get("category", "unknown"),
                                        classification.get("confidence", 0.0),
                                        classification.get("urgency", "low"),
                                        classification.get("requires_response", False),
                                        classification.get("rationale", ""),
                                    )
                                )
                        except Exception as e:
                            self.logger.error(f"[ClassificationAgent] Batch failed: {e}")
            else:
                # Single batch - no need for parallelization
                classifications = self._batch_classify(unclassified)
                for email_id, classification in classifications.items():
                    all_classifications.append(
                        (
                            email_id,
                            classification.get("category", "unknown"),
                            classification.get("confidence", 0.0),
                            classification.get("urgency", "low"),
                            classification.get("requires_response", False),
                            classification.get("rationale", ""),
                        )
                    )

            # Use batch upsert for 10x faster DB writes (#11)
            if all_classifications:
                self.cache.upsert_classifications_batch(all_classifications)
                self.logger.info(f"[ClassificationAgent] ✅ Classified {len(all_classifications)} emails")

        except Exception as e:
            self.logger.error(f"[ClassificationAgent] Classification failed: {e}")

    def _batch_classify(self, emails: List[Dict]) -> Dict[str, Dict]:
        """Batch classify multiple emails with GPT-4"""

        # Build batch prompt
        email_summaries = []
        for i, email in enumerate(emails):
            email_summaries.append(
                f"""
Email {i+1}:
From: {email.get('from_email', 'Unknown')}
Subject: {email.get('subject', 'No subject')}
Snippet: {email.get('snippet', '')[:200]}
"""
            )

        prompt = f"""You are an expert executive assistant analyzing emails for an executive.

CORE PHILOSOPHY:
- Understand INTENT, not just keywords
- Recognize RELATIONSHIPS (colleague vs vendor vs recruiter)
- Assess BUSINESS IMPACT (revenue, deadlines, reputation)
- Detect EMOTIONAL TONE (frustrated, excited, formal, casual)

CATEGORIES:
- action_required: Needs response, decision, or action
- meeting_request: Explicit meeting/call scheduling request
- spam: Unsolicited commercial email, scams, phishing
- newsletter: Subscribed content (LinkedIn, news, updates)
- fyi: Informational only, no action needed
- internal: Company updates, HR, team announcements

SPAM vs NEWSLETTER:
- Spam: Unknown sender, manipulative, unsolicited
- Newsletter: Subscribed service, legitimate company, opt-in

For each email, return JSON with:
- category: One of the categories above
- confidence: 0.0-1.0
- urgency: "low", "medium", "high", "urgent"
- requires_response: true/false
- rationale: Brief explanation (1 sentence)

Emails to classify:
{chr(10).join(email_summaries)}

Return a JSON array with {len(emails)} classification objects, in the same order:
[
  {{"category": "...", "confidence": 0.9, "urgency": "high", "requires_response": true, "rationale": "..."}},
  ...
]
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert email classification assistant. Always return valid JSON arrays.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=3000,  # Increased for larger batches
                store=True,  # Enable prompt caching for 50% token savings on repeated system prompts
            )

            content = response.choices[0].message.content.strip()

            # Strip markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]  # Remove ```json
            if content.startswith("```"):
                content = content[3:]  # Remove ```
            if content.endswith("```"):
                content = content[:-3]  # Remove trailing ```
            content = content.strip()

            self.logger.info(f"[ClassificationAgent] Parsing classifications...")

            # Parse JSON response
            classifications_list = json.loads(content)

            # Map back to email IDs
            result = {}
            for i, classification in enumerate(classifications_list):
                if i < len(emails):
                    result[emails[i]["id"]] = classification

            return result

        except json.JSONDecodeError as e:
            self.logger.error(f"[ClassificationAgent] JSON parse error: {e}")
            self.logger.error(f"Response was: {content}")
            return {}
        except Exception as e:
            self.logger.error(f"[ClassificationAgent] OpenAI API error: {e}")
            return {}
