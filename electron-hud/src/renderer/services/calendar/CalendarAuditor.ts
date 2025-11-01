/**
 * Calendar Auditor Service
 *
 * Performs weekly hygiene checks on calendar events.
 * Identifies issues like:
 * - Events without meeting links
 * - Double-booked time slots
 * - Back-to-back meetings without buffers
 * - Events missing descriptions or agendas
 * - Fragmented calendar (too many short breaks)
 *
 * Part of M5: Advanced intelligence
 */

import type {
  CalendarEvent,
  TimeSlot,
  BusinessDelta,
  SuggestedAction,
} from '../types';
import { googleCalendarAdapter } from './GoogleCalendarAdapter';

/**
 * Calendar hygiene issue types
 */
export type HygieneIssueType =
  | 'missing_meeting_link'
  | 'missing_description'
  | 'double_booked'
  | 'no_buffer'
  | 'fragmented_day'
  | 'too_many_meetings'
  | 'orphaned_tentative'
  | 'missing_attendees';

/**
 * Individual hygiene issue
 */
export interface HygieneIssue {
  type: HygieneIssueType;
  severity: 'critical' | 'high' | 'medium' | 'low';
  event?: CalendarEvent;
  events?: CalendarEvent[]; // For issues involving multiple events
  description: string;
  suggestedFix?: string;
  autoFixable: boolean;
}

/**
 * Weekly audit report
 */
export interface WeeklyAuditReport {
  week: { start: Date; end: Date };
  generatedAt: Date;
  issues: HygieneIssue[];
  metrics: CalendarMetrics;
  recommendations: SuggestedAction[];
  score: number; // 0-100, higher is better
}

/**
 * Calendar health metrics
 */
export interface CalendarMetrics {
  totalMeetings: number;
  totalHours: number;
  averageMeetingDuration: number;
  longestMeetingHours: number;
  backToBackCount: number;
  fragmentationScore: number; // 0-100, lower is more fragmented
  meetingDensity: number; // Meetings per day
  focusTimeHours: number; // Blocks >= 2 hours without meetings
  doubleBookedSlots: number;
}

export class CalendarAuditor {
  /**
   * Run weekly calendar audit
   */
  async auditWeek(weekStart?: Date): Promise<WeeklyAuditReport> {
    // Default to current week
    const start = weekStart || this.getWeekStart(new Date());
    const end = new Date(start);
    end.setDate(end.getDate() + 7);

    // Fetch events for the week
    const events = await googleCalendarAdapter.fetchEvents({
      start,
      end,
    });

    // Run all hygiene checks
    const issues: HygieneIssue[] = [];

    issues.push(...this.checkMissingMeetingLinks(events));
    issues.push(...this.checkMissingDescriptions(events));
    issues.push(...this.checkDoubleBookings(events));
    issues.push(...this.checkBackToBack(events));
    issues.push(...this.checkFragmentation(events));
    issues.push(...this.checkMeetingOverload(events));
    issues.push(...this.checkOrphanedTentative(events));
    issues.push(...this.checkMissingAttendees(events));

    // Calculate metrics
    const metrics = this.calculateMetrics(events, start, end);

    // Generate recommendations
    const recommendations = this.generateRecommendations(issues, metrics);

    // Calculate overall health score
    const score = this.calculateHealthScore(issues, metrics);

    return {
      week: { start, end },
      generatedAt: new Date(),
      issues,
      metrics,
      recommendations,
      score,
    };
  }

  /**
   * Check for events missing meeting links
   */
  private checkMissingMeetingLinks(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    for (const event of events) {
      // Skip if cancelled or all-day event
      if (event.status === 'cancelled') continue;

      // Check if it has attendees (likely a meeting)
      const hasAttendees = event.attendees && event.attendees.length > 0;
      if (!hasAttendees) continue;

      // Check if it has a conference link
      if (!event.conferenceData || !event.conferenceData.url) {
        issues.push({
          type: 'missing_meeting_link',
          severity: 'medium',
          event,
          description: `"${event.title}" has ${event.attendees!.length} attendees but no meeting link`,
          suggestedFix: 'Add a Zoom, Meet, or Teams link',
          autoFixable: true, // Could auto-generate Google Meet link
        });
      }
    }

    return issues;
  }

  /**
   * Check for events missing descriptions
   */
  private checkMissingDescriptions(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    for (const event of events) {
      if (event.status === 'cancelled') continue;

      const hasAttendees = event.attendees && event.attendees.length > 0;
      if (!hasAttendees) continue;

      // Check if description is missing or very short
      if (!event.description || event.description.trim().length < 10) {
        issues.push({
          type: 'missing_description',
          severity: 'low',
          event,
          description: `"${event.title}" lacks an agenda or description`,
          suggestedFix: 'Add meeting agenda or context',
          autoFixable: false,
        });
      }
    }

    return issues;
  }

