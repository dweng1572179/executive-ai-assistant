/**
 * Meeting Notes Generator
 *
 * Generates structured meeting notes from:
 * - Transcript segments
 * - Action items detected
 * - Decisions made
 * - Key discussion points
 *
 * Part of Phase 3: Meeting Intelligence
 */

import type {
  MeetingSession,
  MeetingNotes,
  ActionItem,
  Decision,
  TranscriptSegment,
} from '../types';

/**
 * Notes generation options
 */
export interface NotesOptions {
  includeTranscript?: boolean;
  includeTimestamps?: boolean;
  format?: 'markdown' | 'plain' | 'html';
  summaryLength?: 'short' | 'medium' | 'detailed';
}

class NotesGenerator {
  /**
   * Generate notes from a meeting session
   */
  async generateNotes(
    session: MeetingSession,
    options?: NotesOptions
  ): Promise<MeetingNotes> {
    const opts: Required<NotesOptions> = {
      includeTranscript: false,
      includeTimestamps: true,
      format: 'markdown',
      summaryLength: 'medium',
      ...options,
    };

    console.log('[NotesGenerator] Generating notes for session:', session.id);

    // Extract components
    const summary = this.generateSummary(session, opts.summaryLength);
    const keyPoints = this.extractKeyPoints(session);
    const decisions = this.extractDecisions(session);
    const actionItems = this.extractActionItems(session);
    const nextSteps = this.generateNextSteps(actionItems);

    const notes: MeetingNotes = {
      summary,
      keyPoints,
      decisions,
      actionItems,
      nextSteps,
      attendees: session.participants,
    };

    return notes;
  }

  /**
   * Generate meeting summary
   */
  private generateSummary(
    session: MeetingSession,
    length: 'short' | 'medium' | 'detailed'
  ): string {
    const transcript = session.transcript;
    if (!transcript || transcript.segments.length === 0) {
      return 'No transcript available for this meeting.';
    }

    // Group segments by topic/speaker
    const topics = this.identifyTopics(transcript.segments);

    // Generate summary based on length
    switch (length) {
      case 'short':
        return this.generateShortSummary(topics);
      case 'medium':
        return this.generateMediumSummary(topics);
      case 'detailed':
        return this.generateDetailedSummary(topics, transcript.segments);
      default:
        return this.generateMediumSummary(topics);
    }
  }

  /**
   * Identify discussion topics
   */
  private identifyTopics(segments: TranscriptSegment[]): Map<string, TranscriptSegment[]> {
    const topics = new Map<string, TranscriptSegment[]>();

    // Simple topic detection based on keywords
    // TODO: Enhance with NLP for better topic extraction
    let currentTopic = 'General Discussion';
    let currentSegments: TranscriptSegment[] = [];

    for (const segment of segments) {
      const text = segment.text.toLowerCase();

      // Detect topic shifts
      if (
        text.includes('let\'s talk about') ||
        text.includes('moving on to') ||
        text.includes('next topic')
      ) {
        // Save current topic
        if (currentSegments.length > 0) {
          topics.set(currentTopic, [...currentSegments]);
        }

        // Extract new topic
        const topicMatch = text.match(/(?:talk about|moving on to|next topic(?:is)?)\s+(.+?)(?:\.|$)/);
        currentTopic = topicMatch ? topicMatch[1] : 'General Discussion';
        currentSegments = [];
      }

      currentSegments.push(segment);
    }

    // Save last topic
    if (currentSegments.length > 0) {
      topics.set(currentTopic, currentSegments);
    }

    return topics;
  }

  /**
   * Generate short summary
   */
  private generateShortSummary(topics: Map<string, TranscriptSegment[]>): string {
    const topicCount = topics.size;
    const topicNames = Array.from(topics.keys()).slice(0, 3).join(', ');

    return `Meeting covered ${topicCount} topic(s) including: ${topicNames}.`;
  }

  /**
   * Generate medium summary
   */
  private generateMediumSummary(topics: Map<string, TranscriptSegment[]>): string {
    const lines: string[] = [];
    lines.push('## Meeting Summary\n');

    for (const [topic, segments] of topics) {
      if (segments.length === 0) continue;

      lines.push(`**${topic}**`);
      lines.push(`- Discussed for ${Math.ceil(segments.length / 10)} minutes`);
      lines.push('');
    }

    return lines.join('\n');
  }

  /**
   * Generate detailed summary
   */
  private generateDetailedSummary(
    topics: Map<string, TranscriptSegment[]>,
    allSegments: TranscriptSegment[]
  ): string {
    const lines: string[] = [];
    lines.push('## Detailed Meeting Summary\n');

    for (const [topic, segments] of topics) {
      if (segments.length === 0) continue;

      lines.push(`### ${topic}\n`);

      // Get key quotes from this topic
      const keyQuotes = segments
        .filter((s) => s.text.length > 30) // Meaningful statements
        .slice(0, 3) // Top 3
        .map((s) => `- "${s.text}" — ${s.speaker}`);

      lines.push(...keyQuotes);
      lines.push('');
    }

    return lines.join('\n');
  }

