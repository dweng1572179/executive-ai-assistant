/**
 * Meeting Detection Service
 * Detects when user is in Zoom/Meet/Teams and provides meeting context
 * Part of M3: Meeting overlay & aftercare
 */

export type MeetingPlatform = 'zoom' | 'meet' | 'teams' | 'other';

export interface ActiveMeeting {
  platform: MeetingPlatform;
  title: string;
  windowTitle: string;
  startedAt: Date;
  participantCount?: number;
}

export class MeetingDetector {
  private checkInterval: number | null = null;
  private currentMeeting: ActiveMeeting | null = null;
  private listeners: Set<(meeting: ActiveMeeting | null) => void> = new Set();

  /**
   * Start monitoring for meetings
   */
  startMonitoring(intervalMs: number = 5000): void {
    if (this.checkInterval !== null) {
      return; // Already monitoring
    }

    this.checkInterval = window.setInterval(() => {
      this.checkForMeeting();
    }, intervalMs);

    // Immediate check
    this.checkForMeeting();
  }

  /**
   * Stop monitoring
   */
  stopMonitoring(): void {
    if (this.checkInterval !== null) {
      clearInterval(this.checkInterval);
      this.checkInterval = null;
    }
  }

  /**
   * Subscribe to meeting state changes
   */
  subscribe(callback: (meeting: ActiveMeeting | null) => void): () => void {
    this.listeners.add(callback);
    // Immediately notify of current state
    callback(this.currentMeeting);

    // Return unsubscribe function
    return () => {
      this.listeners.delete(callback);
    };
  }

  /**
   * Get current active meeting
   */
  getCurrentMeeting(): ActiveMeeting | null {
    return this.currentMeeting;
  }

  /**
   * Check for active meeting
   * In Electron, this would use window title monitoring or app detection
   * For now, this is a mock implementation
   */
  private async checkForMeeting(): Promise<void> {
    try {
      // In a real Electron app, we would:
      // 1. Query active window titles via native API
      // 2. Check for Zoom/Meet/Teams processes
      // 3. Monitor system audio to detect conference calls

      // Mock implementation for demonstration
      const meeting = await this.detectMeetingWindow();

      // Check if state changed
      const hadMeeting = this.currentMeeting !== null;
      const hasMeeting = meeting !== null;

      if (hadMeeting !== hasMeeting) {
        this.currentMeeting = meeting;
        this.notifyListeners();
      }
    } catch (error) {
      console.error('Meeting detection error:', error);
    }
  }

  /**
   * Detect meeting from window titles
   * This would integrate with Electron's screen/window APIs
   */
  private async detectMeetingWindow(): Promise<ActiveMeeting | null> {
    // Mock: In production, use Electron APIs
    // Example: const windows = await screen.getAllDisplays()
    //          const focused = await getFocusedWindow()

    // For demo, return null (no meeting)
    // When integrated with Electron main process:
    // - Monitor window titles for "Zoom Meeting", "Google Meet", "Microsoft Teams"
    // - Check active processes
    // - Detect audio streams

    return null;
  }

  /**
   * Detect platform from window title
   */
  private detectPlatform(windowTitle: string): MeetingPlatform {
    const lower = windowTitle.toLowerCase();

    if (lower.includes('zoom')) return 'zoom';
    if (lower.includes('meet') || lower.includes('google meet')) return 'meet';
    if (lower.includes('teams') || lower.includes('microsoft teams')) return 'teams';

    return 'other';
  }

  /**
   * Extract meeting title from window title
   */
  private extractMeetingTitle(windowTitle: string): string {
    // Clean up common patterns
    let title = windowTitle
      .replace(/\s*-\s*Zoom$/i, '')
      .replace(/\s*-\s*Google Meet$/i, '')
      .replace(/\s*\|\s*Microsoft Teams$/i, '')
      .trim();

    return title || 'Untitled Meeting';
  }

  /**
   * Notify all listeners of state change
   */
  private notifyListeners(): void {
    this.listeners.forEach(callback => {
      try {
        callback(this.currentMeeting);
      } catch (error) {
        console.error('Listener error:', error);
      }
    });
  }
}

// Singleton instance
export const meetingDetector = new MeetingDetector();


/**
 * Meeting Notes Generator
 * Processes meeting data into structured notes
 */

import type { MeetingSession, MeetingNotes, MeetingTranscript, ActionItem, Decision } from '../types';