  /**
   * Check for double-booked time slots
   */
  private checkDoubleBookings(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    // Filter out cancelled and tentative events
    const confirmedEvents = events.filter(
      (e) => e.status === 'confirmed' || !e.status
    );

    for (let i = 0; i < confirmedEvents.length; i++) {
      for (let j = i + 1; j < confirmedEvents.length; j++) {
        const event1 = confirmedEvents[i];
        const event2 = confirmedEvents[j];

        if (this.eventsOverlap(event1, event2)) {
          issues.push({
            type: 'double_booked',
            severity: 'critical',
            events: [event1, event2],
            description: `Double-booked: "${event1.title}" and "${event2.title}" overlap`,
            suggestedFix: 'Reschedule one of the events',
            autoFixable: false,
          });
        }
      }
    }

    return issues;
  }

  /**
   * Check for back-to-back meetings without buffers
   */
  private checkBackToBack(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    // Sort events by start time
    const sorted = events
      .filter((e) => e.status !== 'cancelled')
      .sort((a, b) => a.start.getTime() - b.start.getTime());

    for (let i = 0; i < sorted.length - 1; i++) {
      const current = sorted[i];
      const next = sorted[i + 1];

      const gap = next.start.getTime() - current.end.getTime();
      const gapMinutes = gap / (1000 * 60);

      // If gap is less than 5 minutes, it's back-to-back
      if (gapMinutes < 5 && gapMinutes >= 0) {
        issues.push({
          type: 'no_buffer',
          severity: 'medium',
          events: [current, next],
          description: `No buffer between "${current.title}" and "${next.title}"`,
          suggestedFix: 'Add 5-10 minute buffer between meetings',
          autoFixable: true, // Could auto-shorten meetings
        });
      }
    }

    return issues;
  }

  /**
   * Check for calendar fragmentation (many small gaps)
   */
  private checkFragmentation(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    // Group events by day
    const eventsByDay = this.groupEventsByDay(events);

    for (const [dayStr, dayEvents] of Object.entries(eventsByDay)) {
      if (dayEvents.length < 3) continue; // Not enough meetings to fragment

      // Count gaps smaller than 30 minutes
      const sorted = dayEvents.sort(
        (a, b) => a.start.getTime() - b.start.getTime()
      );

      let shortGapCount = 0;
      for (let i = 0; i < sorted.length - 1; i++) {
        const gap =
          (sorted[i + 1].start.getTime() - sorted[i].end.getTime()) /
          (1000 * 60);
        if (gap > 0 && gap < 30) {
          shortGapCount++;
        }
      }

      if (shortGapCount >= 3) {
        issues.push({
          type: 'fragmented_day',
          severity: 'medium',
          events: dayEvents,
          description: `${dayStr} has ${shortGapCount} short gaps between meetings`,
          suggestedFix: 'Consider consolidating meetings into blocks',
          autoFixable: false,
        });
      }
    }

    return issues;
  }

  /**
   * Check for too many meetings in a day
   */
  private checkMeetingOverload(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    const eventsByDay = this.groupEventsByDay(events);

    for (const [dayStr, dayEvents] of Object.entries(eventsByDay)) {
      const meetingCount = dayEvents.length;
      const totalHours =
        dayEvents.reduce(
          (sum, e) => sum + (e.end.getTime() - e.start.getTime()),
          0
        ) /
        (1000 * 60 * 60);

      if (meetingCount > 8 || totalHours > 6) {
        issues.push({
          type: 'too_many_meetings',
          severity: 'high',
          events: dayEvents,
          description: `${dayStr}: ${meetingCount} meetings (${totalHours.toFixed(1)} hours) - potential burnout risk`,
          suggestedFix: 'Block focus time or decline optional meetings',
          autoFixable: false,
        });
      }
    }

    return issues;
  }

  /**
   * Check for orphaned tentative events
   */
  private checkOrphanedTentative(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    const now = new Date();

    for (const event of events) {
      if (event.status === 'tentative') {
        // If event is in the past, it's orphaned
        if (event.start < now) {
          issues.push({
            type: 'orphaned_tentative',
            severity: 'low',
            event,
            description: `"${event.title}" is past and still tentative`,
            suggestedFix: 'Delete or update status',
            autoFixable: true,
          });
        }
      }
    }

    return issues;
  }

