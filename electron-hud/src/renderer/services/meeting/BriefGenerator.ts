/**
 * Pre-Meeting Brief Generator
 *
 * Generates contextual briefs before meetings by pulling together:
 * - Calendar event details
 * - Previous interactions with attendees
 * - Related emails and threads
 * - CRM data about participants
 * - Company/deal information
 *
 * Part of Phase 3: Meeting Intelligence
 */

import type { CalendarEvent, Email, CRMContact } from '../types';
import { googleCalendarAdapter } from '../calendar/GoogleCalendarAdapter';
import { gmailAdapter } from '../email/GmailAdapter';
import { relationshipMemoryDB } from '../memory/RelationshipMemoryDB';

/**
 * Pre-meeting brief
 */
export interface MeetingBrief {
  event: CalendarEvent;
  generatedAt: Date;
  sections: BriefSection[];
}

/**
 * Section of the brief
 */
export interface BriefSection {
  type:
    | 'overview'
    | 'attendees'
    | 'context'
    | 'recent_interactions'
    | 'talking_points'
    | 'preparation';
  title: string;
  content: string | BriefItem[];
}

/**
 * Brief item (for lists)
 */
export interface BriefItem {
  label: string;
  value: string;
  priority?: 'high' | 'normal' | 'low';
}

class BriefGenerator {
  /**
   * Generate pre-meeting brief
   */
  async generateBrief(eventId: string): Promise<MeetingBrief> {
    console.log('[BriefGenerator] Generating brief for event:', eventId);

    // This would need getEvent() in GoogleCalendarAdapter
    // For now, create a mock structure
    const event = await this.getEvent(eventId);

    const sections: BriefSection[] = [];

    // Overview
    sections.push(await this.generateOverview(event));

    // Attendees
    if (event.attendees && event.attendees.length > 0) {
      sections.push(await this.generateAttendeesSection(event));
    }

    // Context
    sections.push(await this.generateContextSection(event));

    // Recent interactions
    sections.push(await this.generateRecentInteractionsSection(event));

    // Talking points
    sections.push(await this.generateTalkingPointsSection(event));

    // Preparation
    sections.push(await this.generatePreparationSection(event));

    return {
      event,
      generatedAt: new Date(),
      sections,
    };
  }

  /**
   * Get calendar event
   * TODO: Implement getEvent() in GoogleCalendarAdapter
   */
  private async getEvent(eventId: string): Promise<CalendarEvent> {
    // Mock event for now
    return {
      id: eventId,
      calendarId: 'primary',
      title: 'Team Sync',
      start: new Date(),
      end: new Date(Date.now() + 60 * 60 * 1000),
      attendees: [],
    };
  }

  /**
   * Generate overview section
   */
  private async generateOverview(event: CalendarEvent): Promise<BriefSection> {
    const duration = (event.end.getTime() - event.start.getTime()) / (1000 * 60);

    const items: BriefItem[] = [
      { label: 'Title', value: event.title },
      { label: 'Date', value: event.start.toLocaleDateString() },
      { label: 'Time', value: `${event.start.toLocaleTimeString()} - ${event.end.toLocaleTimeString()}` },
      { label: 'Duration', value: `${duration} minutes` },
    ];

    if (event.location) {
      items.push({ label: 'Location', value: event.location });
    }

    if (event.conferenceData) {
      items.push({
        label: 'Meeting Link',
        value: event.conferenceData.url,
        priority: 'high',
      });
    }

    return {
      type: 'overview',
      title: 'Meeting Overview',
      content: items,
    };
  }

  /**
   * Generate attendees section
   */
  private async generateAttendeesSection(
    event: CalendarEvent
  ): Promise<BriefSection> {
    const items: BriefItem[] = [];

    for (const attendee of event.attendees || []) {
      // Get relationship data
      const contact = await relationshipMemoryDB.getContact(attendee.email);
      const trustScore = await relationshipMemoryDB.getTrustScore(attendee.email);

      let value = attendee.email;
      if (attendee.name) {
        value = `${attendee.name} (${attendee.email})`;
      }

      if (trustScore) {
        value += ` - Trust Score: ${trustScore.score}/100`;
      }

      if (contact?.preferences?.communicationStyle) {
        value += ` - Style: ${contact.preferences.communicationStyle}`;
      }

      items.push({
        label: attendee.organizer ? 'Organizer' : 'Attendee',
        value,
        priority: attendee.organizer ? 'high' : 'normal',
      });
    }

    return {
      type: 'attendees',
      title: 'Attendees',
      content: items,
    };
  }

