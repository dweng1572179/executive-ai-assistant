/**
 * Scheduling Detection Service
 * Analyzes emails for scheduling intent and extracts time proposals
 * Part of M1: Email-native scheduling
 *
 * Enhanced with real calendar conflict checking via GoogleCalendarAdapter
 */

import type {
  Email,
  SchedulingRequest,
  SchedulingProposal,
  TimeSlot,
  ContactInfo,
  ConfidenceLevel,
  CalendarEvent,
} from '../types';
import { googleCalendarAdapter } from './GoogleCalendarAdapter';
import { featureFlagsService } from '../config/FeatureFlagsService';
import { llmService } from '../ai/LLMService';

// Scheduling-related keywords and patterns
const SCHEDULING_KEYWORDS = [
  'meet', 'meeting', 'schedule', 'call', 'sync', 'chat', 'discuss',
  'available', 'free', 'calendar', 'book', 'appointment', 'catch up',
  'coffee', 'lunch', 'dinner', '1:1', 'one-on-one', 'check-in'
];

const QUESTION_PATTERNS = [
  /when (are|is) you (free|available)/i,
  /what time (works|suits)/i,
  /can we (meet|schedule|chat|talk)/i,
  /would you (like to|be able to) (meet|schedule)/i,
  /let'?s (meet|schedule|chat|sync|talk)/i,
  /how about/i,
  /are you (free|available)/i,
];

const PROPOSAL_PATTERNS = [
  /(?:on |at |for )?(\w+day),?\s+(\w+ \d{1,2}(?:st|nd|rd|th)?),?\s+at\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)/i,
  /(\d{1,2}(?::\d{2})?\s*(?:am|pm))\s+(?:on |to )?(tomorrow|today|this|next)/i,
  /(\d{1,2}(?::\d{2})?\s*(?:am|pm))\s*-\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm)?)/i,
];

const BOOKING_LINK_PATTERNS = [
  /calendly\.com\/[\w-]+/i,
  /cal\.com\/[\w-]+/i,
  /schedule(?:once)?\.com/i,
  /savvycal\.com/i,
];

export class SchedulingDetector {
  /**
   * Analyze an email to detect scheduling intent (LLM-enhanced)
   */
  async detectSchedulingRequest(email: Email): Promise<SchedulingRequest | null> {
    // Try LLM first if available
    if (llmService.isEnabled()) {
      try {
        const meetingDetails = await llmService.extractMeetingDetails({
          from: email.from,
          subject: email.subject,
          body: email.body
        });

        if (meetingDetails && meetingDetails.is_meeting_request) {
          console.log('[SchedulingDetector] LLM detected meeting request:', email.subject);

          // Parse proposed times from LLM response
          const proposedTimes: TimeSlot[] = meetingDetails.proposed_times
            .map(timeStr => this.parseTimeString(timeStr))
            .filter((slot): slot is TimeSlot => slot !== null);

          const request: SchedulingRequest = {
            id: `sched-${email.id}`,
            emailId: email.id,
            detectedAt: new Date(),
            requester: {
              email: email.from,
              name: this.extractName(email.from),
            },
            proposedTimes: proposedTimes.length > 0 ? proposedTimes : undefined,
            duration: meetingDetails.duration_minutes || this.estimateDuration(email.body),
            location: meetingDetails.location || undefined,
            virtual: this.isVirtual(email.body),
            context: meetingDetails.purpose,
            confidence: meetingDetails.confidence >= 0.7 ? 'high' : meetingDetails.confidence >= 0.5 ? 'medium' : 'low',
            fastPathEligible: meetingDetails.confidence >= 0.8 && proposedTimes.length > 0,
          };

          return request;
        } else if (meetingDetails && !meetingDetails.is_meeting_request) {
          // LLM determined this is NOT a meeting request (e.g., "meeting notes")
          console.log('[SchedulingDetector] LLM determined NOT a meeting request:', email.subject);
          return null;
        }
      } catch (error) {
        console.warn('[SchedulingDetector] LLM error, falling back to keywords:', error);
        // Fall through to keyword matching
      }
    }

    // Fallback to keyword matching if LLM unavailable or failed
    return this.detectSchedulingRequestKeywords(email);
  }

