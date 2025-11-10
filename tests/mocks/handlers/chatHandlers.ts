/**
 * MSW handlers for Chat API
 */

import { http, HttpResponse } from 'msw';

export const chatHandlers = [
  // POST /api/chat - Successful chat response with structured actions
  http.post('http://localhost:5001/api/chat', async ({ request }) => {
    const body = await request.json() as any;
    const message = body.message?.toLowerCase() || '';

    // Simulate different responses based on message content
    if (message.includes('email') && message.includes('@')) {
      // Email draft action
      const emailMatch = message.match(/([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/);
      const recipient = emailMatch ? emailMatch[1] : 'john@company.com';

      return HttpResponse.json({
        response: `I'll help you compose an email to ${recipient}.`,
        actions: [
          {
            type: 'draft_email',
            params: [recipient, 'Project Update'],
          },
        ],
        performance: {
          total_latency_ms: 850,
          sqlite_read_ms: 45,
          categorization_ms: 12,
          openai_latency_ms: 780,
          openai_tokens_sent: 150,
          openai_tokens_received: 80,
          emails_analyzed: 15,
          context_fallback_triggered: false,
        },
      });
    }

    if (message.includes('schedule') || message.includes('meeting')) {
      // Meeting scheduling action
      return HttpResponse.json({
        response: 'I\'ll schedule that meeting for you.',
        actions: [
          {
            type: 'schedule_meeting',
            params: [
              'Meeting with Team',
              'sarah@company.com',
              'tomorrow at 3pm',
              '1hr',
            ],
          },
        ],
        performance: {
          total_latency_ms: 920,
          sqlite_read_ms: 38,
          categorization_ms: 15,
          openai_latency_ms: 855,
          openai_tokens_sent: 200,
          openai_tokens_received: 95,
          emails_analyzed: 15,
          context_fallback_triggered: false,
        },
      });
    }

    // Default text-only response
    return HttpResponse.json({
      response: 'I understand. How can I help you with that?',
      actions: [],
      performance: {
        total_latency_ms: 650,
        sqlite_read_ms: 35,
        categorization_ms: 10,
        openai_latency_ms: 595,
        openai_tokens_sent: 120,
        openai_tokens_received: 60,
        emails_analyzed: 15,
        context_fallback_triggered: false,
      },
    });
  }),
];
