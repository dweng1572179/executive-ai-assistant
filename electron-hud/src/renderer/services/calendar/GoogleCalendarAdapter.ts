/**
 * Google Calendar API Adapter
 *
 * Implements CalendarAdapter interface for Google Calendar using Google Calendar API v3.
 * Handles fetching, creating, updating, and deleting calendar events.
 */

import type {
  Calendar,
  CalendarAdapter,
  CalendarEvent,
  DateRange,
  EventDraft,
  TimeSlot,
  Attendee,
  ConferenceData,
  Reminder,
} from '../types';
import { oauthManager } from '../auth/OAuthManager';
import { tokenStorage } from '../auth/TokenStorage';
import { policyService } from '../policy/PolicyService';
import { featureFlagsService } from '../config/FeatureFlagsService';

const CALENDAR_API_BASE = 'https://www.googleapis.com/calendar/v3';

class GoogleCalendarAdapter implements CalendarAdapter {
  name = 'Google Calendar';
  private accountId: string | null = null;
  private primaryCalendarId: string = 'primary';

  /**
   * Connect to Google Calendar (ensure account is authenticated)
   */
  async connect(): Promise<boolean> {
    try {
      // Get default Google account
      const account = await tokenStorage.getDefaultAccount('google');

      if (!account) {
        console.log(
          '[GoogleCalendarAdapter] No Google account found, starting OAuth flow...'
        );

        // Check if in demo mode
        if (featureFlagsService.isEnabled('demo_mode')) {
          console.log('[GoogleCalendarAdapter] Demo mode enabled, using mock data');
          return false;
        }

        // Start OAuth flow
        const newAccount = await oauthManager.startAuthFlow('google', [
          'calendar.read',
          'calendar.write',
        ]);

        if (!newAccount) {
          console.error('[GoogleCalendarAdapter] OAuth flow cancelled or failed');
          return false;
        }

        this.accountId = newAccount.id;
      } else {
        this.accountId = account.id;
      }

      console.log('[GoogleCalendarAdapter] Connected to Google Calendar');
      return true;
    } catch (error) {
      console.error('[GoogleCalendarAdapter] Connection error:', error);
      return false;
    }
  }

  /**
   * Fetch calendar events within a date range
   */
  async fetchEvents(
    range: DateRange,
    calendarId: string = 'primary'
  ): Promise<CalendarEvent[]> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    // Build query parameters
    const params = new URLSearchParams({
      timeMin: range.start.toISOString(),
      timeMax: range.end.toISOString(),
      singleEvents: 'true',
      orderBy: 'startTime',
      maxResults: '250',
    });

    const url = `${CALENDAR_API_BASE}/calendars/${encodeURIComponent(
      calendarId
    )}/events?${params.toString()}`;