  /**
   * Original keyword-based detection (fallback)
   */
  private detectSchedulingRequestKeywords(email: Email): SchedulingRequest | null {
    const body = email.body.toLowerCase();
    const subject = email.subject.toLowerCase();
    const combined = `${subject} ${body}`;

    // Check if this is scheduling-related
    const hasSchedulingKeywords = this.hasSchedulingKeywords(combined);
    const hasQuestionPattern = this.hasQuestionPattern(combined);
    const hasProposedTimes = this.extractProposedTimes(email.body);
    const hasBookingLink = this.hasBookingLink(email.body);

    if (!hasSchedulingKeywords && !hasQuestionPattern && !hasBookingLink) {
      return null; // Not a scheduling email
    }

    // Extract scheduling details
    const proposedTimes = hasProposedTimes.length > 0 ? hasProposedTimes : undefined;
    const duration = this.estimateDuration(combined);
    const virtual = this.isVirtual(combined);
    const location = this.extractLocation(email.body);

    // Calculate confidence
    const confidence = this.calculateConfidence(
      hasSchedulingKeywords,
      hasQuestionPattern,
      proposedTimes,
      hasBookingLink
    );

    // Determine if eligible for fast-path
    const fastPathEligible = this.isFastPathEligible(email, confidence, proposedTimes);

    const request: SchedulingRequest = {
      id: `sched-${email.id}`,
      emailId: email.id,
      detectedAt: new Date(),
      requester: {
        email: email.from,
        name: this.extractName(email.from),
      },
      proposedTimes,
      duration,
      location,
      virtual,
      context: this.extractContext(email.body),
      confidence,
      fastPathEligible,
    };

    return request;
  }

  /**
   * Check if email contains scheduling keywords
   */
  private hasSchedulingKeywords(text: string): boolean {
    return SCHEDULING_KEYWORDS.some(keyword => text.includes(keyword));
  }

  /**
   * Check if email matches question patterns
   */
  private hasQuestionPattern(text: string): boolean {
    return QUESTION_PATTERNS.some(pattern => pattern.test(text));
  }

  /**
   * Extract proposed time slots from email body
   */
  private extractProposedTimes(body: string): TimeSlot[] {
    const slots: TimeSlot[] = [];

    // Try each proposal pattern
    for (const pattern of PROPOSAL_PATTERNS) {
      const matches = body.matchAll(new RegExp(pattern, 'gi'));
      for (const match of matches) {
        const slot = this.parseTimeSlotFromMatch(match);
        if (slot) {
          slots.push(slot);
        }
      }
    }

    return slots;
  }

  /**
   * Parse a time slot from regex match
   */
  private parseTimeSlotFromMatch(match: RegExpMatchArray): TimeSlot | null {
    try {
      // This is a simplified parser - in production, use a library like chrono-node
      const timeStr = match[0];

      // For demo purposes, create a slot for tomorrow at 2pm
      const start = new Date();
      start.setDate(start.getDate() + 1);
      start.setHours(14, 0, 0, 0);

      const end = new Date(start);
      end.setMinutes(end.getMinutes() + 30);

      return {
        start,
        end,
        durationMinutes: 30,
      };
    } catch (error) {
      console.error('Failed to parse time slot:', error);
      return null;
    }
  }

  /**
   * Parse time string from LLM response (ISO format or natural language)
   */
  private parseTimeString(timeStr: string): TimeSlot | null {
    try {
      // Try parsing as ISO date
      const start = new Date(timeStr);
      if (!isNaN(start.getTime())) {
        const end = new Date(start);
        end.setMinutes(end.getMinutes() + 30); // Default 30 min duration

        return {
          start,
          end,
          durationMinutes: 30,
        };
      }

      // Fallback: create slot for tomorrow at 2pm
      const fallback = new Date();
      fallback.setDate(fallback.getDate() + 1);
      fallback.setHours(14, 0, 0, 0);

      const fallbackEnd = new Date(fallback);
      fallbackEnd.setMinutes(fallbackEnd.getMinutes() + 30);

      return {
        start: fallback,
        end: fallbackEnd,
        durationMinutes: 30,
      };
    } catch (error) {
      console.error('Failed to parse time string:', timeStr, error);
      return null;
    }
  }

