/**
 * Strategic Suggestions Generator
 *
 * Generates proactive, executive-level suggestions beyond just email replies
 * Types: Meeting scheduling, task bundling, follow-ups, calendar optimization
 */

import type { Email } from '../services/types';
import { classifyByPriority } from './emailPriority';

export type SuggestionType =
  | 'email-reply'
  | 'meeting-schedule'
  | 'task-bundle'
  | 'follow-up'
  | 'calendar-block'
  | 'strategic-action';

export interface StrategicSuggestion {
  id: string;
  type: SuggestionType;
  title: string;
  description: string;
  actionLabel: string;
  urgency: 'urgent' | 'high' | 'medium' | 'low';
  relatedEmails?: Email[];
  estimatedTime?: string;
  impact?: string;
}

/**
 * Generate strategic suggestions from email context
 */
export function generateStrategicSuggestions(emails: Email[]): StrategicSuggestion[] {
  const suggestions: StrategicSuggestion[] = [];

  // 1. High-priority email replies (top 2)
  const replyEmails = classifyByPriority(emails)
    .filter((e) => e.classification?.requires_response)
    .slice(0, 2);

  replyEmails.forEach((email, index) => {
    suggestions.push({
      id: `reply-${email.id}`,
      type: 'email-reply',
      title: `Reply to ${extractName(email.from)}`,
      description: email.subject || 'No subject',
      actionLabel: 'Draft Reply',
      urgency: email.urgencyBand === 'urgent' ? 'urgent' : 'high',
      relatedEmails: [email],
      estimatedTime: '3-5 min',
      impact: email.classification?.rationale,
    });
  });

  // 2. Task bundling - group similar emails
  const bundles = identifyTaskBundles(emails);
  bundles.forEach((bundle) => {
    suggestions.push({
      id: `bundle-${bundle.type}`,
      type: 'task-bundle',
      title: `Handle ${bundle.count} ${bundle.type} together`,
      description: `Batch process: ${bundle.description}`,
      actionLabel: 'Start Bundle',
      urgency: 'medium',
      relatedEmails: bundle.emails,
      estimatedTime: `${bundle.count * 2}-${bundle.count * 3} min`,
      impact: 'Save time with batch processing',
    });
  });

  // 3. Follow-up reminders - emails sent 3+ days ago with no response
  const followUps = identifyFollowUps(emails);
  followUps.forEach((followUp) => {
    suggestions.push({
      id: `followup-${followUp.id}`,
      type: 'follow-up',
      title: `Follow up with ${extractName(followUp.from)}`,
      description: `No response to "${followUp.subject}" (${followUp.daysAgo} days ago)`,
      actionLabel: 'Send Reminder',
      urgency: followUp.daysAgo > 5 ? 'high' : 'medium',
      relatedEmails: [followUp.email],
      estimatedTime: '2 min',
      impact: 'Keep projects moving forward',
    });
  });

  // 4. Meeting scheduling suggestions
  const meetingSuggestions = identifyMeetingNeeds(emails);
  meetingSuggestions.forEach((meeting) => {
    suggestions.push({
      id: `meeting-${meeting.emailId}`,
      type: 'meeting-schedule',
      title: meeting.title,
      description: meeting.description,
      actionLabel: 'Schedule Meeting',
      urgency: meeting.urgent ? 'high' : 'medium',
      estimatedTime: '5 min',
      impact: meeting.impact,
    });
  });

  // 5. Calendar optimization (mock - would integrate with real calendar)
  if (suggestions.length > 5) {
    suggestions.push({
      id: 'calendar-focus',
      type: 'calendar-block',
      title: 'Block focus time',
      description: 'High email load - protect 2 hours for deep work',
      actionLabel: 'Add to Calendar',
      urgency: 'medium',
      estimatedTime: '1 min',
      impact: 'Prevent context switching, maintain productivity',
    });
  }

  // Sort by urgency and return top 5
  return suggestions
    .sort((a, b) => {
      const urgencyOrder = { urgent: 0, high: 1, medium: 2, low: 3 };
      return urgencyOrder[a.urgency] - urgencyOrder[b.urgency];
    })
    .slice(0, 5);
}

