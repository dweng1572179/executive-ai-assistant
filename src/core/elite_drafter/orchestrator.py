"""
Elite Drafter Orchestrator - Multi-stage email drafting pipeline.

6-Stage Pipeline:
0. Intent Detection
1. Retrieval
2. Outline
3. Draft (Small Model)
4. Quality Gates
5. Finalize

Cost optimization: Small model → escalate to large only when needed.
"""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional

from .contact_store import ContactStore
from .quality_gates import QualityGates
from .semantic_retriever import SemanticRetriever
from .style_analyzer import StyleAnalyzer
from .template_builder import TemplateBuilder


class EliteDrafter:
    """
    Elite Email Drafter - Enterprise-grade composition system.

    Features:
    - Learns from sent emails
    - Template-based drafting
    - Cost optimization via small → large model escalation
    - Quality gates
    - Contact memory
    """

    def __init__(self, openai_api_key: str, gmail_adapter=None):
        """
        Initialize Elite Drafter.

        Args:
            openai_api_key: OpenAI API key
            gmail_adapter: Gmail adapter for fetching sent emails
        """
        self.api_key = openai_api_key
        self.gmail_adapter = gmail_adapter

        # Initialize OpenAI client
        import openai

        self.openai_client = openai.OpenAI(api_key=openai_api_key)

        # Components
        self.style_analyzer = StyleAnalyzer()
        self.template_builder = TemplateBuilder(self.openai_client)
        self.semantic_retriever = SemanticRetriever(self.openai_client)
        self.contact_store = ContactStore()
        self.quality_gates = None  # Initialized after style learning

        # State
        self.is_learned = False
        self.cache_dir = os.path.join(os.path.dirname(__file__), "../../.cache/elite_drafter")
        os.makedirs(self.cache_dir, exist_ok=True)

        # Try to load from cache immediately
        self._load_from_cache()

    def learn_from_sent_emails(self, max_emails: int = 300) -> bool:
        """
        Learn user's style from sent emails.

        This should be called once during initialization or weekly refresh.

        Args:
            max_emails: Maximum number of sent emails to analyze

        Returns:
            True if successful
        """
        if not self.gmail_adapter:
            print("⚠️  EliteDrafter: No Gmail adapter, using defaults")
            return False

        print(f"🎓 EliteDrafter: Learning from sent emails (max {max_emails})...")

        try:
            # Fetch sent emails
            sent_emails = self._fetch_sent_emails(max_emails)

            if not sent_emails:
                print("⚠️  EliteDrafter: No sent emails found, using defaults")
                return False

            # Learn style
            style_guide = self.style_analyzer.analyze_sent_emails(sent_emails)

            # Fetch Gmail signature
            signature = self.gmail_adapter.get_gmail_signature()
            self.style_analyzer.set_signature(signature)

            # Build templates
            templates = self.template_builder.build_templates(sent_emails)

            # Index for retrieval
            self.semantic_retriever.index_emails(sent_emails)

            # Learn contact preferences
            self.contact_store.learn_from_sent_emails(sent_emails)

            # Initialize quality gates with style guide
            self.quality_gates = QualityGates(style_guide)

            # Cache everything
            self._save_to_cache(
                {
                    "style_guide": self.style_analyzer.export_to_cache(),
                    "templates": self.template_builder.export_to_cache(),
                    "contacts": self.contact_store.export_to_cache(),
                }
            )

            self.is_learned = True

            print(f"✅ EliteDrafter: Learning complete!")
            print(f"   - Analyzed: {len(sent_emails)} sent emails")
            print(f"   - Templates: {len(templates)} intents")
            print(f"   - Contacts: {len(self.contact_store.contacts)} recipients")

            return True

        except Exception as e:
            print(f"❌ EliteDrafter: Learning failed - {e}")
            return False

    def _fetch_sent_emails(self, max_emails: int) -> List[Dict]:
        """Fetch sent emails from Gmail."""
        if not self.gmail_adapter:
            print("⚠️  EliteDrafter: No Gmail adapter available")
            return []

        try:
            print(f"📧 EliteDrafter: Fetching up to {max_emails} sent emails from Gmail...")

            # Gmail adapter already has get_sent_emails method
            sent_emails = self.gmail_adapter.get_sent_emails(max_results=max_emails)

            if not sent_emails:
                print("⚠️  EliteDrafter: No sent emails found")
                return []

            print(f"✅ EliteDrafter: Fetched {len(sent_emails)} sent emails")

            # Filter out emails without body (just metadata)
            valid_emails = [e for e in sent_emails if e.get("body") and len(e.get("body", "").strip()) > 10]

            print(f"📊 EliteDrafter: {len(valid_emails)} emails have usable content")

            return valid_emails

        except Exception as e:
            print(f"❌ EliteDrafter: Failed to fetch sent emails - {e}")
            import traceback

            traceback.print_exc()
            return []

    def stream_quick_draft(self, request: str, thread_context: Optional[Dict] = None, knobs: Optional[Dict] = None):
        """
        STREAMING Quick draft - yields chunks as they arrive from AI.

        Args:
            request: User's instruction (e.g., "reply thanking them")
            thread_context: Email thread context
            knobs: Rewrite knobs (formality, directness, length)

        Yields:
            Draft text chunks as they arrive from OpenAI
        """
        print(f"✍️  EliteDrafter: Streaming draft request: {request[:50]}...")

        # Load from cache if not learned
        if not self.is_learned:
            self._load_from_cache()

        # Default knobs
        knobs = knobs or {"formality": "neutral", "directness": "default", "length": "tight"}

        try:
            # Stage 0: Intent Detection
            intent_result = self._stage_0_intent_detect(request, thread_context)

            # Stage 1: Retrieval
            retrieval_result = self._stage_1_retrieve(intent_result, thread_context)

            # Stage 2: Outline
            outline_result = self._stage_2_outline(intent_result, retrieval_result, thread_context)

            # Prepend greeting
            style_snippets = retrieval_result.get("style_snippets", {})
            outline_slots = outline_result.get("required_slots", {})

            recipient = outline_slots.get("recipient", "")
            import re
            name_match = re.search(r"^([^@,<\s]+)", recipient)
            recipient_first_name = name_match.group(1) if name_match else None

            greeting_style = style_snippets.get("greeting", "Hi")
            if recipient_first_name:
                greeting_line = f"{greeting_style} {recipient_first_name},"
            else:
                greeting_line = f"{greeting_style},"

            # Yield greeting first
            yield greeting_line + "\n\n"

            # Stage 3: STREAM the draft content
            for chunk in self._stream_draft_stage_3(outline_result, retrieval_result, knobs):
                yield chunk

            # Append signoff
            signature = self.style_analyzer.get_signature()
            if signature:
                signoff_line = signature
            else:
                signoff_line = style_snippets.get("signoff", "Thanks")

            yield "\n\n" + signoff_line

            print("✅ EliteDrafter: Streaming complete!")

        except Exception as e:
            print(f"❌ EliteDrafter: Streaming failed - {e}")
            yield f"\n\n[Error: {str(e)}]"

    def quick_draft(self, request: str, thread_context: Optional[Dict] = None, knobs: Optional[Dict] = None) -> Dict:
        """
        Quick draft - main entry point for elite drafting.

        Args:
            request: User's instruction (e.g., "reply thanking them")
            thread_context: Email thread context
            knobs: Rewrite knobs (formality, directness, length)

        Returns:
            Draft dict with subject, body, assumptions, questions
        """
        print(f"✍️  EliteDrafter: Quick draft request: {request[:50]}...")

        # Load from cache if not learned
        if not self.is_learned:
            self._load_from_cache()

        # Default knobs
        knobs = knobs or {"formality": "neutral", "directness": "default", "length": "tight"}

        # Run 6-stage pipeline
        try:
            # Stage 0: Intent Detection
            intent_result = self._stage_0_intent_detect(request, thread_context)

            # Stage 1: Retrieval
            retrieval_result = self._stage_1_retrieve(intent_result, thread_context)

            # Stage 2: Outline
            outline_result = self._stage_2_outline(intent_result, retrieval_result, thread_context)

            # Store pipeline context for potential escalation (#P0-6)
            self._pipeline_context = {
                "outline_result": outline_result,
                "retrieval_result": retrieval_result,
                "knobs": knobs,
            }

            # Stage 3: Draft (Small Model)
            draft_result = self._stage_3_draft_small_model(outline_result, retrieval_result, knobs)

            # Stage 4: Quality Gates
            quality_result = self._stage_4_quality_gates(draft_result, intent_result)

            # Stage 5: Finalize (may escalate to gpt-4o if quality < 0.7) (#P0-6)
            final_result = self._stage_5_finalize(draft_result, quality_result, intent_result)

            return final_result

        except Exception as e:
            print(f"❌ EliteDrafter: Draft failed - {e}")
            return {
                "error": str(e),
                "subject": "Re: " + (thread_context or {}).get("subject", ""),
                "body_markdown": "",
                "assumptions": [],
                "questions_for_user": ["Draft generation failed. Please try again."],
            }

    def _stage_0_intent_detect(self, request: str, context: Optional[Dict]) -> Dict:
        """
        Stage 0: Intent Detection.

        Classify intent, importance, diplomacy, ambiguity.
        """
        print("📋 Stage 0: Intent Detection")

        # Detect if reply or new
        is_reply = context is not None and context.get("body")

        # Detect intent using template builder
        intent = self.template_builder.detect_intent(
            {
                "subject": context.get("subject", "") if context else "",
                "body": context.get("body", "") if context else "",
                "is_reply": is_reply,
            }
        )

        # Simple importance/diplomacy scoring
        urgency_words = ["urgent", "asap", "critical", "immediate"]
        diplomacy_words = ["apology", "sorry", "clarify", "misunderstanding", "escalate"]

        text = request.lower() + " " + (context.get("body", "") if context else "").lower()

        importance = "high" if any(w in text for w in urgency_words) else "normal"
        diplomacy_score = 0.7 if any(w in text for w in diplomacy_words) else 0.3
        ambiguity_score = 0.5  # Placeholder

        result = {
            "intent": intent,
            "is_reply": is_reply,
            "importance": importance,
            "diplomacy_score": diplomacy_score,
            "ambiguity_score": ambiguity_score,
            "missing_fields": [],
        }

        print(f"   Intent: {intent}, Importance: {importance}")

        return result

    def _stage_1_retrieve(self, intent_result: Dict, context: Optional[Dict]) -> Dict:
        """
        Stage 1: Retrieval - PARALLELIZED for 1-2s performance boost.

        Pull minimal relevant snippets from email history.
        Runs semantic retrieval and contact lookup in parallel.
        """
        print("🔍 Stage 1: Retrieval (Parallelized)")

        # Build query from context
        query = context.get("subject", "") + " " + context.get("body", "") if context else ""
        recipient = context.get("from", "") if context else ""

        # PARALLELIZATION: Run I/O-bound operations concurrently
        with ThreadPoolExecutor(max_workers=2) as executor:
            # Submit both tasks
            future_semantic = executor.submit(self.semantic_retriever.retrieve, query, 6, True)
            future_contact = executor.submit(self.contact_store.get_contact_memo, recipient)

            # Wait for results
            snippets = future_semantic.result()  # ~500-800ms
            contact_memo = future_contact.result()  # ~100-200ms

        # Compress snippets (fast, keep sequential)
        compressed = self.semantic_retriever.compress_snippets(snippets, max_chars=2000)

        # Get style guide snippets (fast, cached)
        style_snippets = {
            "greeting": self.style_analyzer.get_preferred_greeting(),
            "signoff": self.style_analyzer.get_preferred_signoff(),
            "formality": self.style_analyzer.get_formality_level(),
        }

        result = {"compressed_snippets": compressed, "style_snippets": style_snippets, "contact_memo": contact_memo}

        print(f"   Retrieved {len(snippets)} relevant snippets (parallelized)")

        return result

    def _stage_2_outline(self, intent_result: Dict, retrieval_result: Dict, context: Optional[Dict]) -> Dict:
        """
        Stage 2: Outline.

        Choose template and fill required slots with MAXIMIZED metadata (#AI-19).
        """
        print("📝 Stage 2: Outline")

        intent = intent_result["intent"]
        template = self.template_builder.get_template(intent)

        # Fallback to default template if None
        if template is None:
            template = {
                "intent": intent,
                "count": 0,
                "examples": [],
                "structure": {"has_greeting": True, "uses_bullets": False, "avg_paragraphs": 2, "typical_length": 100},
                "common_phrases": [],
            }
            print(f"   ⚠️  No template found for '{intent}', using default")

        # Required slots with ENRICHED metadata (#AI-19)
        required_slots = {
            # EMAIL CONTENT (CRITICAL - what they actually said!)
            "subject": context.get("subject", "") if context else "",
            "body": context.get("body", "") if context else "",
            "snippet": context.get("snippet", "") if context else "",

            # Recipient (person who SENT the email we're replying to)
            "recipient": context.get("from", "Unknown") if context else "Unknown",
            "recipient_name": context.get("from_name", "") if context else "",
            "recipient_email": context.get("from_email", "") if context else "",
            "from_name": context.get("from_name", "") if context else "",
            "from_email": context.get("from_email", "") if context else "",

            # USER (person WRITING the reply - CRITICAL!)
            "user_email": context.get("user_email", "") if context else "",
            "user_name": context.get("user_name", "") if context else "",

            "objective": intent,
            "CTA": "Please let me know",  # Default
            "timebox": None,  # To be filled
            "refs": [],
            # MAXIMIZE METADATA: Add rich context (#AI-19)
            "cc": context.get("cc", "") if context else "",
            "to": context.get("to", "") if context else "",
            "is_important": context.get("is_important", False) if context else False,
            "is_starred": context.get("is_starred", False) if context else False,
            "attachments": context.get("attachments", []) if context else [],
            "has_attachments": context.get("has_attachments", False) if context else False,
            "timestamp": context.get("timestamp", "") if context else "",
            "received_at": context.get("received_at", "") if context else "",
            "labels": context.get("labels", []) if context else [],
            "message_id": context.get("message_id", "") if context else "",
            "in_reply_to": context.get("in_reply_to", "") if context else "",
            "references": context.get("references", "") if context else "",
            "thread_id": context.get("thread_id", "") if context else "",
        }

        result = {"template": template, "required_slots": required_slots}

        print(f"   Template: {intent}")

        return result

    def _stream_draft_stage_3(self, outline_result: Dict, retrieval_result: Dict, knobs: Dict):
        """
        Stage 3: STREAMING Draft with Small Model.

        Yields chunks of the draft as they arrive from OpenAI.
        Use this for real-time user feedback (<2s perceived latency).
        """
        print("✍️  Stage 3: Draft (Streaming)")

        # Build prompt with style context
        prompt = self._build_draft_prompt(outline_result, retrieval_result, knobs)

        # DEBUG: Log what we're sending to AI (first 500 chars)
        print(f"[DEBUG] Prompt preview: {prompt[:500]}...")
        slots = outline_result.get("required_slots", {})
        print(f"[DEBUG] Email subject: {slots.get('subject', 'N/A')}")
        print(f"[DEBUG] Email body length: {len(slots.get('body', ''))} chars")
        print(f"[DEBUG] User: {slots.get('user_name', 'N/A')} -> Sender: {slots.get('from_name', 'N/A')}")

        try:
            # Call GPT-4o (UPGRADED FOR QUALITY) with streaming enabled
            stream = self.openai_client.chat.completions.create(
                model="gpt-4o",  # UPGRADED: Use flagship model for world-class quality
                messages=[
                    {
                        "role": "system",
                        "content": "You are a world-class email ghostwriter. Every draft you write is so good it requires ZERO edits. You write with the precision of a CEO, the clarity of a journalist, and the efficiency of a special forces operator. No fluff, no templates, no generic phrases - only specific, actionable, human communication. Your emails get straight to the point and make decisions easy.\n\nCRITICAL SAFETY RULES:\n❌ NEVER invent specific times (like '2:30 PM' or '3 PM') without seeing available time slots\n❌ NEVER commit to meetings without calendar availability being provided\n❌ If asked to meet but NO availability shown, say 'What time works best for you?'\n✅ ONLY suggest specific times if 'Available times:' section is provided in the request\n✅ If meeting link is provided in the request, include it in your response",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.9,  # Higher for more human, less robotic
                max_tokens=1000,  # Room for thorough, quality responses
                timeout=30,
                stream=True,  # Enable streaming
            )

            # Yield chunks as they arrive
            for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    # Filter out any SUBJECT: or BODY: labels if they appear
                    if not content.upper().startswith('SUBJECT:') and not content.upper().startswith('BODY:'):
                        yield content

        except Exception as e:
            print(f"❌ Stage 3: Streaming draft failed - {e}")
            yield f"\n\n[Error: {str(e)}]"

    def _stage_3_draft_small_model(self, outline_result: Dict, retrieval_result: Dict, knobs: Dict) -> Dict:
        """
        Stage 3: Draft with Small Model.

        Use gpt-4o-mini for cost efficiency with enforced timeout (#P0-6).
        """
        print("✍️  Stage 3: Draft (Small Model)")

        # Build prompt with style context
        prompt = self._build_draft_prompt(outline_result, retrieval_result, knobs)

        # Call GPT-4o-mini with timeout enforcement (#P0-6)
        import time

        start_time = time.time()
        timeout_seconds = 25

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert email writer drafting on behalf of a busy executive.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=500,
                timeout=timeout_seconds,  # SDK timeout
            )

            # Verify timeout wasn't exceeded (belt and suspenders approach #P0-6)
            elapsed = time.time() - start_time
            if elapsed > timeout_seconds:
                print(f"⚠️  Stage 3: Timeout exceeded ({elapsed:.1f}s > {timeout_seconds}s)")
                raise TimeoutError(f"OpenAI API call exceeded {timeout_seconds}s timeout")

            draft_text = response.choices[0].message.content.strip()

            # Parse draft
            import re

            subject_match = re.search(r"SUBJECT:\s*(.+?)(?:\n|BODY:)", draft_text, re.IGNORECASE | re.DOTALL)
            body_match = re.search(r"BODY:\s*(.+)", draft_text, re.IGNORECASE | re.DOTALL)

            subject = subject_match.group(1).strip() if subject_match else "Update"
            body = body_match.group(1).strip() if body_match else draft_text

            # Prepend greeting and append signoff (rule-based, no AI)
            style_snippets = retrieval_result.get("style_snippets", {})
            outline_slots = outline_result.get("required_slots", {})

            # Extract recipient first name
            recipient = outline_slots.get("recipient", "")
            import re

            name_match = re.search(r"^([^@,<\s]+)", recipient)
            recipient_first_name = name_match.group(1) if name_match else None

            # Get greeting style and apply to current recipient
            greeting_style = style_snippets.get("greeting", "Hi")
            if recipient_first_name:
                greeting_line = f"{greeting_style} {recipient_first_name},"
            else:
                greeting_line = f"{greeting_style},"

            # Get signoff - prefer signature, fallback to learned style
            signature = self.style_analyzer.get_signature()
            if signature:
                signoff_line = signature
            else:
                signoff_line = style_snippets.get("signoff", "Thanks")

            # Construct final body: greeting + AI-generated content + signoff
            final_body = f"{greeting_line}\n\n{body}\n\n{signoff_line}"

            result = {"subject": subject, "body": final_body, "model": "gpt-4o-mini"}

            print(f"   Generated draft ({len(final_body.split())} words, with greeting+signoff)")

            return result

        except Exception as e:
            print(f"❌ Stage 3: Draft failed - {e}")
            return {"subject": "Re: Update", "body": "", "model": "gpt-4o-mini", "error": str(e)}

    def _stage_4_quality_gates(self, draft_result: Dict, intent_result: Dict) -> Dict:
        """
        Stage 4: Quality Gates.

        Validate draft quality.
        """
        print("✅ Stage 4: Quality Gates")

        if not self.quality_gates:
            self.quality_gates = QualityGates()

        validation = self.quality_gates.validate_draft(draft_result, intent_result)

        print(f"   Overall score: {validation['overall_score']:.2f}")
        print(f"   Passes: {validation['passes']}")

        if not validation["passes"]:
            print(f"   Issues: {', '.join(validation['issues'])}")

        return validation

    def _escalate_to_large_model(
        self, draft_result: Dict, outline_result: Dict, retrieval_result: Dict, knobs: Dict
    ) -> Dict:
        """
        Escalate to gpt-4o when small model draft quality is insufficient (#P0-6).

        Returns:
            Enhanced draft result from gpt-4o
        """
        print("🚀 ESCALATING: Retrying with gpt-4o for better quality...")

        # Build prompt with style context
        prompt = self._build_draft_prompt(outline_result, retrieval_result, knobs)

        # Add quality improvement instruction
        prompt += "\n\nNote: This is a retry after initial draft was flagged for quality. Please ensure high quality, clarity, and professionalism."

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",  # Escalate to flagship model (#P0-6)
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert email writer drafting on behalf of a busy executive. Your drafts must be clear, professional, and complete.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=700,  # More tokens for better quality
                timeout=30,  # Slightly longer timeout for flagship model
            )

            draft_text = response.choices[0].message.content.strip()

            # Parse draft (same logic as stage 3)
            import re

            subject_match = re.search(r"SUBJECT:\s*(.+?)(?:\n|BODY:)", draft_text, re.IGNORECASE | re.DOTALL)
            body_match = re.search(r"BODY:\s*(.+)", draft_text, re.IGNORECASE | re.DOTALL)

            subject = subject_match.group(1).strip() if subject_match else "Update"
            body = body_match.group(1).strip() if body_match else draft_text

            # Add greeting and signoff
            style_snippets = retrieval_result.get("style_snippets", {})
            outline_slots = outline_result.get("required_slots", {})

            recipient = outline_slots.get("recipient", "")
            import re

            name_match = re.search(r"^([^@,<\s]+)", recipient)
            recipient_first_name = name_match.group(1) if name_match else None

            greeting_style = style_snippets.get("greeting", "Hi")
            greeting_line = (
                f"{greeting_style} {recipient_first_name}," if recipient_first_name else f"{greeting_style},"
            )

            signature = self.style_analyzer.get_signature()
            signoff_line = signature if signature else style_snippets.get("signoff", "Thanks")

            final_body = f"{greeting_line}\n\n{body}\n\n{signoff_line}"

            print(f"✅ ESCALATION SUCCESS: gpt-4o generated improved draft ({len(final_body.split())} words)")

            return {"subject": subject, "body": final_body, "model": "gpt-4o", "escalated": True}

        except Exception as e:
            print(f"❌ ESCALATION FAILED: {e}")
            # Return original draft if escalation fails
            return draft_result

    def _stage_5_finalize(self, draft_result: Dict, quality_result: Dict, intent_result: Dict) -> Dict:
        """
        Stage 5: Finalize with automatic escalation to gpt-4o for low quality (#P0-6).

        Format final output and escalate to gpt-4o if quality score < 0.7.
        """
        print("🎯 Stage 5: Finalize")

        # ESCALATE to gpt-4o if quality checks failed (#P0-6)
        if quality_result["overall_score"] < 0.7:
            print(f"⚠️  Quality too low ({quality_result['overall_score']:.2f} < 0.7) - ESCALATING to gpt-4o...")

            # Need to retrieve outline and retrieval results for escalation
            # Store them as instance variables during pipeline execution
            if hasattr(self, "_pipeline_context"):
                outline_result = self._pipeline_context.get("outline_result")
                retrieval_result = self._pipeline_context.get("retrieval_result")
                knobs = self._pipeline_context.get("knobs")

                escalated_draft = self._escalate_to_large_model(draft_result, outline_result, retrieval_result, knobs)
                draft_result = escalated_draft  # Use escalated draft instead

        result = {
            "subject": draft_result.get("subject", ""),
            "body_markdown": draft_result.get("body", ""),
            "body": draft_result.get("body", ""),  # Alias
            "draft": draft_result.get("body", ""),  # Alias
            "assumptions": [],
            "questions_for_user": [],
            "quality_score": quality_result.get("overall_score", 0.0),
            "model": draft_result.get("model", "gpt-4o-mini"),
            "intent": intent_result["intent"],
            "confidence": min(quality_result.get("overall_score", 0.8), 1.0),
        }

        # Add issues as assumptions
        if quality_result.get("issues"):
            result["assumptions"] = [f"Note: {issue}" for issue in quality_result["issues"]]

        print("✅ EliteDrafter: Draft complete!")

        return result

    def _build_draft_prompt(self, outline_result: Dict, retrieval_result: Dict, knobs: Dict) -> str:
        """Build prompt for draft generation with learned style and MAXIMIZED metadata (#AI-19)."""
        template = outline_result.get("template", {})
        # Ensure template is never None
        if template is None:
            template = {}
        slots = outline_result.get("required_slots", {})

        # Extract style data
        style_snippets = retrieval_result.get("style_snippets", {})
        contact_memo = retrieval_result.get("contact_memo", {})
        compressed_snippets = retrieval_result.get("compressed_snippets", "")

        # Build greeting and signoff from style
        style_snippets.get("greeting", "Hi")
        style_snippets.get("signoff", "Thanks")
        formality = style_snippets.get("formality", "neutral")

        # Extract recipient first name from email or "from" field
        recipient = slots.get("recipient", "Unknown")
        # Try to extract first name (before @ for email, or first word before comma/space)
        import re

        name_match = re.search(r"^([^@,<\s]+)", recipient)
        name_match.group(1) if name_match else None

        # Adjust for contact preferences
        tone_delta = contact_memo.get("tone_delta", "neutral")
        preferences = contact_memo.get("preferences", [])

        # Build style instructions
        style_instructions = []
        if "prefers_brevity" in preferences:
            style_instructions.append("Keep it very brief and to the point")
        if "uses_bullets" in preferences:
            style_instructions.append("Use bullet points if listing multiple items")
        if formality == "casual":
            style_instructions.append("Use casual, friendly tone")
        elif formality == "formal":
            style_instructions.append("Use professional, formal tone")
        else:
            style_instructions.append("Use neutral professional tone")

        # MAXIMIZE METADATA: Build context notes from all available metadata (#AI-19)
        context_notes = []

        # Priority indicators (#AI-19)
        if slots.get("is_important") or slots.get("is_starred"):
            priority_str = "marked IMPORTANT" if slots.get("is_important") else "starred"
            context_notes.append(f"⚠️  This email was {priority_str} - treat with appropriate urgency")

        # Attachment context (#AI-19)
        attachments = slots.get("attachments", [])
        if attachments:
            attachment_count = len(attachments)
            attachment_names = [att.get("filename", "file") for att in attachments[:3]]
            attachment_summary = ", ".join(attachment_names)
            if attachment_count > 3:
                attachment_summary += f" (and {attachment_count - 3} more)"
            context_notes.append(
                f"📎 The original email included {attachment_count} attachment(s): {attachment_summary}"
            )
            context_notes.append("   Consider acknowledging or referencing these attachments if relevant")

        # CC context (#AI-19)
        cc = slots.get("cc", "")
        if cc:
            context_notes.append(f"👥 This email was CC'd to: {cc}")
            context_notes.append("   Keep in mind other recipients will see your response")

        # Timestamp/urgency context (#AI-19)
        timestamp = slots.get("timestamp", "")
        if timestamp:
            try:
                from datetime import datetime

                import pytz

                # Parse timestamp
                if isinstance(timestamp, str):
                    # Try to parse ISO format or RFC2822
                    try:
                        ts = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                    except (ValueError, TypeError, AttributeError):
                        ts = None
                else:
                    ts = timestamp

                if ts:
                    # Calculate age
                    now = datetime.now(pytz.UTC)
                    if ts.tzinfo is None:
                        ts = pytz.UTC.localize(ts)

                    age_hours = (now - ts).total_seconds() / 3600

                    if age_hours < 1:
                        context_notes.append("⏰ This email was received VERY RECENTLY (< 1 hour ago)")
                    elif age_hours < 24:
                        context_notes.append(f"⏰ This email was received {int(age_hours)} hours ago")
                    elif age_hours < 72:
                        context_notes.append(f"⏰ This email was received {int(age_hours / 24)} days ago")
                    elif age_hours > 168:  # > 1 week
                        context_notes.append(
                            f"⏰ This email is {int(age_hours / 168)} weeks old - consider acknowledging the delay"
                        )
            except Exception:
                # Silently skip if timestamp parsing fails
                pass

        # Labels/categories context (#AI-19)
        labels = slots.get("labels", [])
        if labels:
            # Filter out system labels
            user_labels = [
                l
                for l in labels
                if not l.startswith("CATEGORY_") and not l.startswith("INBOX") and not l.startswith("UNREAD")
            ]
            if user_labels:
                context_notes.append(f"🏷️  Labels: {', '.join(user_labels[:5])}")

        # Build context notes section
        context_section = ""
        if context_notes:
            context_section = (
                "\n**Context Notes (use this metadata to inform your draft):**\n" + "\n".join(context_notes) + "\n"
            )

        # Extract user and sender info for PERFECT context
        user_email = slots.get('user_email', '')
        user_name = slots.get('user_name', '')
        sender_email = slots.get('from_email', '')
        sender_name = slots.get('from_name', slots.get('recipient', 'Unknown'))

        # Build explicit context about WHO is writing TO WHOM
        identity_context = ""
        if user_name and sender_name:
            identity_context = f"\n**YOU ARE: {user_name}** ({user_email})\n**REPLYING TO: {sender_name}** ({sender_email})\n"
        elif user_email and sender_email:
            identity_context = f"\n**YOU ARE: {user_email}**\n**REPLYING TO: {sender_email}**\n"

        # CRITICAL: Include the ACTUAL email content they're replying to
        email_subject = slots.get('subject', '')
        email_body = slots.get('body', '')
        email_snippet = slots.get('snippet', '')

        # Build the original email section
        original_email_section = ""
        if email_subject or email_body:
            original_email_section = f"\n**ORIGINAL EMAIL FROM {sender_name}:**\n"
            if email_subject:
                original_email_section += f"Subject: {email_subject}\n\n"
            if email_body:
                # Truncate very long emails but keep all important content
                body_text = email_body[:2000] + ("..." if len(email_body) > 2000 else "")
                original_email_section += f"{body_text}\n"
            elif email_snippet:
                original_email_section += f"{email_snippet}\n"

        prompt = f"""Draft a PERFECT email reply. This must be so good the user needs ZERO edits.
{identity_context}{original_email_section}
**CRITICAL OUTPUT FORMAT:**
- Write ONLY the email body text (no labels, no "SUBJECT:", no "BODY:")
- NO greeting (we add that automatically)
- NO sign-off (we add that automatically)
- Start directly with your first sentence

**WHO YOU'RE WRITING TO:**
{sender_name} ({sender_email})

**YOUR TASK:**
Reply to their email above. Your response MUST:
1. **DIRECTLY ADDRESS** what they said - quote or reference specific points from their email
2. **BE ULTRA-SPECIFIC** - use names, dates, numbers, concrete details (never vague)
3. **SOUND HUMAN** - write like a busy professional, not a chatbot or template
4. **ANSWER THEIR QUESTION** - if they asked something, answer it clearly
5. **TAKE ACTION** - if they need something, commit or decline clearly
6. **BE CONCISE** - under 100 words, every sentence must add value
{context_section}

**WRITING STYLE TO MATCH:**
{compressed_snippets if compressed_snippets else 'Professional, direct, friendly but efficient'}

**FORBIDDEN MISTAKES:**
❌ Generic phrases like "I hope this email finds you well", "Thanks for reaching out"
❌ Vague language like "soon", "shortly", "we'll look into it"
❌ Placeholders like [insert name], [your company]
❌ Restating what they already said without adding value
❌ Being overly formal or robotic

**EXAMPLES OF PERFECT REPLIES:**

Bad: "Thanks for your email. I'll look into this and get back to you soon."
Good: "I can review the Q3 report by Thursday 2pm. I'll send you my feedback on the revenue projections."

Bad: "I appreciate you reaching out about this matter."
Good: "Yes, let's meet Tuesday at 3pm to discuss the vendor contract."

Now write the PERFECT reply (body only, no greeting/signoff):"""

        return prompt

    def _save_to_cache(self, data: Dict) -> None:
        """Save learned data to cache."""
        cache_file = os.path.join(self.cache_dir, "learned_data.json")
        try:
            with open(cache_file, "w") as f:
                json.dump(data, f, indent=2)
            print(f"💾 EliteDrafter: Saved to cache")
        except Exception as e:
            print(f"⚠️  EliteDrafter: Cache save failed - {e}")

    def _load_from_cache(self) -> None:
        """Load learned data from cache."""
        cache_file = os.path.join(self.cache_dir, "learned_data.json")
        try:
            if os.path.exists(cache_file):
                with open(cache_file, "r") as f:
                    data = json.load(f)

                self.style_analyzer.load_from_cache(data.get("style_guide", {}))
                self.template_builder.load_from_cache(data.get("templates", {}))
                self.contact_store.load_from_cache(data.get("contacts", {}))

                self.quality_gates = QualityGates(self.style_analyzer.style_guide)
                self.is_learned = True

                print(f"💾 EliteDrafter: Loaded from cache")
        except Exception as e:
            print(f"⚠️  EliteDrafter: Cache load failed - {e}")
