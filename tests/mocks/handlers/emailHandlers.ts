/**
 * MSW handlers for Email API
 */

import { http, HttpResponse } from 'msw';

export const emailHandlers = [
  // POST /api/email/send - Send email
  http.post('http://localhost:5001/api/email/send', async ({ request }) => {
    const body = await request.json() as any;

    // Validate required fields
    if (!body.to) {
      return HttpResponse.json(
        { error: 'Recipient email is required' },
        { status: 400 }
      );
    }

    if (!body.subject || !body.body) {
      return HttpResponse.json(
        { error: 'Subject and body are required' },
        { status: 400 }
      );
    }

    // Validate email format
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(body.to)) {
      return HttpResponse.json(
        { error: 'Invalid email address format' },
        { status: 400 }
      );
    }

    // Successful send
    return HttpResponse.json({
      success: true,
      message: `Email sent to ${body.to}`,
      message_id: 'msg_' + Date.now(),
    });
  }),
];