  /**
   * Extract key points from discussion
   */
  private extractKeyPoints(session: MeetingSession): string[] {
    const segments = session.transcript?.segments || [];
    const keyPoints: string[] = [];

    for (const segment of segments) {
      const text = segment.text.toLowerCase();

      // Look for key phrases
      if (
        text.includes('important') ||
        text.includes('key point') ||
        text.includes('the main') ||
        text.includes('critical')
      ) {
        keyPoints.push(segment.text);
      }
    }

    // Deduplicate and limit
    return [...new Set(keyPoints)].slice(0, 10);
  }

  /**
   * Extract decisions made
   */
  private extractDecisions(session: MeetingSession): Decision[] {
    const segments = session.transcript?.segments || [];
    const decisions: Decision[] = [];

    for (const segment of segments) {
      const text = segment.text.toLowerCase();

      // Look for decision language
      if (
        text.includes('we decided') ||
        text.includes('we\'ll go with') ||
        text.includes('let\'s do') ||
        text.includes('agreed to')
      ) {
        decisions.push({
          id: `dec-${decisions.length + 1}`,
          description: segment.text,
          decidedBy: segment.speaker,
          timestamp: new Date(session.startTime.getTime() + segment.timestamp * 1000),
        });
      }
    }

    return decisions;
  }

  /**
   * Extract action items
   */
  private extractActionItems(session: MeetingSession): ActionItem[] {
    const segments = session.transcript?.segments || [];
    const actionItems: ActionItem[] = [];

    for (const segment of segments) {
      const text = segment.text.toLowerCase();

      // Look for action item language
      if (
        text.includes('will follow up') ||
        text.includes('i\'ll send') ||
        text.includes('let\'s schedule') ||
        text.includes('action item') ||
        text.includes('todo') ||
        text.includes('need to')
      ) {
        // Try to extract owner
        const ownerMatch = text.match(/(?:i\'ll|i will|([a-z]+) will)/i);
        const owner = ownerMatch ? ownerMatch[1] || segment.speaker : undefined;

        actionItems.push({
          id: `action-${actionItems.length + 1}`,
          description: segment.text,
          owner,
          priority: 'normal',
          completed: false,
        });
      }
    }

    return actionItems;
  }

  /**
   * Generate next steps from action items
   */
  private generateNextSteps(actionItems: ActionItem[]): string[] {
    const steps: string[] = [];

    // Group by owner
    const byOwner = new Map<string, ActionItem[]>();

    for (const item of actionItems) {
      const owner = item.owner || 'Unassigned';
      if (!byOwner.has(owner)) {
        byOwner.set(owner, []);
      }
      byOwner.get(owner)!.push(item);
    }

    // Generate steps
    for (const [owner, items] of byOwner) {
      steps.push(`${owner}: ${items.length} action item(s)`);
    }

    return steps;
  }

  /**
   * Format notes as markdown
   */
  formatAsMarkdown(notes: MeetingNotes, session: MeetingSession): string {
    const lines: string[] = [];

    lines.push(`# Meeting Notes`);
    lines.push(`**Date**: ${session.startTime.toLocaleDateString()}`);
    lines.push(`**Time**: ${session.startTime.toLocaleTimeString()}`);
    lines.push(`**Platform**: ${session.platform}`);
    lines.push('');

    if (notes.attendees.length > 0) {
      lines.push(`## Attendees`);
      lines.push(notes.attendees.map((a) => `- ${a}`).join('\n'));
      lines.push('');
    }

    lines.push(notes.summary);
    lines.push('');

    if (notes.keyPoints.length > 0) {
      lines.push(`## Key Points`);
      lines.push(notes.keyPoints.map((p) => `- ${p}`).join('\n'));
      lines.push('');
    }

    if (notes.decisions.length > 0) {
      lines.push(`## Decisions Made`);
      for (const dec of notes.decisions) {
        lines.push(`- ${dec.description}`);
        if (dec.decidedBy) {
          lines.push(`  - Decided by: ${dec.decidedBy}`);
        }
      }
      lines.push('');
    }

    if (notes.actionItems.length > 0) {
      lines.push(`## Action Items`);
      for (const item of notes.actionItems) {
        const checkbox = item.completed ? '[x]' : '[ ]';
        const owner = item.owner ? ` (${item.owner})` : '';
        lines.push(`${checkbox} ${item.description}${owner}`);
      }
      lines.push('');
    }

    if (notes.nextSteps.length > 0) {
      lines.push(`## Next Steps`);
      lines.push(notes.nextSteps.map((s) => `- ${s}`).join('\n'));
      lines.push('');
    }

    return lines.join('\n');
  }

  /**
   * Export notes to file
   */
  async exportNotes(
    notes: MeetingNotes,
    session: MeetingSession,
    format: 'markdown' | 'txt' | 'json'
  ): Promise<string> {
    let content: string;

    switch (format) {
      case 'markdown':
        content = this.formatAsMarkdown(notes, session);
        break;
      case 'txt':
        content = this.formatAsMarkdown(notes, session); // Markdown works as txt
        break;
      case 'json':
        content = JSON.stringify({ session, notes }, null, 2);
        break;
      default:
        throw new Error(`Unsupported format: ${format}`);
    }

    return content;
  }
}

// Singleton instance
export const notesGenerator = new NotesGenerator();

// Export the class for testing
export { NotesGenerator };
