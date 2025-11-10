/**
 * Mock API response data
 */

export const mockChatResponse = {
  response: 'I\'ll help you with that. What would you like me to do?',
  actions: [],
  performance: {
    total_latency_ms: 750,
    sqlite_read_ms: 40,
    categorization_ms: 12,
    openai_latency_ms: 685,
    openai_tokens_sent: 150,
    openai_tokens_received: 75,
    emails_analyzed: 15,
    context_fallback_triggered: false,
  },
};

export const mockChatResponseWithDraftAction = {
  response: 'I\'ll compose an email to john@company.com about the project update.',
  actions: [
    {
      type: 'draft_email',
      params: ['john@company.com', 'Project Update'],
    },
  ],
  performance: {
    total_latency_ms: 850,
    sqlite_read_ms: 45,
    categorization_ms: 15,
    openai_latency_ms: 780,
    openai_tokens_sent: 180,
    openai_tokens_received: 90,
    emails_analyzed: 15,
    context_fallback_triggered: false,
  },
};

export const mockChatResponseWithMeetingAction = {
  response: 'I\'ll schedule a meeting with sarah@company.com for tomorrow at 3pm.',
  actions: [
    {
      type: 'schedule_meeting',
      params: ['Team Sync', 'sarah@company.com', '2025-10-30T15:00:00', '1hr'],
    },
  ],
  performance: {
    total_latency_ms: 920,
    sqlite_read_ms: 38,
    categorization_ms: 14,
    openai_latency_ms: 855,
    openai_tokens_sent: 200,
    openai_tokens_received: 95,
    emails_analyzed: 15,
    context_fallback_triggered: false,
  },
};

export const mockEmailSendResponse = {
  success: true,
  message: 'Email sent to john@company.com',
  message_id: 'msg_12345',
};

export const mockCalendarEventResponse = {
  success: true,
  event_id: 'evt_67890',
  title: 'Team Sync',
  start: '2025-10-30T15:00:00Z',
  end: '2025-10-30T16:00:00Z',
  attendees: ['sarah@company.com'],
  description: 'Weekly team sync meeting',
  meet_link: 'https://meet.google.com/abc-defg-hij',
  calendar_link: 'https://calendar.google.com/event?eid=12345',
};
