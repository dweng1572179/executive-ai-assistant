"""
Email Draft Bundle v1 - Production Contract

This module defines the email_draft_bundle/v1 contract that enforces:
- Metadata-rich drafts (≥3 metadata references REQUIRED)
- Intent detection with action alignment
- RSVP/scheduling workflow support
- Meeting proposal generation

CRITICAL: This contract is validated by G1 gate tests.
All draft generators MUST return EmailDraftBundle instances.

FIX-ID: FIX-20251101-drafting-contract
"""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, validator


class MetadataReference(BaseModel):
    """
    Single metadata element extracted from thread context.

    Examples:
        - {type: 'sender_name', value: 'John Smith', source: 'email', usage_context: 'greeting'}
        - {type: 'date', value: 'tomorrow at 2pm', source: 'thread', usage_context: 'meeting proposal'}
        - {type: 'company', value: 'Acme Corp', source: 'email', usage_context: 'partnership discussion'}
    """
    type: Literal['sender_name', 'date', 'amount', 'company', 'product', 'person', 'location', 'subject_keyword']
    value: str = Field(..., min_length=1, description="Actual metadata value extracted")
    source: Literal['thread', 'email', 'calendar', 'context']
    usage_context: str = Field(..., min_length=1, description="How this metadata was used in the draft")


class MeetingProposal(BaseModel):
    """
    Time slot proposal for scheduling meetings.

    Generated when 'scheduling' intent is detected.
    Must respect working hours (9-5) and user timezone.
    """
    time_slot: str = Field(..., description="ISO 8601 datetime (e.g., 2025-11-02T14:00:00-08:00)")
    duration_minutes: int = Field(..., ge=15, le=480, description="Meeting duration (15-480 min)")
    attendees: List[str] = Field(default_factory=list, description="Email addresses of attendees")
    meet_link: Optional[str] = Field(None, description="Google Meet/Zoom link if generated")
    event_id: Optional[str] = Field(None, description="Calendar event ID if event created")

    @validator('time_slot')
    def validate_iso_format(cls, v):
        """Ensure time_slot is valid ISO 8601 datetime."""
        from datetime import datetime
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
        except ValueError:
            raise ValueError(f'Invalid ISO 8601 datetime: {v}')
        return v


class RSVPDetails(BaseModel):
    """
    RSVP response details for calendar invitations.

    Generated when 'rsvp_needed' intent is detected.
    Must include event details for confirmation draft.
    """
    status: Literal['accept', 'decline', 'tentative']
    event_title: str = Field(..., min_length=1)
    event_id: str = Field(..., min_length=1, description="Calendar event ID")
    event_time: Optional[str] = Field(None, description="ISO 8601 datetime of event")
    location: Optional[str] = None
    video_link: Optional[str] = None


class Action(BaseModel):
    """
    Actionable item extracted from email.

    Types:
        - schedule_meeting: Create calendar event
        - accept_rsvp: Accept calendar invitation
        - decline_rsvp: Decline calendar invitation
        - tentative_rsvp: Tentatively accept calendar invitation
        - follow_up: Set reminder for follow-up
        - delegate: Forward to another person
    """
    type: Literal['schedule_meeting', 'accept_rsvp', 'decline_rsvp', 'tentative_rsvp', 'follow_up', 'delegate']
    description: str = Field(..., min_length=1)
    params: Dict = Field(default_factory=dict, description="Action-specific parameters")