/**
 * Identify task bundles (similar emails that can be handled together)
 */
function identifyTaskBundles(emails: Email[]): Array<{
  type: string;
  count: number;
  description: string;
  emails: Email[];
}> {
  const bundles: Array<{
    type: string;
    count: number;
    description: string;
    emails: Email[];
  }> = [];

  // Bundle approvals
  const approvals = emails.filter(
    (e) =>
      e.classification?.category === 'approval' ||
      e.subject?.toLowerCase().includes('approve') ||
      e.subject?.toLowerCase().includes('approval')
  );

  if (approvals.length >= 2) {
    bundles.push({
      type: 'approvals',
      count: approvals.length,
      description: approvals.map((e) => e.subject).slice(0, 2).join(', '),
      emails: approvals,
    });
  }

  // Bundle newsletters/updates
  const newsletters = emails.filter(
    (e) =>
      e.labels?.includes('CATEGORY_UPDATES') ||
      e.subject?.toLowerCase().includes('newsletter') ||
      e.subject?.toLowerCase().includes('digest')
  );

  if (newsletters.length >= 3) {
    bundles.push({
      type: 'newsletters',
      count: newsletters.length,
      description: 'Weekly updates and digests',
      emails: newsletters,
    });
  }

  return bundles;
}

/**
 * Identify emails that need follow-up
 */
function identifyFollowUps(emails: Email[]): Array<{
  email: Email;
  from: string;
  subject: string;
  id: string;
  daysAgo: number;
}> {
  const sentEmails = emails.filter((e) => e.labels?.includes('SENT'));
  const followUps: Array<{
    email: Email;
    from: string;
    subject: string;
    id: string;
    daysAgo: number;
  }> = [];

  sentEmails.forEach((email) => {
    if (!email.timestamp) return;

    const daysAgo = Math.floor(
      (Date.now() - new Date(email.timestamp).getTime()) / (1000 * 60 * 60 * 24)
    );

    if (daysAgo >= 3 && daysAgo <= 7) {
      // Check if there's a response in the thread
      const hasResponse = emails.some(
        (e) => e.threadId === email.threadId && e.id !== email.id && !e.labels?.includes('SENT')
      );

      if (!hasResponse) {
        followUps.push({
          email,
          from: email.to || 'recipient',
          subject: email.subject || 'No subject',
          id: email.id,
          daysAgo,
        });
      }
    }
  });

  return followUps.slice(0, 2); // Top 2 follow-ups
}

/**
 * Identify emails that suggest meeting needs
 */
function identifyMeetingNeeds(emails: Email[]): Array<{
  emailId: string;
  title: string;
  description: string;
  urgent: boolean;
  impact: string;
}> {
  const meetingKeywords = [
    'let\'s meet',
    'schedule',
    'discuss',
    'call',
    'sync',
    'catch up',
    'review together',
  ];

  const meetingEmails = emails.filter((e) => {
    const text = `${e.subject} ${e.body || e.snippet}`.toLowerCase();
    return meetingKeywords.some((keyword) => text.includes(keyword));
  });

  return meetingEmails.slice(0, 1).map((email) => ({
    emailId: email.id,
    title: `Schedule meeting: ${email.subject}`,
    description: `${extractName(email.from)} requested a discussion`,
    urgent: email.classification?.urgency === 'urgent',
    impact: 'Align on priorities and next steps',
  }));
}

/**
 * Extract name from email address
 */
function extractName(email: string): string {
  if (!email) return 'Unknown';

  // Extract from "Name <email@domain.com>" format
  const match = email.match(/^([^<]+)</);
  if (match) {
    return match[1].trim();
  }

  // Extract from email address
  const atIndex = email.indexOf('@');
  if (atIndex > 0) {
    return email.substring(0, atIndex).replace(/[._]/g, ' ');
  }

  return email;
}