  /**
   * Check for meetings missing attendees (1-on-1 with yourself)
   */
  private checkMissingAttendees(events: CalendarEvent[]): HygieneIssue[] {
    const issues: HygieneIssue[] = [];

    for (const event of events) {
      if (event.status === 'cancelled') continue;

      // Check if title suggests it's a meeting but has no attendees
      const titleLower = event.title.toLowerCase();
      const meetingKeywords = [
        'meeting',
        'call',
        'sync',
        'chat',
        '1:1',
        'standup',
        'review',
      ];
      const looksLikeMeeting = meetingKeywords.some((kw) =>
        titleLower.includes(kw)
      );

      if (looksLikeMeeting && (!event.attendees || event.attendees.length === 0)) {
        issues.push({
          type: 'missing_attendees',
          severity: 'low',
          event,
          description: `"${event.title}" appears to be a meeting but has no attendees`,
          suggestedFix: 'Add attendees or update title',
          autoFixable: false,
        });
      }
    }

    return issues;
  }

  /**
   * Calculate calendar metrics
   */
  private calculateMetrics(
    events: CalendarEvent[],
    start: Date,
    end: Date
  ): CalendarMetrics {
    const confirmedEvents = events.filter(
      (e) => e.status !== 'cancelled' && e.status !== 'tentative'
    );

    const totalMeetings = confirmedEvents.length;

    const totalMillis = confirmedEvents.reduce(
      (sum, e) => sum + (e.end.getTime() - e.start.getTime()),
      0
    );
    const totalHours = totalMillis / (1000 * 60 * 60);

    const averageMeetingDuration =
      totalMeetings > 0 ? totalHours / totalMeetings : 0;

    const longestMeetingHours = Math.max(
      0,
      ...confirmedEvents.map(
        (e) => (e.end.getTime() - e.start.getTime()) / (1000 * 60 * 60)
      )
    );

    // Count back-to-back meetings
    const sorted = confirmedEvents.sort(
      (a, b) => a.start.getTime() - b.start.getTime()
    );
    let backToBackCount = 0;
    for (let i = 0; i < sorted.length - 1; i++) {
      const gap =
        (sorted[i + 1].start.getTime() - sorted[i].end.getTime()) /
        (1000 * 60);
      if (gap < 5 && gap >= 0) backToBackCount++;
    }

    // Calculate fragmentation score (0-100, higher is better)
    const fragmentationScore = this.calculateFragmentationScore(sorted);

    // Meeting density
    const days = (end.getTime() - start.getTime()) / (1000 * 60 * 60 * 24);
    const meetingDensity = totalMeetings / days;

    // Focus time (blocks >= 2 hours without meetings)
    const focusTimeHours = this.calculateFocusTime(sorted, start, end);

    // Double-booked slots
    let doubleBookedSlots = 0;
    for (let i = 0; i < confirmedEvents.length; i++) {
      for (let j = i + 1; j < confirmedEvents.length; j++) {
        if (this.eventsOverlap(confirmedEvents[i], confirmedEvents[j])) {
          doubleBookedSlots++;
        }
      }
    }

    return {
      totalMeetings,
      totalHours: Math.round(totalHours * 10) / 10,
      averageMeetingDuration: Math.round(averageMeetingDuration * 10) / 10,
      longestMeetingHours: Math.round(longestMeetingHours * 10) / 10,
      backToBackCount,
      fragmentationScore,
      meetingDensity: Math.round(meetingDensity * 10) / 10,
      focusTimeHours: Math.round(focusTimeHours * 10) / 10,
      doubleBookedSlots,
    };
  }

  /**
   * Generate recommendations based on issues and metrics
   */
  private generateRecommendations(
    issues: HygieneIssue[],
    metrics: CalendarMetrics
  ): SuggestedAction[] {
    const recommendations: SuggestedAction[] = [];

    // If too many back-to-back meetings
    if (metrics.backToBackCount > 3) {
      recommendations.push({
        id: 'reduce-back-to-back',
        type: 'calendar',
        title: 'Add Buffer Time',
        description: `You have ${metrics.backToBackCount} back-to-back meetings. Consider adding 5-10 minute buffers.`,
        priority: 'high',
        estimatedMinutes: 10,
        rationale: 'Buffers reduce stress and allow for transitions',
        actions: [],
      });
    }

    // If low focus time
    if (metrics.focusTimeHours < 5) {
      recommendations.push({
        id: 'block-focus-time',
        type: 'calendar',
        title: 'Block Focus Time',
        description: `Only ${metrics.focusTimeHours} hours of focus time this week. Block 2-hour chunks for deep work.`,
        priority: 'high',
        estimatedMinutes: 5,
        rationale: 'Deep work requires uninterrupted time blocks',
        actions: [],
      });
    }

    // If double-booked
    if (metrics.doubleBookedSlots > 0) {
      recommendations.push({
        id: 'resolve-double-booking',
        type: 'calendar',
        title: 'Resolve Double-Bookings',
        description: `${metrics.doubleBookedSlots} conflicting time slots need resolution.`,
        priority: 'urgent',
        estimatedMinutes: 15,
        rationale: 'Cannot attend overlapping meetings',
        actions: [],
      });
    }

    return recommendations;
  }

