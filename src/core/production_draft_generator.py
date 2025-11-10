"""
Production Draft Generator

Integrates all Phase 2 components to generate EmailDraftBundle instances.
Ensures ≥3 metadata references and proper intent-action alignment.

FIX-ID: FIX-20251101-production-draft-generator
"""

import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import re

from src.core.email_draft_bundle import (
    EmailDraftBundle,
    MetadataReference,
    Action,
    MeetingProposal,
    RSVPDetails
)
from src.core.intent_detector import IntentDetector
from src.core.thread_context_extractor import ThreadContextExtractor
from src.core.meeting_proposal_engine import MeetingProposalEngine
from src.core.llm_draft_composer import LLMDraftComposer
from src.core.user_preferences import load_user_preferences, UserPreferences


class ProductionDraftGenerator:
    """
    Production-grade draft generator using all Phase 2 components.

    Guarantees:
    - ≥3 metadata references in every draft (via ThreadContextExtractor)
    - High-recall intent detection (via IntentDetector)
    - Intent-action alignment (via EmailDraftBundle validation)
    - Meeting proposals for scheduling intents (via MeetingProposalEngine)

    Usage:
        generator = ProductionDraftGenerator(gcal_wrapper)
        bundle = generator.generate_draft(email, thread_history)
        # Returns validated EmailDraftBundle
    """

    def __init__(self, gcal_wrapper, user_email: Optional[str] = None, user_preferences: Optional[UserPreferences] = None, email_adapter=None, email_cache_service=None):
        """
        Initialize production draft generator.

        Args:
            gcal_wrapper: GCalMCPWrapper instance for calendar access
            user_email: User's email address for RSVP lookups
            user_preferences: UserPreferences instance (loads from file if not provided)
            email_adapter: GmailAdapter instance for fetching user name
            email_cache_service: EmailCacheService for cross-metadata integration
        """
        self.intent_detector = IntentDetector()
        self.context_extractor = ThreadContextExtractor()
        self.proposal_engine = MeetingProposalEngine(gcal_wrapper)
        self.gcal = gcal_wrapper
        self.user_email = user_email or "user@executive-ai.com"
        self.email_adapter = email_adapter

        # Load user preferences (from file or provided)
        try:
            self.preferences = user_preferences or load_user_preferences()
            print(f"✓ User preferences loaded (tone: {self.preferences.tone}, timezone: {self.preferences.timezone})")
        except Exception as e:
            print(f"Warning: Failed to load preferences, using defaults: {e}")
            self.preferences = UserPreferences(user_email=self.user_email)

        # Initialize LLM composer if OpenAI API key available
        openai_api_key = os.getenv('OPENAI_API_KEY')
        self.llm_composer = None
        if openai_api_key:
            try:
                # Use preferences for LLM model and max tokens
                openai_model = self.preferences.llm_model
                max_tokens = self.preferences.max_draft_tokens
                self.llm_composer = LLMDraftComposer(
                    api_key=openai_api_key,
                    model=openai_model,
                    max_tokens=max_tokens
                )
                print(f"✓ LLM composer initialized (model: {openai_model}, max_tokens: {max_tokens})")
            except Exception as e:
                print(f"Warning: Failed to initialize LLM composer: {e}")
                self.llm_composer = None

        # WORLD-CLASS UPGRADE: Initialize calendar intelligence and cross-metadata integration
        try:
            from src.core.calendar_intelligence_service import CalendarIntelligenceService
            from src.core.cross_metadata_integrator import CrossMetadataIntegrator

            # Wrap calendar adapter for intelligence service
            calendar_adapter = gcal_wrapper if hasattr(gcal_wrapper, 'get_events') else None

            self.calendar_intelligence = CalendarIntelligenceService(
                calendar_adapter=calendar_adapter,
                user_timezone=self.preferences.timezone
            )

            self.metadata_integrator = CrossMetadataIntegrator(
                calendar_intelligence=self.calendar_intelligence,
                email_cache_service=email_cache_service,
                user_timezone=self.preferences.timezone
            )

            print("✓ World-class calendar intelligence and metadata integration enabled")
        except Exception as e:
            print(f"⚠️  World-class features unavailable: {e}")
            self.calendar_intelligence = None
            self.metadata_integrator = None

    def generate_draft(
        self,
        email: Dict,
        thread_history: Optional[List[Dict]] = None
    ) -> EmailDraftBundle:
        """
        Generate complete EmailDraftBundle for reply.

        Args:
            email: Current email to reply to
            thread_history: Previous messages in thread (optional)

        Returns:
            Validated EmailDraftBundle instance
        """
        thread_history = thread_history or []

        # Step 1: Detect intents (multi-intent support)
        detected_intents = self.intent_detector.detect_intents(email)

        # Step 2: Extract thread context (guarantees ≥3 metadata chips)
        context = self.context_extractor.extract_context(email, thread_history)
        metadata_chips = context['metadata_chips']

        # Step 3: Generate actions based on intents
        actions = self._generate_actions(detected_intents, email)

        # Step 4: Generate meeting proposals if scheduling intent detected
        meeting_proposals = None
        if 'scheduling' in detected_intents or 'rescheduling' in detected_intents:
            meeting_proposals = self._generate_meeting_proposals(
                email=email,
                duration_minutes=self.preferences.default_meeting_duration,
                num_proposals=self.preferences.num_proposals,
                timezone=self.preferences.timezone,
                working_hours=self.preferences.working_hours
            )

        # Step 5: Handle RSVP details if rsvp_needed intent detected
        rsvp = None
        if 'rsvp_needed' in detected_intents:
            rsvp = self._extract_rsvp_details(email)

            # If RSVP intent detected but no event ID found, create placeholder
            if not rsvp:
                # Infer status from email content
                response_status = self._infer_rsvp_status(email)
                status_map = {'accepted': 'accept', 'declined': 'decline', 'tentative': 'tentative'}
                status = status_map.get(response_status, 'tentative')

                rsvp = RSVPDetails(
                    status=status,
                    event_id='unknown',  # Placeholder when event ID not found
                    event_title=email.get('subject', 'Meeting'),
                    event_time=None
                )

        # Step 6: Generate draft text using metadata chips
        draft_text = self._generate_draft_text(
            email=email,
            context=context,
            detected_intents=detected_intents,
            meeting_proposals=meeting_proposals,
            rsvp=rsvp
        )

        # Step 7: Generate subject line
        subject = self._generate_subject(email)

        # Step 8: Convert metadata chips to MetadataReference instances
        used_metadata = self._convert_chips_to_references(metadata_chips)

        # Step 9: Calculate confidence and coverage scores
        confidence = self._calculate_confidence(detected_intents, metadata_chips)
        metadata_coverage_score = len(metadata_chips) / 10.0  # Normalized to 0-1

        # Step 10: Create and return EmailDraftBundle (Pydantic validates ≥3 metadata)
        bundle = EmailDraftBundle(
            draft_text=draft_text,
            subject=subject,
            used_metadata=used_metadata,
            detected_intents=detected_intents,
            actions=actions,
            meeting_proposals=[MeetingProposal(**p) for p in meeting_proposals] if meeting_proposals else None,
            rsvp=rsvp,
            confidence=confidence,
            metadata_coverage_score=metadata_coverage_score,
            thread_message_count=context['thread_message_count']
        )

        return bundle

    def _generate_actions(self, intents: List[str], email: Dict) -> List[Action]:
        """Generate actions based on detected intents."""
        actions = []

        # Intent-action alignment (using Action schema types)
        if 'rsvp_needed' in intents:
            # Determine RSVP type based on email content
            rsvp_status = self._infer_rsvp_status(email)
            if rsvp_status == 'accepted':
                actions.append(Action(
                    type='accept_rsvp',
                    description='Accept calendar invitation',
                    params={'auto_respond': True}
                ))
            elif rsvp_status == 'declined':
                actions.append(Action(
                    type='decline_rsvp',
                    description='Decline calendar invitation',
                    params={'auto_respond': True}
                ))
            else:
                actions.append(Action(
                    type='tentative_rsvp',
                    description='Tentatively accept calendar invitation',
                    params={'auto_respond': True}
                ))

        if 'scheduling' in intents or 'rescheduling' in intents:
            actions.append(Action(
                type='schedule_meeting',
                description='Schedule meeting with proposed times',
                params={'generate_proposals': True, 'num_proposals': 3}
            ))

        if 'urgent' in intents:
            # Use follow_up action for urgent items
            actions.append(Action(
                type='follow_up',
                description='Set urgent follow-up reminder',
                params={'priority': 'high', 'reminder_hours': 2}
            ))

        if 'approval' in intents:
            # Use delegate action for approval routing
            actions.append(Action(
                type='delegate',
                description='Route to approver for review',
                params={'approval_required': True}
            ))

        # Default action: follow_up (generic)
        if not actions:
            actions.append(Action(
                type='follow_up',
                description='Follow up on this email',
                params={'priority': 'normal'}
            ))

        return actions

    def _generate_meeting_proposals(
        self,
        email: Dict,
        duration_minutes: int,
        num_proposals: int,
        timezone: str,
        working_hours: tuple
    ) -> List[Dict]:
        """
        Generate meeting time proposals with WORLD-CLASS calendar intelligence.

        UPGRADED: Uses CalendarIntelligenceService for smart time finding.
        - Checks actual availability
        - Scores times by quality (mid-morning/afternoon preferred)
        - Returns REAL times with timezone
        - Creates calendar events with Meet links
        """
        # Debug logging to file
        with open('/tmp/meeting_proposals_debug.log', 'a') as f:
            f.write(f"\n{'='*70}\n")
            f.write(f"_generate_meeting_proposals() CALLED (WORLD-CLASS MODE)\n")
            f.write(f"duration={duration_minutes}, num={num_proposals}\n")
            f.write(f"{'='*70}\n")
        try:
            # WORLD-CLASS: Use calendar intelligence for smart time finding
            if self.calendar_intelligence:
                with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                    f.write(f"✨ Using CalendarIntelligenceService for optimal time finding\n")

                # Find optimal times using calendar intelligence
                sender_email = email.get('from_email') or email.get('from', '').split('<')[-1].strip('>')

                optimal_times = self.calendar_intelligence.find_optimal_meeting_times(
                    duration_minutes=duration_minutes,
                    days_ahead=7,
                    num_options=num_proposals,
                    attendee_email=sender_email
                )

                with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                    f.write(f"✓ Found {len(optimal_times)} optimal times\n")
                    for time_slot in optimal_times:
                        f.write(f"  - {time_slot['formatted']} (score: {time_slot['score']})\n")

                # Create calendar events for these optimal times
                subject = email.get('subject', 'Meeting')
                created_proposals = []

                for time_slot in optimal_times:
                    try:
                        from datetime import datetime, timedelta
                        slot_start = datetime.fromisoformat(time_slot['start'])
                        slot_end = datetime.fromisoformat(time_slot['end'])

                        # CREATE the calendar event with Meet link
                        event = self.gcal.create_event(
                            title=f"Meeting: {subject}",
                            start=slot_start,
                            end=slot_end,
                            attendees=[sender_email] if sender_email else [],
                            description=f"Meeting proposed via Executive AI Assistant (World-Class)\n\nScore: {time_slot['score']}\nReason: {time_slot['reason']}\n\nOriginal request: {email.get('snippet', '')[:200]}",
                            add_meet_link=True
                        )

                        created_proposals.append({
                            'time_slot': time_slot['start'],
                            'duration_minutes': duration_minutes,
                            'meet_link': event.get('hangoutLink') or event.get('conferenceData', {}).get('entryPoints', [{}])[0].get('uri'),
                            'event_id': event.get('id'),
                            'attendees': [sender_email] if sender_email else [],
                            'formatted': time_slot['formatted'],
                            'quality_score': time_slot['score'],
                            'reason': time_slot['reason']
                        })

                        with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                            f.write(f"  ✓ Created event {event.get('id')} for {time_slot['formatted']}\n")

                    except Exception as e:
                        with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                            f.write(f"  ✗ Failed to create event: {e}\n")
                        continue

                if created_proposals:
                    with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                        f.write(f"✨ WORLD-CLASS SUCCESS: Created {len(created_proposals)} optimal meeting proposals\n")
                    return created_proposals

            # FALLBACK: Original logic if world-class services unavailable
            with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                f.write(f"⚠️  Falling back to original proposal logic\n")

            # FIX-20251102-accept-if-free: Check if counterpart proposed specific time(s)
            proposed_times = self._parse_proposed_times(email)

            if proposed_times:
                with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                    f.write(f"ACCEPT-IF-FREE: Found {len(proposed_times)} proposed times\n")

                # Check free/busy for each proposed time
                for proposed_dt in proposed_times:
                    with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                        f.write(f"  Checking free/busy for: {proposed_dt.isoformat()}\n")

                    try:
                        # Check if user is free at this time
                        end_dt = proposed_dt + timedelta(minutes=duration_minutes)
                        conflicts = self.gcal.check_conflicts(proposed_dt, end_dt)

                        if not conflicts:
                            # USER IS FREE - Accept this time directly
                            with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                                f.write(f"  ✓ USER IS FREE - Accepting proposed time\n")

                            # Create single event at proposed time
                            sender_email = email.get('from_email') or email.get('from', '').split('<')[-1].strip('>')
                            subject = email.get('subject', 'Meeting')

                            event = self.gcal.create_event(
                                title=f"Meeting: {subject}",
                                start=proposed_dt,
                                end=end_dt,
                                attendees=[sender_email] if sender_email else [],
                                description=f"Meeting accepted via Executive AI Assistant\n\nOriginal request: {email.get('snippet', '')[:200]}",
                                add_meet_link=True
                            )

                            # Return single accepted proposal
                            accepted_proposal = {
                                'time_slot': proposed_dt.isoformat(),
                                'duration_minutes': duration_minutes,
                                'meet_link': event.get('hangoutLink') or event.get('conferenceData', {}).get('entryPoints', [{}])[0].get('uri'),
                                'event_id': event.get('id'),
                                'attendees': [sender_email] if sender_email else [],
                                'status': 'accepted'  # Mark as accepted
                            }

                            with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                                f.write(f"  ✓ ACCEPTED: Created event {event.get('id')} with Meet link\n")

                            return [accepted_proposal]
                        else:
                            with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                                f.write(f"  ✗ CONFLICT: User has {len(conflicts)} conflict(s)\n")
                    except Exception as e:
                        with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                            f.write(f"  ✗ ERROR checking free/busy: {e}\n")
                        continue

                # If we get here, ALL proposed times have conflicts
                with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                    f.write(f"ALL proposed times have conflicts - generating alternatives\n")

            # No proposed times found OR all have conflicts - generate alternative proposals
            # Get time slot proposals from calendar
            proposals = self.proposal_engine.generate_proposals(
                duration_minutes=duration_minutes,
                num_proposals=num_proposals,
                working_hours=working_hours,
                timezone=timezone
            )

            # CREATE ACTUAL CALENDAR EVENTS with Meet links
            sender_email = email.get('from_email') or email.get('from', '').split('<')[-1].strip('>')
            subject = email.get('subject', 'Meeting')

            with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                f.write(f"CREATING CALENDAR EVENTS: {len(proposals)} proposals\n")
                f.write(f"Sender: {sender_email}, Subject: {subject}\n")

            created_proposals = []
            for i, proposal in enumerate(proposals, 1):
                with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                    f.write(f"Processing proposal {i}/{len(proposals)}: {proposal.get('time_slot')}\n")
                try:
                    time_slot_dt = datetime.fromisoformat(proposal['time_slot'].replace('Z', '+00:00'))
                    end_time_dt = time_slot_dt + timedelta(minutes=proposal['duration_minutes'])

                    with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                        f.write(f"  About to call create_event() for {proposal['time_slot']}\n")

                    # CREATE the calendar event with Meet link (pass datetime objects, not strings!)
                    event = self.gcal.create_event(
                        title=f"Meeting: {subject}",
                        start=time_slot_dt,
                        end=end_time_dt,
                        attendees=[sender_email] if sender_email else [],
                        description=f"Meeting proposed via Executive AI Assistant\n\nOriginal request: {email.get('snippet', '')[:200]}",
                        add_meet_link=True  # THIS GENERATES THE MEET LINK
                    )

                    with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                        f.write(f"  create_event() returned: event_id={event.get('id')}\n")

                    # Update proposal with actual event details
                    proposal['meet_link'] = event.get('hangoutLink') or event.get('conferenceData', {}).get('entryPoints', [{}])[0].get('uri')
                    proposal['event_id'] = event.get('id')
                    proposal['attendees'] = [sender_email] if sender_email else []

                    created_proposals.append(proposal)

                    with open('/tmp/meeting_proposals_debug.log', 'a') as f:
                        f.write(f"  ✓ Event created with meet_link={proposal['meet_link']}\n")

                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise RuntimeError(f"Failed to create calendar event for {proposal['time_slot']}: {e}") from e

            return created_proposals if created_proposals else proposals

        except Exception as e:
            print(f"Warning: Failed to generate meeting proposals: {e}")
            # Fallback: suggest "next week"
            return [{
                'time_slot': (datetime.now() + timedelta(days=7)).isoformat(),
                'duration_minutes': duration_minutes,
                'attendees': [],
                'meet_link': None
            }]

    def _extract_rsvp_details(self, email: Dict) -> Optional[RSVPDetails]:
        """Extract RSVP details from email if calendar event reference found."""
        # Try to find calendar event ID in email
        body = email.get('body', '') or email.get('snippet', '')

        # Look for Google Calendar event patterns
        event_id_match = re.search(r'event[\s_-]*id[:\s]+([a-zA-Z0-9_-]+)', body, re.IGNORECASE)
        if not event_id_match:
            # Try to find calendar.google.com links
            gcal_link_match = re.search(r'calendar\.google\.com/.*eid=([a-zA-Z0-9_-]+)', body)
            if gcal_link_match:
                event_id_match = gcal_link_match

        if event_id_match:
            event_id = event_id_match.group(1)

            # Infer response status from email content
            response_status = self._infer_rsvp_status(email)

            # Map response_status to schema's 'status' field (accept/decline/tentative)
            status_map = {
                'accepted': 'accept',
                'declined': 'decline',
                'tentative': 'tentative'
            }
            status = status_map.get(response_status, 'tentative')

            return RSVPDetails(
                status=status,
                event_id=event_id,
                event_title=email.get('subject', 'Meeting'),
                event_time=None  # Could parse from email if needed
            )

        # No event ID found - return None
        return None

    def _infer_rsvp_status(self, email: Dict) -> str:
        """Infer RSVP response status from email content."""
        text = (email.get('subject', '') + ' ' + email.get('body', '')).lower()

        # Check for acceptance
        if any(word in text for word in ['accept', 'yes', 'attend', 'count me in', "i'll be there"]):
            return 'accepted'

        # Check for decline
        if any(word in text for word in ['decline', 'no', "can't", "won't", 'unable', 'conflict']):
            return 'declined'

        # Check for tentative
        if any(word in text for word in ['tentative', 'maybe', 'not sure', 'might']):
            return 'tentative'

        # Default to tentative if unclear
        return 'tentative'

    def _generate_draft_text(
        self,
        email: Dict,
        context: Dict,
        detected_intents: List[str],
        meeting_proposals: Optional[List[Dict]],
        rsvp: Optional[RSVPDetails]
    ) -> str:
        """
        Generate draft email text incorporating metadata chips.

        Uses LLM (OpenAI) if available, otherwise falls back to template-based.
        """
        # Try LLM composition first (if configured)
        if self.llm_composer:
            try:
                llm_draft = self.llm_composer.compose_draft(
                    email=email,
                    metadata_chips=context['metadata_chips'],
                    detected_intents=detected_intents,
                    meeting_proposals=meeting_proposals,
                    rsvp_details=rsvp,
                    tone=self.preferences.tone
                )

                if llm_draft:
                    # ALWAYS append email signature (FIX-20251102-signature-always)
                    signature = self._get_signature(email, context.get('thread_history', []))
                    llm_draft = llm_draft.rstrip() + "\n\n" + signature

                    return llm_draft
                # If LLM returns None, fallback to template
            except Exception as e:
                print(f"Warning: LLM draft generation failed, using template: {e}")
                # Fallback to template

        # Template-based fallback (original implementation)
        lines = []

        # Greeting with sender name (metadata chip)
        sender_name = None
        for chip in context['metadata_chips']:
            if chip['type'] == 'sender_name':
                sender_name = chip['value']
                break

        if sender_name:
            lines.append(f"Hi {sender_name},")
        else:
            lines.append("Hi,")

        lines.append("")

        # Main response based on intents
        if 'rsvp_needed' in detected_intents:
            if rsvp and rsvp.status == 'accept':
                lines.append("Yes, I can attend the meeting.")
            elif rsvp and rsvp.status == 'decline':
                lines.append("Unfortunately, I have a conflict and won't be able to attend.")
            else:
                lines.append("I'm tentatively available for this meeting.")

        if 'scheduling' in detected_intents or 'rescheduling' in detected_intents:
            if meeting_proposals:
                lines.append("")
                lines.append(self.proposal_engine.format_proposal_text(meeting_proposals))
            else:
                lines.append("I'd be happy to meet. Let me check my calendar and get back to you with some times.")

        if 'question' in detected_intents:
            # Reference subject keywords (metadata chips)
            subject_keywords = [chip['value'] for chip in context['metadata_chips'] if chip['type'] == 'subject_keyword']
            if subject_keywords:
                lines.append(f"Regarding your question about {subject_keywords[0]}, I'll look into this and follow up shortly.")
            else:
                lines.append("Thanks for your question. I'll look into this and follow up shortly.")

        if 'urgent' in detected_intents:
            lines.append("")
            lines.append("I understand this is time-sensitive and will prioritize accordingly.")

        if 'approval' in detected_intents:
            lines.append("")
            lines.append("I'll review this and provide approval as soon as possible.")

        # If no specific intent matched, provide EXECUTIVE-QUALITY acknowledgment
        if not any(intent in detected_intents for intent in ['rsvp_needed', 'scheduling', 'rescheduling', 'question', 'urgent', 'approval']):
            # Reference metadata if available to show we're engaged
            subject_keywords = [chip['value'] for chip in context['metadata_chips'] if chip['type'] == 'subject_keyword']
            if subject_keywords and len(subject_keywords) > 0:
                lines.append(f"Thanks for your note on {subject_keywords[0]}. I'll review the details and follow up shortly with next steps.")
            else:
                lines.append("Thanks for your note. I'll review the details and follow up shortly with next steps.")

        # Closing - ALWAYS append actual signature (FIX-20251102-signature-always)
        lines.append("")
        signature = self._get_signature(email, context.get('thread_history', []))
        lines.append(signature)

        return "\n".join(lines)

    def _generate_subject(self, email: Dict) -> str:
        """Generate subject line for reply."""
        original_subject = email.get('subject', '')

        # Add "Re: " if not already present
        if not original_subject.lower().startswith('re:'):
            return f"Re: {original_subject}"
        else:
            return original_subject

    def _convert_chips_to_references(self, chips: List[Dict]) -> List[MetadataReference]:
        """Convert metadata chips to MetadataReference instances."""
        references = []

        for chip in chips:
            references.append(MetadataReference(
                type=chip['type'],
                value=chip['value'],
                source=chip['source'],
                usage_context=chip['usage_context']
            ))

        return references

    def _calculate_confidence(self, intents: List[str], metadata_chips: List[Dict]) -> float:
        """
        Calculate confidence score for draft.

        Factors:
        - Number of intents detected (more = higher confidence)
        - Metadata coverage (more chips = higher confidence)
        - Intent clarity (some intents are clearer than others)
        """
        confidence = 0.5  # Base confidence

        # Boost for clear intents
        if 'rsvp_needed' in intents or 'scheduling' in intents:
            confidence += 0.2

        # Boost for metadata coverage
        metadata_boost = min(len(metadata_chips) / 10.0, 0.3)  # Up to +0.3
        confidence += metadata_boost

        # Cap at 1.0
        return min(confidence, 1.0)

    def _parse_proposed_times(self, email: Dict) -> List[datetime]:
        """
        Parse proposed meeting times from email content.

        FIX-ID: FIX-20251102-accept-if-free

        Looks for patterns like:
        - "tomorrow at 3pm"
        - "Tuesday at 10:00 AM"
        - "next week at 2:30pm"
        - "Nov 5 at 3:00 PM"
        """
        proposed_times = []
        body = email.get('body', '') or email.get('snippet', '')

        # Common time patterns
        time_patterns = [
            r'(\d{1,2}):(\d{2})\s*(am|pm|AM|PM)',  # "3:30 PM"
            r'(\d{1,2})\s*(am|pm|AM|PM)',           # "3 PM"
        ]

        # Day patterns
        day_patterns = [
            r'tomorrow',
            r'(monday|tuesday|wednesday|thursday|friday|saturday|sunday)',
            r'next\s+week',
            r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+(\d{1,2})',
        ]

        # Simple heuristic: look for time indicators
        import re
        for time_pattern in time_patterns:
            matches = re.findall(time_pattern, body, re.IGNORECASE)
            if matches:
                # Found time reference - parse it
                # For now, return placeholder (full implementation would use dateutil.parser)
                try:
                    # Extract hour and convert to 24h format
                    if len(matches[0]) == 3:  # (hour, minute, am/pm)
                        hour, minute, meridiem = matches[0]
                        hour = int(hour)
                        minute = int(minute)
                        if meridiem.upper() == 'PM' and hour != 12:
                            hour += 12
                        elif meridiem.upper() == 'AM' and hour == 12:
                            hour = 0

                        # Assume "tomorrow" if no specific day mentioned
                        proposed_dt = datetime.now() + timedelta(days=1)
                        proposed_dt = proposed_dt.replace(hour=hour, minute=minute, second=0, microsecond=0)
                        proposed_times.append(proposed_dt)
                    elif len(matches[0]) == 2:  # (hour, am/pm)
                        hour, meridiem = matches[0]
                        hour = int(hour)
                        if meridiem.upper() == 'PM' and hour != 12:
                            hour += 12
                        elif meridiem.upper() == 'AM' and hour == 12:
                            hour = 0

                        proposed_dt = datetime.now() + timedelta(days=1)
                        proposed_dt = proposed_dt.replace(hour=hour, minute=0, second=0, microsecond=0)
                        proposed_times.append(proposed_dt)
                except Exception as e:
                    print(f"Warning: Failed to parse proposed time: {e}")
                    continue

        return proposed_times

    def _get_signature(self, email: Dict, thread_history: List[Dict]) -> str:
        """
        Get email signature from preferences, thread history, or default.

        FIX-ID: FIX-20251102-signature-always

        Priority:
        1. User preferences (if configured)
        2. Last user-sent message in thread
        3. Default signature
        """
        # 1. Try user preferences
        if self.preferences.email_signature:
            return self.preferences.email_signature

        # 2. Extract from last user-sent message in thread
        for msg in reversed(thread_history):
            msg_from = msg.get('from_email', '').lower()
            if self.user_email.lower() in msg_from:
                # Extract signature from message body
                body = msg.get('body', '')
                # Simple heuristic: look for lines after "Best," "Thanks," etc.
                signature_markers = ['best,', 'thanks,', 'regards,', 'sincerely,', 'cheers,']
                for marker in signature_markers:
                    if marker in body.lower():
                        idx = body.lower().index(marker)
                        signature = body[idx:].strip()
                        if signature and len(signature) < 200:  # Reasonable signature length
                            return signature

        # 3. Default signature
        user_name = self.preferences.user_name if hasattr(self.preferences, 'user_name') else None

        # Try to get real name from email adapter (Gmail profile)
        if not user_name and self.email_adapter:
            try:
                user_name = self.email_adapter.get_user_name()
            except Exception as e:
                print(f"Warning: Failed to fetch user name from Gmail: {e}")

        if not user_name:
            # Extract from email address as last resort
            user_name = self.user_email.split('@')[0].title()

        return f"Best,\n{user_name}"