  /**
   * Generate context section
   */
  private async generateContextSection(
    event: CalendarEvent
  ): Promise<BriefSection> {
    let content = 'No description provided.';

    if (event.description) {
      content = event.description;
    }

    return {
      type: 'context',
      title: 'Meeting Context',
      content,
    };
  }

  /**
   * Generate recent interactions section
   */
  private async generateRecentInteractionsSection(
    event: CalendarEvent
  ): Promise<BriefSection> {
    const items: BriefItem[] = [];

    // Get recent emails with attendees
    for (const attendee of event.attendees || []) {
      try {
        const interactions = await relationshipMemoryDB.getInteractions(
          attendee.email,
          3
        );

        if (interactions.length > 0) {
          const lastInteraction = interactions[0];
          items.push({
            label: attendee.email,
            value: `Last contact: ${lastInteraction.timestamp.toLocaleDateString()} - ${lastInteraction.type}`,
          });
        }
      } catch (error) {
        console.error(
          '[BriefGenerator] Error fetching interactions:',
          error
        );
      }
    }

    if (items.length === 0) {
      return {
        type: 'recent_interactions',
        title: 'Recent Interactions',
        content: 'No recent interactions found.',
      };
    }

    return {
      type: 'recent_interactions',
      title: 'Recent Interactions',
      content: items,
    };
  }

  /**
   * Generate talking points section
   */
  private async generateTalkingPointsSection(
    event: CalendarEvent
  ): Promise<BriefSection> {
    const points: BriefItem[] = [];

    // Extract from description
    if (event.description) {
      const lines = event.description.split('\n');
      for (const line of lines) {
        if (line.trim().startsWith('-') || line.trim().startsWith('•')) {
          points.push({
            label: 'Point',
            value: line.trim().substring(1).trim(),
          });
        }
      }
    }

    // Default talking points
    if (points.length === 0) {
      points.push({ label: 'Point', value: 'Review agenda' });
      points.push({ label: 'Point', value: 'Discuss next steps' });
    }

    return {
      type: 'talking_points',
      title: 'Suggested Talking Points',
      content: points,
    };
  }

  /**
   * Generate preparation section
   */
  private async generatePreparationSection(
    event: CalendarEvent
  ): Promise<BriefSection> {
    const items: BriefItem[] = [];

    // Check for attachments or links in description
    if (event.description) {
      const urlRegex = /(https?:\/\/[^\s]+)/g;
      const urls = event.description.match(urlRegex);

      if (urls) {
        urls.forEach((url) => {
          items.push({
            label: 'Resource',
            value: url,
            priority: 'high',
          });
        });
      }
    }

    // Default preparation items
    if (items.length === 0) {
      items.push({
        label: 'Prep',
        value: 'Review calendar event details',
      });
      items.push({
        label: 'Prep',
        value: 'Have relevant documents ready',
      });
    }

    return {
      type: 'preparation',
      title: 'Preparation',
      content: items,
    };
  }

  /**
   * Format brief as markdown
   */
  formatAsMarkdown(brief: MeetingBrief): string {
    const lines: string[] = [];

    lines.push(`# Pre-Meeting Brief: ${brief.event.title}`);
    lines.push(`*Generated: ${brief.generatedAt.toLocaleString()}*`);
    lines.push('');

    for (const section of brief.sections) {
      lines.push(`## ${section.title}`);
      lines.push('');

      if (typeof section.content === 'string') {
        lines.push(section.content);
      } else {
        for (const item of section.content) {
          const priority = item.priority === 'high' ? ' ⭐' : '';
          lines.push(`- **${item.label}**: ${item.value}${priority}`);
        }
      }

      lines.push('');
    }

    return lines.join('\n');
  }

  /**
   * Get briefs for upcoming meetings
   */
  async getUpcomingBriefs(hours: number = 24): Promise<MeetingBrief[]> {
    const now = new Date();
    const end = new Date(now.getTime() + hours * 60 * 60 * 1000);

    // Fetch upcoming events
    const events = await googleCalendarAdapter.fetchEvents({ start: now, end });

    const briefs: MeetingBrief[] = [];

    for (const event of events) {
      try {
        const brief = await this.generateBrief(event.id);
        briefs.push(brief);
      } catch (error) {
        console.error('[BriefGenerator] Error generating brief:', error);
      }
    }

    return briefs;
  }
}

// Singleton instance
export const briefGenerator = new BriefGenerator();

// Export the class for testing
export { BriefGenerator };