    const response = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to fetch events: ${response.statusText}`);
    }

    const data = await response.json();
    const events: CalendarEvent[] = (data.items || []).map((item: any) =>
      this.parseGoogleEvent(item)
    );

    return events;
  }

  /**
   * Create a new calendar event
   */
  async createEvent(event: EventDraft): Promise<CalendarEvent> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    // Request consent before creating event
    const consent = await policyService.requestConfirmation({
      type: 'create_calendar_event',
      category: 'calendar',
      targets: event.attendees?.map((a) => a.email) || [],
      description: `Create calendar event: "${event.title}" on ${event.start.toLocaleString()}`,
      metadata: { event },
    });

    if (!consent) {
      console.log('[GoogleCalendarAdapter] Create event cancelled by user');
      throw new Error('Event creation cancelled by user');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    const calendarId = event.calendarId || 'primary';
    const url = `${CALENDAR_API_BASE}/calendars/${encodeURIComponent(
      calendarId
    )}/events`;

    // Build event body
    const eventBody = this.buildEventBody(event);

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(eventBody),
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Failed to create event: ${response.statusText} - ${errorText}`);
    }

    const data = await response.json();
    console.log('[GoogleCalendarAdapter] Event created:', data.id);

    return this.parseGoogleEvent(data);
  }

  /**
   * Update an existing calendar event
   */
  async updateEvent(
    eventId: string,
    changes: Partial<EventDraft>
  ): Promise<CalendarEvent> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    // Get the current event first
    const currentEvent = await this.getEvent(eventId);
    if (!currentEvent) {
      throw new Error(`Event ${eventId} not found`);
    }

    const calendarId = currentEvent.calendarId || 'primary';
    const url = `${CALENDAR_API_BASE}/calendars/${encodeURIComponent(
      calendarId
    )}/events/${eventId}`;

    // Merge changes with current event
    const updatedEvent: EventDraft = {
      title: changes.title ?? currentEvent.title,
      description: changes.description ?? currentEvent.description,
      location: changes.location ?? currentEvent.location,
      start: changes.start ?? currentEvent.start,
      end: changes.end ?? currentEvent.end,
      attendees: changes.attendees ?? currentEvent.attendees,
      conferenceData: changes.conferenceData ?? currentEvent.conferenceData,
      reminders: changes.reminders ?? currentEvent.reminders,
    };

    const eventBody = this.buildEventBody(updatedEvent);

    const response = await fetch(url, {
      method: 'PATCH',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(eventBody),
    });

    if (!response.ok) {
      throw new Error(`Failed to update event: ${response.statusText}`);
    }

    const data = await response.json();
    console.log('[GoogleCalendarAdapter] Event updated:', data.id);

    return this.parseGoogleEvent(data);
  }

  /**
   * Delete a calendar event
   */
  async deleteEvent(eventId: string): Promise<void> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    // Request consent before deleting
    const consent = await policyService.requestConfirmation({
      type: 'delete_calendar_event',
      category: 'calendar',
      targets: [eventId],
      description: `Delete calendar event ${eventId}`,
    });

    if (!consent) {
      console.log('[GoogleCalendarAdapter] Delete event cancelled by user');
      return;
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    // Get event to find its calendarId
    const event = await this.getEvent(eventId);
    if (!event) {
      throw new Error(`Event ${eventId} not found`);
    }

    const calendarId = event.calendarId || 'primary';
    const url = `${CALENDAR_API_BASE}/calendars/${encodeURIComponent(
      calendarId
    )}/events/${eventId}`;

    const response = await fetch(url, {
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to delete event: ${response.statusText}`);
    }

    console.log('[GoogleCalendarAdapter] Event deleted:', eventId);
  }

  /**
   * Check for conflicts with a proposed time slot
   */
  async checkConflicts(proposedTime: TimeSlot): Promise<CalendarEvent[]> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    // Fetch events in the proposed time range
    const events = await this.fetchEvents({
      start: proposedTime.start,
      end: proposedTime.end,
    });

    // Filter for actual conflicts
    const conflicts = events.filter((event) => {
      // Skip cancelled events
      if (event.status === 'cancelled') return false;

      // Check for overlap
      const eventStart = event.start.getTime();
      const eventEnd = event.end.getTime();
      const proposedStart = proposedTime.start.getTime();
      const proposedEnd = proposedTime.end.getTime();

      // Events overlap if:
      // 1. Event starts during proposed time
      // 2. Event ends during proposed time
      // 3. Event completely encompasses proposed time
      return (
        (eventStart >= proposedStart && eventStart < proposedEnd) ||
        (eventEnd > proposedStart && eventEnd <= proposedEnd) ||
        (eventStart <= proposedStart && eventEnd >= proposedEnd)
      );
    });

    return conflicts;
  }

  /**
   * List all calendars
   */
  async listCalendars(): Promise<Calendar[]> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    const url = `${CALENDAR_API_BASE}/users/me/calendarList`;

    const response = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to list calendars: ${response.statusText}`);
    }

    const data = await response.json();
    const calendars: Calendar[] = (data.items || []).map((item: any) => ({
      id: item.id,
      name: item.summary,
      description: item.description,
      primary: item.primary || false,
      accessRole: item.accessRole,
      backgroundColor: item.backgroundColor,
    }));

    return calendars;
  }

  /**
   * Get a single event by ID
   */
  private async getEvent(eventId: string): Promise<CalendarEvent | null> {
    if (!this.accountId) {
      throw new Error('Not connected to Google Calendar');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    // Try primary calendar first
    try {
      const url = `${CALENDAR_API_BASE}/calendars/primary/events/${eventId}`;

      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.ok) {
        const data = await response.json();
        return this.parseGoogleEvent(data);
      }
    } catch (error) {
      console.error('[GoogleCalendarAdapter] Error fetching event:', error);
    }

    return null;
  }

  /**
   * Parse Google Calendar API event to our CalendarEvent type
   */
  private parseGoogleEvent(event: any): CalendarEvent {
    // Handle all-day events vs timed events
    const start = event.start.dateTime
      ? new Date(event.start.dateTime)
      : new Date(event.start.date);
    const end = event.end.dateTime
      ? new Date(event.end.dateTime)
      : new Date(event.end.date);

    // Parse attendees
    const attendees: Attendee[] | undefined = event.attendees?.map(
      (attendee: any) => ({
        email: attendee.email,
        name: attendee.displayName,
        responseStatus: attendee.responseStatus,
        organizer: attendee.organizer || false,
        optional: attendee.optional || false,
      })
    );

    // Parse conference data
    let conferenceData: ConferenceData | undefined;
    if (event.conferenceData?.entryPoints?.[0]) {
      const entryPoint = event.conferenceData.entryPoints[0];
      let type: ConferenceData['type'] = 'other';

      if (entryPoint.uri?.includes('zoom.us')) type = 'zoom';
      else if (entryPoint.uri?.includes('meet.google.com')) type = 'meet';
      else if (entryPoint.uri?.includes('teams.microsoft.com')) type = 'teams';

      conferenceData = {
        type,
        url: entryPoint.uri,
        id: event.conferenceData.conferenceId,
      };
    }

    // Parse reminders
    let reminders: Reminder[] | undefined;
    if (event.reminders?.overrides) {
      reminders = event.reminders.overrides.map((reminder: any) => ({
        method: reminder.method,
        minutesBefore: reminder.minutes,
      }));
    }

    return {
      id: event.id,
      calendarId: event.organizer?.email || 'primary',
      title: event.summary || '(No title)',
      description: event.description,
      location: event.location,
      start,
      end,
      attendees,
      organizer: event.organizer
        ? {
            email: event.organizer.email,
            name: event.organizer.displayName,
          }
        : undefined,
      status: event.status,
      recurringEventId: event.recurringEventId,
      conferenceData,
      reminders,
    };
  }

  /**
   * Build Google Calendar API event body from EventDraft
   */
  private buildEventBody(event: EventDraft): any {
    const body: any = {
      summary: event.title,
      description: event.description,
      location: event.location,
      start: {
        dateTime: event.start.toISOString(),
        timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      },
      end: {
        dateTime: event.end.toISOString(),
        timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      },
    };

    // Add attendees if provided
    if (event.attendees && event.attendees.length > 0) {
      body.attendees = event.attendees.map((attendee) => ({
        email: attendee.email,
        displayName: attendee.name,
        optional: attendee.optional,
      }));
    }

    // Add conference data if provided
    if (event.conferenceData) {
      body.conferenceData = {
        createRequest: {
          requestId: `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
          conferenceSolutionKey: {
            type: event.conferenceData.type === 'meet' ? 'hangoutsMeet' : 'eventHangout',
          },
        },
      };
    }

    // Add reminders if provided
    if (event.reminders && event.reminders.length > 0) {
      body.reminders = {
        useDefault: false,
        overrides: event.reminders.map((reminder) => ({
          method: reminder.method,
          minutes: reminder.minutesBefore,
        })),
      };
    }

    return body;
  }
}

// Singleton instance
export const googleCalendarAdapter = new GoogleCalendarAdapter();

// Export the class for testing
export { GoogleCalendarAdapter };