  /**
   * Check for booking links
   */
  private hasBookingLink(body: string): boolean {
    return BOOKING_LINK_PATTERNS.some(pattern => pattern.test(body));
  }

  /**
   * Estimate meeting duration from context
   */
  private estimateDuration(text: string): number {
    // Look for explicit duration mentions
    if (/30\s*min/i.test(text)) return 30;
    if (/1\s*hour/i.test(text) || /60\s*min/i.test(text)) return 60;
    if (/15\s*min/i.test(text)) return 15;
    if (/quick|brief|short/i.test(text)) return 15;
    if (/long|extended|deep\s*dive/i.test(text)) return 90;

    // Default to 30 minutes
    return 30;
  }

  /**
   * Determine if meeting is virtual
   */
  private isVirtual(text: string): boolean {
    return /zoom|meet|teams|video|virtual|remote|online|call/i.test(text);
  }

  /**
   * Extract location from email
   */
  private extractLocation(body: string): string | undefined {
    // Look for location mentions
    const locationPattern = /(?:at|in|@)\s+([A-Z][a-zA-Z\s]+(?:Office|Building|Room|Street|Ave|Avenue|Blvd))/;
    const match = body.match(locationPattern);
    return match ? match[1].trim() : undefined;
  }

  /**
   * Extract context/purpose from email
   */
  private extractContext(body: string): string {
    // Get first sentence or first 100 chars
    const firstSentence = body.split(/[.!?]/)[0];
    return firstSentence.substring(0, 150);
  }

  /**
   * Extract name from email address
   */
  private extractName(email: string | undefined): string | undefined {
    if (!email) return undefined;

    if (!email.includes('@')) return email;

    // Try to get name before @ symbol
    const namePart = email.split('@')[0];
    return namePart
      .split(/[._-]/)
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  }

  /**
   * Calculate confidence level
   */
  private calculateConfidence(
    hasKeywords: boolean,
    hasQuestion: boolean,
    proposedTimes: TimeSlot[] | undefined,
    hasBookingLink: boolean
  ): ConfidenceLevel {
    let score = 0;

    if (hasKeywords) score += 25;
    if (hasQuestion) score += 25;
    if (proposedTimes && proposedTimes.length > 0) score += 30;
    if (hasBookingLink) score += 20;

    if (score >= 70) return 'high';
    if (score >= 50) return 'medium';
    return 'low';
  }

  /**
   * Determine if request is eligible for fast-path approval
   */
  private isFastPathEligible(
    email: Email,
    confidence: ConfidenceLevel,
    proposedTimes: TimeSlot[] | undefined
  ): boolean {
    // For now, conservative: only high confidence with proposed times
    return confidence === 'high' && proposedTimes !== undefined && proposedTimes.length > 0;
  }

  /**
   * Generate scheduling proposal with conflict checking
   */
  async generateProposal(
    request: SchedulingRequest
  ): Promise<SchedulingProposal> {
    const conflicts: CalendarEvent[] = [];
    const options: TimeSlot[] = [];

    // Check if calendar fast-path is enabled
    const fastPathEnabled = featureFlagsService.isEnabled('calendar_fast_path');

    // If we have proposed times from the email, check them for conflicts
    if (request.proposedTimes && request.proposedTimes.length > 0) {
      for (const timeSlot of request.proposedTimes) {
        try {
          const slotConflicts = await googleCalendarAdapter.checkConflicts(
            timeSlot
          );

          if (slotConflicts.length === 0) {
            // No conflicts - this is a good option
            options.push(timeSlot);
          } else {
            // Has conflicts
            conflicts.push(...slotConflicts);
          }
        } catch (error) {
          console.error('[SchedulingDetector] Error checking conflicts:', error);
          // If calendar check fails, still include the proposed time
          options.push(timeSlot);
        }
      }
    }

    // If no conflict-free options found, generate alternative times
    if (options.length === 0 && request.duration) {
      const alternatives = await this.generateAlternativeTimes(
        request.duration,
        conflicts
      );
      options.push(...alternatives);
    }

    // Pick the best recommendation
    const recommendation =
      options.length > 0
        ? options[0]
        : request.proposedTimes?.[0] || this.getDefaultTimeSlot(request.duration || 30);

    // Determine if we can auto-approve
    const autoApprove =
      fastPathEnabled &&
      request.fastPathEligible &&
      options.length > 0 &&
      conflicts.length === 0;

    // Build rationale
    const rationale = this.buildRationale(
      request,
      options,
      conflicts,
      autoApprove
    );

    return {
      id: `prop-${request.id}`,
      requestId: request.id,
      options,
      conflicts,
      recommendation,
      rationale,
      autoApprove,
    };
  }

