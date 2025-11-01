/**
 * Impact Scoring Utilities
 *
 * Determines business impact of emails for executive decision-making
 * Scores based on: sender importance, topic, urgency, dependencies
 */

import type { Email } from '../services/types';

export type ImpactLevel = 'critical' | 'high' | 'medium' | 'low';

export interface ImpactScore {
  level: ImpactLevel;
  score: number; // 0-100
  label: string;
  reasons: string[];
  color: string; // for UI display
}

// VIP senders (configure based on organization)
const VIP_DOMAINS = ['ceo', 'board', 'founder', 'partner', 'investor'];
const VIP_KEYWORDS = ['executive', 'director', 'vp', 'chief', 'head of'];

// High-impact keywords
const CRITICAL_KEYWORDS = [
  'urgent', 'asap', 'critical', 'emergency', 'immediately',
  'deadline', 'blocker', 'blocking', 'escalation',
];

const HIGH_IMPACT_KEYWORDS = [
  'revenue', 'budget', 'quarter', 'q1', 'q2', 'q3', 'q4',
  'strategic', 'roadmap', 'planning', 'acquisition', 'partnership',
  'customer', 'client', 'deal', 'contract', 'legal',
];

const MEDIUM_IMPACT_KEYWORDS = [
  'meeting', 'schedule', 'approval', 'review', 'feedback',
  'update', 'status', 'report', 'question',
];

/**
 * Calculate impact score for an email
 */
export function calculateImpactScore(email: Email): ImpactScore {
  let score = 0;
  const reasons: string[] = [];

  // 1. Sender importance (0-40 points)
  const senderScore = scoreSender(email.from);
  score += senderScore.score;
  if (senderScore.reason) reasons.push(senderScore.reason);

  // 2. Content importance (0-30 points)
  const contentScore = scoreContent(email.subject, email.body || email.snippet);
  score += contentScore.score;
  if (contentScore.reason) reasons.push(contentScore.reason);

  // 3. Urgency multiplier (0-20 points)
  const urgencyScore = scoreUrgency(email);
  score += urgencyScore.score;
  if (urgencyScore.reason) reasons.push(urgencyScore.reason);

  // 4. Classification boost (0-10 points)
  if (email.classification) {
    if (email.classification.urgency === 'urgent') {
      score += 10;
      reasons.push('Classified as urgent by AI');
    } else if (email.classification.urgency === 'high') {
      score += 5;
    }
  }

  // Normalize to 0-100
  score = Math.min(100, score);

  // Determine level and label
  let level: ImpactLevel;
  let label: string;
  let color: string;

  if (score >= 80) {
    level = 'critical';
    label = 'CRITICAL IMPACT';
    color = 'bg-red-600 text-white';
  } else if (score >= 60) {
    level = 'high';
    label = 'High Impact';
    color = 'bg-orange-500 text-white';
  } else if (score >= 40) {
    level = 'medium';
    label = 'Medium Impact';
    color = 'bg-yellow-500 text-white';
  } else {
    level = 'low';
    label = 'Low Impact';
    color = 'bg-gray-400 text-white';
  }

  return {
    level,
    score,
    label,
    reasons,
    color,
  };
}

/**
 * Score sender importance
 */
function scoreSender(from: string): { score: number; reason?: string } {
  const lowerFrom = from.toLowerCase();

  // Check for VIP domains
  for (const vip of VIP_DOMAINS) {
    if (lowerFrom.includes(vip)) {
      return { score: 40, reason: `VIP sender: ${vip}` };
    }
  }

  // Check for VIP titles
  for (const keyword of VIP_KEYWORDS) {
    if (lowerFrom.includes(keyword)) {
      return { score: 30, reason: `Executive sender: ${keyword}` };
    }
  }

  // External domain (potential customer/partner)
  if (!lowerFrom.includes('@internal') && !lowerFrom.includes('@company')) {
    return { score: 15, reason: 'External sender' };
  }

  return { score: 10 };
}

/**
 * Score content importance
 */
function scoreContent(
  subject: string,
  body: string
): { score: number; reason?: string } {
  const combined = `${subject} ${body}`.toLowerCase();

  // Critical keywords
  for (const keyword of CRITICAL_KEYWORDS) {
    if (combined.includes(keyword)) {
      return { score: 30, reason: `Critical keyword: ${keyword}` };
    }
  }

  // High-impact keywords
  for (const keyword of HIGH_IMPACT_KEYWORDS) {
    if (combined.includes(keyword)) {
      return { score: 20, reason: `High-impact topic: ${keyword}` };
    }
  }

  // Medium-impact keywords
  for (const keyword of MEDIUM_IMPACT_KEYWORDS) {
    if (combined.includes(keyword)) {
      return { score: 10, reason: `Requires action: ${keyword}` };
    }
  }

  return { score: 5 };
}

/**
 * Score urgency
 */
function scoreUrgency(email: Email): { score: number; reason?: string } {
  // Check deadline
  if (email.deadline) {
    const hoursUntil = (email.deadline.getTime() - Date.now()) / (1000 * 60 * 60);

    if (hoursUntil < 0) {
      return { score: 20, reason: 'OVERDUE deadline' };
    } else if (hoursUntil < 3) {
      return { score: 15, reason: 'Due within 3 hours' };
    } else if (hoursUntil < 24) {
      return { score: 10, reason: 'Due within 24 hours' };
    } else {
      return { score: 5 };
    }
  }

  // Check unread status (fresher = slightly higher urgency)
  if (email.unread) {
    return { score: 5, reason: 'Unread' };
  }

  return { score: 0 };
}

/**
 * Get impact icon based on level
 */
export function getImpactIcon(level: ImpactLevel): string {
  switch (level) {
    case 'critical':
      return '🔥';
    case 'high':
      return '⚡';
    case 'medium':
      return '📊';
    case 'low':
      return '📧';
  }
}
