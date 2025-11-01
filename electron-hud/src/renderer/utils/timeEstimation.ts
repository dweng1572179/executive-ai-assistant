/**
 * Time Estimation Utilities
 *
 * Estimates how long it will take to handle different types of emails
 * Critical for executive decision-making and prioritization
 */

import type { Email } from '../services/types';

export interface TimeEstimate {
  minutes: number;
  label: string; // e.g., "2-5 min", "10-15 min"
  confidence: 'high' | 'medium' | 'low';
}

/**
 * Estimate time required to handle an email
 */
export function estimateHandlingTime(email: Email): TimeEstimate {
  const classification = email.classification;

  // If we have explicit classification, use it
  if (classification) {
    // Approvals are quick
    if (classification.urgency === 'approval' || classification.category === 'approval') {
      return {
        minutes: 5,
        label: '~5 min',
        confidence: 'high',
      };
    }

    // Quick responses
    if (classification.requires_response && classification.urgency === 'urgent') {
      // Check body length for complexity
      const bodyLength = email.body?.length || email.snippet?.length || 0;

      if (bodyLength < 500) {
        return {
          minutes: 3,
          label: '2-5 min',
          confidence: 'high',
        };
      } else if (bodyLength < 2000) {
        return {
          minutes: 10,
          label: '10-15 min',
          confidence: 'medium',
        };
      } else {
        return {
          minutes: 20,
          label: '20-30 min',
          confidence: 'medium',
        };
      }
    }

    // Time-sensitive but not urgent
    if (classification.urgency === 'high') {
      return {
        minutes: 15,
        label: '15-20 min',
        confidence: 'medium',
      };
    }
  }

  // Fallback: estimate based on email characteristics
  const subjectLength = email.subject?.length || 0;
  const bodyLength = email.body?.length || email.snippet?.length || 0;

  // Short email = quick response
  if (bodyLength < 300 && subjectLength < 50) {
    return {
      minutes: 3,
      label: '2-5 min',
      confidence: 'low',
    };
  }

  // Medium email = moderate time
  if (bodyLength < 1000) {
    return {
      minutes: 10,
      label: '10-15 min',
      confidence: 'low',
    };
  }

  // Long email = more time
  return {
    minutes: 20,
    label: '20-30 min',
    confidence: 'low',
  };
}

/**
 * Calculate total time for a batch of emails
 */
export function estimateBatchTime(emails: Email[]): TimeEstimate {
  const estimates = emails.map(estimateHandlingTime);
  const totalMinutes = estimates.reduce((sum, est) => sum + est.minutes, 0);

  // Determine label
  let label: string;
  if (totalMinutes < 60) {
    label = `~${totalMinutes} min`;
  } else {
    const hours = Math.floor(totalMinutes / 60);
    const mins = totalMinutes % 60;
    label = mins > 0 ? `${hours}h ${mins}m` : `${hours}h`;
  }

  // Confidence is average of all
  const hasLowConfidence = estimates.some((e) => e.confidence === 'low');
  const confidence = hasLowConfidence ? 'low' : 'medium';

  return {
    minutes: totalMinutes,
    label,
    confidence,
  };
}

/**
 * Format minutes into human-readable string
 */
export function formatMinutes(minutes: number): string {
  if (minutes < 60) {
    return `${minutes} min`;
  }

  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;

  if (mins === 0) {
    return `${hours}h`;
  }

  return `${hours}h ${mins}m`;
}
