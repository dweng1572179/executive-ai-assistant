/**
 * Mock email data for testing
 */

import type { Email } from '../../electron-hud/src/renderer/services/types';

export const mockEmails: Email[] = [
  {
    id: '1',
    threadId: 't1',
    from: 'ceo@company.com',
    to: 'me@company.com',
    subject: 'Urgent: Board Meeting Tomorrow',
    snippet: 'We need to finalize the Q4 presentation before the board meeting...',
    body: 'We need to finalize the Q4 presentation before the board meeting tomorrow at 2pm. Please review the slides and send me your feedback.',
    timestamp: new Date('2025-10-28T14:00:00Z'),
    unread: true,
    labels: ['INBOX'],
    classification: {
      category: 'action_required',
      urgency: 'urgent',
      requires_response: true,
      rationale: 'CEO requesting urgent feedback for board meeting tomorrow',
    },
  },
  {
    id: '2',
    threadId: 't2',
    from: 'john@company.com',
    to: 'me@company.com',
    subject: 'Re: Project Update',
    snippet: 'Thanks for the update. Can we schedule a quick sync this week?',
    body: 'Thanks for the update. Can we schedule a quick sync this week to discuss the next steps?',
    timestamp: new Date('2025-10-28T10:30:00Z'),
    unread: true,
    labels: ['INBOX'],
    classification: {
      category: 'meeting_request',
      urgency: 'high',
      requires_response: true,
      rationale: 'Request for scheduling a meeting this week',
    },
  },
  {
    id: '3',
    threadId: 't3',
    from: 'sarah@company.com',
    to: 'me@company.com',
    subject: 'Budget Approval Needed',
    snippet: 'Please approve the budget for Q1 marketing campaigns...',
    body: 'Please approve the budget for Q1 marketing campaigns. The deadline is Friday.',
    timestamp: new Date('2025-10-27T16:45:00Z'),
    unread: true,
    labels: ['INBOX'],
    attachments: [
      {
        id: 'att1',
        filename: 'Q1_Budget.xlsx',
        mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        size: 45000,
      },
    ],
    classification: {
      category: 'action_required',
      urgency: 'high',
      requires_response: true,
      rationale: 'Budget approval needed before Friday deadline',
    },
  },
  {
    id: '4',
    threadId: 't4',
    from: 'newsletter@company.com',
    to: 'me@company.com',
    subject: 'FYI: Weekly Team Update',
    snippet: 'Here\'s what happened this week across the organization...',
    body: 'Here\'s what happened this week across the organization. Product shipped 3 new features, Sales hit their monthly target, and Engineering completed the infrastructure upgrade.',
    timestamp: new Date('2025-10-27T09:00:00Z'),
    unread: false,
    labels: ['INBOX'],
    classification: {
      category: 'fyi',
      urgency: 'low',
      requires_response: false,
      rationale: 'Informational weekly update, no action required',
    },
  },
  {
    id: '5',
    threadId: 't5',
    from: 'recruiting@company.com',
    to: 'me@company.com',
    subject: 'Interview Schedule for Next Week',
    snippet: 'You have 3 interviews scheduled for next week...',
    body: 'You have 3 interviews scheduled for next week: Monday 10am (Sarah), Wednesday 2pm (Mike), Friday 11am (Lisa). Please let me know if you need to reschedule any of these.',
    timestamp: new Date('2025-10-26T14:00:00Z'),
    unread: false,
    labels: ['INBOX'],
    classification: {
      category: 'fyi',
      urgency: 'medium',
      requires_response: false,
      rationale: 'Interview schedule confirmation, optional response',
    },
  },
];

export const mockEmail = mockEmails[0];
