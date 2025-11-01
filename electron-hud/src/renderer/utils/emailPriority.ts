/**
 * Shared email priority classification logic
 * Used by both PriorityQueue and NotificationSidebar to ensure consistency
 */

import type { Email } from '../services/types';

export type UrgencyBand = 'urgent' | 'time-sensitive' | 'approvals';

export interface PriorityEmail extends Email {
  urgencyBand: UrgencyBand;
  urgencyScore: number;
  actionSuggestion?: string;
  deadline?: Date;
}

/**
 * Classify emails into urgency bands
 */
export function classifyByPriority(emails: Email[]): PriorityEmail[] {
  return emails
    .map((email): PriorityEmail => {
      const urgencyScore = calculateUrgencyScore(email);
      const urgencyBand = determineUrgencyBand(urgencyScore, email);

      return {
        ...email,
        urgencyScore,
        urgencyBand,
        actionSuggestion: generateActionSuggestion(email),
        deadline: extractDeadline(email),
      };
    })
    .filter((e) => e.urgencyScore > 30) // Only show priority items
    .sort((a, b) => b.urgencyScore - a.urgencyScore);
}

/**
 * Calculate urgency score for an email (0-100)
 */
function calculateUrgencyScore(email: Email): number {
  let score = 0;

  // Classification urgency
  if (email.classification?.urgency === 'urgent') score += 50;
  else if (email.classification?.urgency === 'high') score += 30;
  else if (email.classification?.urgency === 'medium') score += 10;

  // Requires response
  if (email.classification?.requires_response) score += 20;

  // Keywords
  const urgentKeywords = ['asap', 'urgent', 'deadline', 'today', 'now', 'immediately'];
  if (urgentKeywords.some((kw) => email.subject.toLowerCase().includes(kw))) {
    score += 25;
  }

  // Time-based
  if (email.timestamp) {
    const hoursSince = (Date.now() - new Date(email.timestamp).getTime()) / (1000 * 60 * 60);
    if (hoursSince < 2) score += 15;
    else if (hoursSince > 24) score -= 10;
  }

  return Math.min(100, Math.max(0, score));
}

/**
 * Determine urgency band based on score and classification
 */
function determineUrgencyBand(score: number, email: Email): UrgencyBand {
  if (score >= 70) return 'urgent';
  if (email.classification?.category === 'action_required') return 'approvals';
  if (score >= 40) return 'time-sensitive';
  return 'approvals';
}

/**
 * Generate action suggestion for an email
 */
function generateActionSuggestion(email: Email): string | undefined {
  if (email.classification?.category === 'meeting_request') {
    return 'RSVP needed';
  }
  if (email.classification?.requires_response) {
    return 'Response needed';
  }
  return undefined;
}

/**
 * Extract deadline from email content
 */
function extractDeadline(email: Email): Date | undefined {
  // Simple heuristic - in production, use NLP
  const patterns = [/today/i, /tomorrow/i, /this week/i];
  for (const pattern of patterns) {
    if (pattern.test(email.subject) || pattern.test(email.snippet || '')) {
      return new Date(Date.now() + 24 * 60 * 60 * 1000); // Tomorrow
    }
  }
  return undefined;
}