class EmailDraftBundle(BaseModel):
    """
    Complete email draft bundle with metadata and analysis.

    CRITICAL CONTRACT ENFORCEMENT:
    - used_metadata MUST have ≥3 elements (enforced by min_items=3)
    - If scheduling detected, meeting_proposals MUST be populated
    - If RSVP detected, rsvp MUST be populated

    This contract is validated by G1 gate tests:
    - ≥95% of drafts must have ≥3 metadata references
    - ≥95% intent recall for scheduling/RSVP
    - ≤3% false positive rate
    """
    # Core output
    draft_text: str = Field(..., min_length=10, description="Generated email draft text")
    subject: str = Field(..., min_length=1, description="Email subject line")

    # Metadata tracking (CRITICAL: ≥3 required for G1 gate compliance)
    used_metadata: List[MetadataReference] = Field(
        ...,
        min_items=3,
        description="Metadata references used in draft (MUST BE ≥3)"
    )

    # Intent analysis
    detected_intents: List[str] = Field(
        default_factory=list,
        description="Detected intents: ['scheduling', 'rsvp_needed', 'question', 'urgent', etc.]"
    )

    # Actionable items
    actions: List[Action] = Field(
        default_factory=list,
        description="Actionable items extracted from email"
    )

    # Meeting proposals (required if 'scheduling' in detected_intents)
    meeting_proposals: Optional[List[MeetingProposal]] = Field(
        None,
        description="Meeting time proposals (populated when scheduling intent detected)"
    )

    # RSVP details (required if 'rsvp_needed' in detected_intents)
    rsvp: Optional[RSVPDetails] = Field(
        None,
        description="RSVP response details (populated when RSVP intent detected)"
    )

    # Quality metrics
    confidence: float = Field(..., ge=0.0, le=1.0, description="Draft quality confidence (0-1)")
    metadata_coverage_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Ratio: used_metadata.length / total_available_metadata"
    )

    # Thread context for transparency
    thread_message_count: int = Field(default=0, description="Number of messages in thread analyzed")

    @validator('used_metadata')
    def validate_metadata_count(cls, v):
        """
        CRITICAL VALIDATION: Enforce ≥3 metadata references.

        This is the core requirement from mandate's acceptance criteria.
        G1 gate will fail if <95% of drafts meet this requirement.
        """
        if len(v) < 3:
            raise ValueError(
                f'Insufficient metadata references: {len(v)} < 3. '
                f'Draft MUST include at least 3 metadata elements (sender_name, date, company, etc.)'
            )
        return v

    @validator('meeting_proposals')
    def validate_scheduling_intent_alignment(cls, v, values):
        """
        Validate intent-action alignment: scheduling intent → meeting proposals.
        """
        detected_intents = values.get('detected_intents', [])
        if 'scheduling' in detected_intents and not v:
            raise ValueError(
                'Scheduling intent detected but no meeting_proposals provided. '
                'Must generate 2-3 time slot proposals when scheduling is detected.'
            )
        return v

    @validator('rsvp')
    def validate_rsvp_intent_alignment(cls, v, values):
        """
        Validate intent-action alignment: RSVP intent → RSVP details.
        """
        detected_intents = values.get('detected_intents', [])
        if 'rsvp_needed' in detected_intents and not v:
            raise ValueError(
                'RSVP intent detected but no rsvp details provided. '
                'Must include RSVP status (accept/decline/tentative) and event details.'
            )
        return v


class ValidationResult(BaseModel):
    """
    Result of EmailDraftBundle validation.

    Used by G1 gate tests to track pass/fail per draft.
    """
    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    metadata_count: int = Field(default=0)
    intent_recall_score: Optional[float] = Field(None, description="Intent detection accuracy (0-1)")


def validate_draft_bundle(bundle: EmailDraftBundle, expected_intents: Optional[List[str]] = None) -> ValidationResult:
    """
    Validate EmailDraftBundle against contract requirements.

    Args:
        bundle: Draft bundle to validate
        expected_intents: Optional ground truth intents for recall calculation

    Returns:
        ValidationResult with pass/fail status and detailed errors

    Example:
        >>> bundle = EmailDraftBundle(...)
        >>> result = validate_draft_bundle(bundle, expected_intents=['scheduling'])
        >>> if not result.valid:
        ...     print(f"Validation failed: {result.errors}")
    """
    errors = []
    warnings = []

    # CRITICAL: Metadata count ≥3
    metadata_count = len(bundle.used_metadata)
    if metadata_count < 3:
        errors.append(f'Insufficient metadata: {metadata_count} < 3')

    # Intent-action alignment checks
    if 'scheduling' in bundle.detected_intents:
        if not bundle.meeting_proposals:
            errors.append('Scheduling intent detected but no meeting_proposals')
        elif len(bundle.meeting_proposals) < 2:
            warnings.append('Scheduling detected but <2 meeting proposals (recommend 2-3)')

    if 'rsvp_needed' in bundle.detected_intents:
        if not bundle.rsvp:
            errors.append('RSVP intent detected but no rsvp details')

    # Confidence checks
    if bundle.confidence < 0.5:
        warnings.append(f'Low confidence score: {bundle.confidence:.2f}')

    # Metadata coverage checks
    if bundle.metadata_coverage_score < 0.5:
        warnings.append(f'Low metadata coverage: {bundle.metadata_coverage_score:.2f}')

    # Intent recall calculation (if ground truth provided)
    intent_recall_score = None
    if expected_intents:
        detected_set = set(bundle.detected_intents)
        expected_set = set(expected_intents)

        if expected_set:
            true_positives = len(detected_set.intersection(expected_set))
            intent_recall_score = true_positives / len(expected_set)

            if intent_recall_score < 0.95:
                errors.append(
                    f'Low intent recall: {intent_recall_score:.2%} < 95%. '
                    f'Expected {expected_set}, got {detected_set}'
                )

    return ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        metadata_count=metadata_count,
        intent_recall_score=intent_recall_score
    )