  /**
   * Calculate overall calendar health score (0-100)
   */
  private calculateHealthScore(
    issues: HygieneIssue[],
    metrics: CalendarMetrics
  ): number {
    let score = 100;

    // Deduct points for issues
    for (const issue of issues) {
      switch (issue.severity) {
        case 'critical':
          score -= 10;
          break;
        case 'high':
          score -= 5;
          break;
        case 'medium':
          score -= 2;
          break;
        case 'low':
          score -= 1;
          break;
      }
    }

    // Deduct for poor metrics
    if (metrics.backToBackCount > 5) score -= 10;
    if (metrics.fragmentationScore < 50) score -= 10;
    if (metrics.focusTimeHours < 5) score -= 10;
    if (metrics.meetingDensity > 5) score -= 5;

    return Math.max(0, Math.min(100, score));
  }

  /**
   * Helper: Group events by day
   */
  private groupEventsByDay(
    events: CalendarEvent[]
  ): Record<string, CalendarEvent[]> {
    const byDay: Record<string, CalendarEvent[]> = {};

    for (const event of events) {
      if (event.status === 'cancelled') continue;

      const dayStr = event.start.toLocaleDateString();
      if (!byDay[dayStr]) {
        byDay[dayStr] = [];
      }
      byDay[dayStr].push(event);
    }

    return byDay;
  }

  /**
   * Helper: Check if two events overlap
   */
  private eventsOverlap(event1: CalendarEvent, event2: CalendarEvent): boolean {
    return (
      event1.start < event2.end && event1.end > event2.start
    );
  }

  /**
   * Helper: Calculate fragmentation score
   */
  private calculateFragmentationScore(sorted: CalendarEvent[]): number {
    if (sorted.length < 2) return 100;

    let totalGapTime = 0;
    let shortGapCount = 0;

    for (let i = 0; i < sorted.length - 1; i++) {
      const gap = sorted[i + 1].start.getTime() - sorted[i].end.getTime();
      const gapMinutes = gap / (1000 * 60);

      totalGapTime += gap;
      if (gapMinutes > 0 && gapMinutes < 30) {
        shortGapCount++;
      }
    }

    // Penalize short gaps
    const shortGapPenalty = shortGapCount * 10;
    return Math.max(0, 100 - shortGapPenalty);
  }

  /**
   * Helper: Calculate focus time (blocks >= 2 hours)
   */
  private calculateFocusTime(
    sorted: CalendarEvent[],
    start: Date,
    end: Date
  ): number {
    if (sorted.length === 0) {
      // All time is focus time
      return (end.getTime() - start.getTime()) / (1000 * 60 * 60);
    }

    let focusHours = 0;
    const twoHours = 2 * 60 * 60 * 1000;

    // Check gap before first event
    const firstGap = sorted[0].start.getTime() - start.getTime();
    if (firstGap >= twoHours) {
      focusHours += firstGap / (1000 * 60 * 60);
    }

    // Check gaps between events
    for (let i = 0; i < sorted.length - 1; i++) {
      const gap = sorted[i + 1].start.getTime() - sorted[i].end.getTime();
      if (gap >= twoHours) {
        focusHours += gap / (1000 * 60 * 60);
      }
    }

    // Check gap after last event
    const lastGap = end.getTime() - sorted[sorted.length - 1].end.getTime();
    if (lastGap >= twoHours) {
      focusHours += lastGap / (1000 * 60 * 60);
    }

    return focusHours;
  }

  /**
   * Helper: Get start of week (Monday)
   */
  private getWeekStart(date: Date): Date {
    const d = new Date(date);
    const day = d.getDay();
    const diff = d.getDate() - day + (day === 0 ? -6 : 1); // Adjust for Sunday
    d.setDate(diff);
    d.setHours(0, 0, 0, 0);
    return d;
  }
}

// Singleton instance
export const calendarAuditor = new CalendarAuditor();

// Export the class for testing
export { CalendarAuditor };
