/**
 * MSW handlers for Calendar API
 */

import { http, HttpResponse } from 'msw';

export const calendarHandlers = [
  // POST /api/calendar/event - Create calendar event
  http.post('http://localhost:5001/api/calendar/event', async ({ request }) => {
    const body = await request.json() as any;

    // Validate required fields
    if (!body.title) {
      return HttpResponse.json(
        { error: 'Event title is required' },
        { status: 400 }
      );
    }

    if (!body.start || !body.end) {
      return HttpResponse.json(
        { error: 'Start and end times are required' },
        { status: 400 }
      );
    }

    // Validate datetime format
    const startDate = new Date(body.start);
    const endDate = new Date(body.end);

    if (isNaN(startDate.getTime()) || isNaN(endDate.getTime())) {
      return HttpResponse.json(
        { error: 'Invalid datetime format' },
        { status: 400 }
      );
    }

    if (startDate >= endDate) {
      return HttpResponse.json(
        { error: 'End time must be after start time' },
        { status: 400 }
      );
    }

    // Check if date is in the past
    if (startDate < new Date()) {
      return HttpResponse.json(
        { error: 'Cannot schedule events in the past' },
        { status: 400 }
      );
    }

    // Successful event creation
    const event = {
      success: true,
      event_id: 'evt_' + Date.now(),
      title: body.title,
      start: body.start,
      end: body.end,
      attendees: body.attendees || [],
      description: body.description || '',
      meet_link: body.add_meet_link ? `https://meet.google.com/abc-defg-hij` : null,
      calendar_link: `https://calendar.google.com/event?eid=${Date.now()}`,
    };

    return HttpResponse.json(event);
  }),
];