export class MeetingNotesGenerator {
  /**
   * Generate structured notes from meeting session
   */
  async generateNotes(session: MeetingSession): Promise<MeetingNotes> {
    const transcript = session.transcript;

    if (!transcript) {
      return this.createEmptyNotes(session);
    }

    return {
      summary: await this.generateSummary(transcript),
      keyPoints: await this.extractKeyPoints(transcript),
      decisions: await this.extractDecisions(transcript),
      actionItems: await this.extractActionItems(transcript),
      nextSteps: await this.extractNextSteps(transcript),
      attendees: session.participants,
    };
  }

  /**
   * Generate summary from transcript
   */
  private async generateSummary(transcript: MeetingTranscript): Promise<string> {
    // In production, use LLM API
    const fullText = transcript.segments.map(s => s.text).join(' ');

    // For demo, create simple summary
    const firstSentence = fullText.split('.')[0];
    return `Meeting discussion covered: ${firstSentence}...`;
  }

  /**
   * Extract key points
   */
  private async extractKeyPoints(transcript: MeetingTranscript): Promise<string[]> {
    const text = transcript.segments.map(s => s.text).join(' ');
    const points: string[] = [];

    // Look for emphasis markers
    const emphasisPatterns = [
      /importantly?,/gi,
      /key point/gi,
      /note that/gi,
      /remember/gi,
    ];

    emphasisPatterns.forEach(pattern => {
      const matches = text.matchAll(pattern);
      for (const match of matches) {
        const index = match.index!;
        const sentence = text.substring(index, index + 200).split('.')[0];
        points.push(sentence.trim());
      }
    });

    return points.slice(0, 5); // Top 5
  }

  /**
   * Extract decisions made
   */
  private async extractDecisions(transcript: MeetingTranscript): Promise<Decision[]> {
    const decisions: Decision[] = [];
    const text = transcript.segments.map(s => s.text).join(' ').toLowerCase();

    const decisionPatterns = [
      /we(?:'ll| will) (\w+)/gi,
      /we decided to (\w+)/gi,
      /let's (\w+)/gi,
    ];

    decisionPatterns.forEach(pattern => {
      const matches = text.matchAll(pattern);
      for (const match of matches) {
        decisions.push({
          id: `decision-${Date.now()}-${decisions.length}`,
          description: match[0],
          timestamp: new Date(),
        });
      }
    });

    return decisions.slice(0, 10);
  }

  /**
   * Extract action items
   */
  private async extractActionItems(transcript: MeetingTranscript): Promise<ActionItem[]> {
    const actionItems: ActionItem[] = [];
    const segments = transcript.segments;

    segments.forEach(segment => {
      const text = segment.text.toLowerCase();

      // Look for action patterns
      if (/(will|should|need to|todo) (\w+)/i.test(text)) {
        const owner = this.extractOwner(segment.text);
        const dueDate = this.extractDueDate(segment.text);

        actionItems.push({
          id: `action-${Date.now()}-${actionItems.length}`,
          description: segment.text.trim(),
          owner,
          dueDate,
          priority: 'normal',
          completed: false,
        });
      }
    });

    return actionItems.slice(0, 10);
  }

  /**
   * Extract next steps
   */
  private async extractNextSteps(transcript: MeetingTranscript): Promise<string[]> {
    const steps: string[] = [];
    const text = transcript.segments.map(s => s.text).join(' ');

    const stepPatterns = [
      /next,? (?:we )?(will|should|need to) ([^.]+)/gi,
      /action items?:([^.]+)/gi,
    ];

    stepPatterns.forEach(pattern => {
      const matches = text.matchAll(pattern);
      for (const match of matches) {
        steps.push(match[0].trim());
      }
    });

    return steps.slice(0, 5);
  }

  /**
   * Extract owner from text
   */
  private extractOwner(text: string): string | undefined {
    const namePattern = /([A-Z][a-z]+) (?:will|should)/;
    const match = text.match(namePattern);
    return match ? match[1] : undefined;
  }

  /**
   * Extract due date from text
   */
  private extractDueDate(text: string): Date | undefined {
    const today = new Date();

    if (/by (?:end of|eod) (?:this )?week/i.test(text)) {
      const friday = new Date(today);
      friday.setDate(friday.getDate() + (5 - today.getDay()));
      return friday;
    }

    if (/tomorrow/i.test(text)) {
      const tomorrow = new Date(today);
      tomorrow.setDate(tomorrow.getDate() + 1);
      return tomorrow;
    }

    return undefined;
  }

  /**
   * Create empty notes structure
   */
  private createEmptyNotes(session: MeetingSession): MeetingNotes {
    return {
      summary: 'No transcript available',
      keyPoints: [],
      decisions: [],
      actionItems: [],
      nextSteps: [],
      attendees: session.participants,
    };
  }
}

export const notesGenerator = new MeetingNotesGenerator();