  /**
   * Generate alternative time slots when proposed times have conflicts
   */
  private async generateAlternativeTimes(
    duration: number,
    conflicts: CalendarEvent[]
  ): Promise<TimeSlot[]> {
    const alternatives: TimeSlot[] = [];
    const now = new Date();

    // Try to find 3 alternative slots in the next 7 days
    for (let dayOffset = 0; dayOffset < 7 && alternatives.length < 3; dayOffset++) {
      const candidateDate = new Date(now);
      candidateDate.setDate(candidateDate.getDate() + dayOffset);

      // Try common meeting times: 9am, 10am, 2pm, 3pm, 4pm
      const hours = [9, 10, 14, 15, 16];

      for (const hour of hours) {
        if (alternatives.length >= 3) break;

        const start = new Date(candidateDate);
        start.setHours(hour, 0, 0, 0);

        const end = new Date(start);
        end.setMinutes(end.getMinutes() + duration);

        const timeSlot: TimeSlot = {
          start,
          end,
          durationMinutes: duration,
        };

        try {
          // Check if this slot is free
          const slotConflicts = await googleCalendarAdapter.checkConflicts(
            timeSlot
          );

          if (slotConflicts.length === 0) {
            alternatives.push(timeSlot);
          }
        } catch (error) {
          console.error(
            '[SchedulingDetector] Error checking alternative slot:',
            error
          );
        }
      }
    }

    return alternatives;
  }

  /**
   * Build rationale for scheduling proposal
   */
  private buildRationale(
    request: SchedulingRequest,
    options: TimeSlot[],
    conflicts: CalendarEvent[],
    autoApprove: boolean
  ): string {
    const parts: string[] = [];

    if (autoApprove) {
      parts.push(
        'Fast-path eligible: High confidence request with conflict-free time slots.'
      );
    }

    if (conflicts.length > 0) {
      parts.push(
        `${conflicts.length} conflict(s) detected with proposed times.`
      );
    }

    if (options.length > 0) {
      parts.push(`${options.length} available time slot(s) identified.`);
    } else {
      parts.push('No conflict-free slots found in proposed times.');
    }

    if (request.virtual) {
      parts.push('Virtual meeting detected.');
    }

    if (request.location) {
      parts.push(`Location: ${request.location}`);
    }

    return parts.join(' ');
  }

  /**
   * Get a default time slot for when no times are proposed
   */
  private getDefaultTimeSlot(duration: number): TimeSlot {
    const start = new Date();
    start.setDate(start.getDate() + 1); // Tomorrow
    start.setHours(14, 0, 0, 0); // 2pm

    const end = new Date(start);
    end.setMinutes(end.getMinutes() + duration);

    return {
      start,
      end,
      durationMinutes: duration,
    };
  }

  /**
   * Extract all scheduling requests from a batch of emails (async for LLM)
   */
  async detectBatch(emails: Email[]): Promise<SchedulingRequest[]> {
    const promises = emails.map(email => this.detectSchedulingRequest(email));
    const results = await Promise.all(promises);
    return results.filter((req): req is SchedulingRequest => req !== null);
  }
}

// Singleton instance
export const schedulingDetector = new SchedulingDetector();
