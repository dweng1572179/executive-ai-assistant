/**
 * Meeting Assistant Service
 *
 * Provides live AI prompts and suggestions during meetings based on:
 * - Real-time transcription
 * - Meeting context (calendar event, attendees)
 * - CRM data about participants
 * - Previous interactions
 *
 * Part of Phase 3: Meeting Intelligence
 */

import type {
  MeetingSession,
  TranscriptSegment,
  CalendarEvent,
  CRMContact,
} from '../types';
import { whisperService } from './WhisperService';
import { googleCalendarAdapter } from '../calendar/GoogleCalendarAdapter';
import { relationshipMemoryDB } from '../memory/RelationshipMemoryDB';
import { featureFlagsService } from '../config/FeatureFlagsService';

/**
 * Live prompt types
 */
export type PromptType =
  | 'question_detected'
  | 'action_item_suggested'
  | 'context_reminder'
  | 'time_warning'
  | 'follow_up_suggested'
  | 'topic_shift';

/**
 * Live prompt for the user
 */
export interface LivePrompt {
  id: string;
  type: PromptType;
  title: string;
  message: string;
  priority: 'urgent' | 'high' | 'normal' | 'low';
  timestamp: Date;
  context?: {
    speaker?: string;
    transcript?: string;
    relatedContact?: CRMContact;
  };
  actions?: PromptAction[];
}

/**
 * Action user can take from a prompt
 */
export interface PromptAction {
  label: string;
  type: 'primary' | 'secondary';
  action: () => void | Promise<void>;
}

/**
 * Meeting context
 */
interface MeetingContext {
  calendarEvent?: CalendarEvent;
  attendees: string[];
  startTime: Date;
  duration: number; // minutes
  topic?: string;
}

class MeetingAssistant {
  private currentSession: MeetingSession | null = null;
  private context: MeetingContext | null = null;
  private transcriptBuffer: TranscriptSegment[] = [];
  private promptListeners: Set<(prompt: LivePrompt) => void> = new Set();
  private lastPromptTime: number = 0;
  private readonly PROMPT_COOLDOWN_MS = 30000; // Don't spam prompts

  /**
   * Start meeting assistance
   */
  async startSession(
    meetingInfo: {
      platform: string;
      windowTitle: string;
      meetingId?: string;
    },
    calendarEventId?: string
  ): Promise<MeetingSession> {
    console.log('[MeetingAssistant] Starting session:', meetingInfo);

    // Check if meeting overlays are enabled
    if (!featureFlagsService.isEnabled('meeting_overlay_live_prompts')) {
      console.log('[MeetingAssistant] Live prompts disabled by feature flag');
      throw new Error('Meeting live prompts disabled');
    }

    // Fetch calendar event if provided
    let calendarEvent: CalendarEvent | undefined;
    if (calendarEventId) {
      try {
        // Would need to implement getEvent() in GoogleCalendarAdapter
        // For now, skip
      } catch (error) {
        console.error('[MeetingAssistant] Error fetching calendar event:', error);
      }
    }

    // Initialize session
    this.currentSession = {
      id: `session-${Date.now()}`,
      platform: meetingInfo.platform as any,
      calendarEventId,
      startTime: new Date(),
      endTime: undefined,
      participants: calendarEvent?.attendees?.map((a) => a.email) || [],
      transcript: {
        segments: [],
        speakers: [],
        language: 'en',
      },
    };

    // Set context
    this.context = {
      calendarEvent,
      attendees: this.currentSession.participants,
      startTime: this.currentSession.startTime,
      duration: calendarEvent
        ? (calendarEvent.end.getTime() - calendarEvent.start.getTime()) / (1000 * 60)
        : 60,
      topic: calendarEvent?.title || meetingInfo.windowTitle,
    };

    // Start transcription
    try {
      await whisperService.initialize();
      await whisperService.startTranscription((segment) => {
        this.handleTranscriptSegment(segment);
      });
    } catch (error) {
      console.error('[MeetingAssistant] Error starting transcription:', error);
    }

    // Send welcome prompt
    this.sendPrompt({
      type: 'context_reminder',
      title: 'Meeting Started',
      message: `Assist active for: ${this.context.topic}`,
      priority: 'normal',
    });

    // Schedule time warnings
    this.scheduleTimeWarnings();

    return this.currentSession;
  }

  /**
   * End meeting session
   */
  endSession(): void {
    if (!this.currentSession) return;

    console.log('[MeetingAssistant] Ending session');

    // Stop transcription
    whisperService.stopTranscription();

    // Update session
    this.currentSession.endTime = new Date();

    // Send final summary prompt
    this.sendPrompt({
      type: 'follow_up_suggested',
      title: 'Meeting Ended',
      message: 'Generate meeting notes?',
      priority: 'high',
      actions: [
        {
          label: 'Generate Notes',
          type: 'primary',
          action: async () => {
            // TODO: Integrate with NotesGenerator
            console.log('Generate notes clicked');
          },
        },
      ],
    });

    this.currentSession = null;
    this.context = null;
    this.transcriptBuffer = [];
  }

  /**
   * Handle new transcript segment
   */
  private handleTranscriptSegment(segment: TranscriptSegment): void {
    if (!this.currentSession) return;

    // Add to session transcript
    this.currentSession.transcript!.segments.push(segment);
    this.transcriptBuffer.push(segment);

    // Keep only last 10 segments in buffer for context
    if (this.transcriptBuffer.length > 10) {
      this.transcriptBuffer.shift();
    }

    // Analyze for prompts
    this.analyzeForPrompts(segment);
  }

  /**
   * Analyze transcript for prompt opportunities
   */
  private analyzeForPrompts(segment: TranscriptSegment): void {
    const text = segment.text.toLowerCase();

    // Don't spam prompts
    const now = Date.now();
    if (now - this.lastPromptTime < this.PROMPT_COOLDOWN_MS) {
      return;
    }

    // Detect questions directed at you
    if (this.isQuestionForYou(text)) {
      this.sendPrompt({
        type: 'question_detected',
        title: 'Question Detected',
        message: `"${segment.text}"`,
        priority: 'high',
        context: {
          speaker: segment.speaker,
          transcript: segment.text,
        },
      });
      return;
    }

    // Detect action items
    if (this.containsActionItem(text)) {
      this.sendPrompt({
        type: 'action_item_suggested',
        title: 'Action Item',
        message: `Add task: "${this.extractActionItem(text)}"`,
        priority: 'normal',
        context: {
          transcript: segment.text,
        },
        actions: [
          {
            label: 'Add Task',
            type: 'primary',
            action: async () => {
              // TODO: Create task
              console.log('Add task clicked');
            },
          },
        ],
      });
      return;
    }

    // Detect topic shifts
    if (this.isTopicShift(text)) {
      this.sendPrompt({
        type: 'topic_shift',
        title: 'Topic Changed',
        message: 'New discussion topic detected',
        priority: 'low',
      });
    }
  }

  /**
   * Check if text is a question directed at the user
   */
  private isQuestionForYou(text: string): boolean {
    const questionWords = ['what do you think', 'your thoughts', 'your opinion'];
    return questionWords.some((phrase) => text.includes(phrase));
  }

  /**
   * Check if text contains action item language
   */
  private containsActionItem(text: string): boolean {
    const actionPhrases = [
      'will follow up',
      'i\'ll send',
      'let\'s schedule',
      'action item',
      'todo',
      'need to',
    ];
    return actionPhrases.some((phrase) => text.includes(phrase));
  }

  /**
   * Extract action item from text
   */
  private extractActionItem(text: string): string {
    // Simple extraction - could be enhanced with NLP
    return text.substring(0, 50) + (text.length > 50 ? '...' : '');
  }

  /**
   * Detect topic shift in conversation
   */
  private isTopicShift(text: string): boolean {
    const shiftPhrases = [
      'let\'s talk about',
      'moving on to',
      'next topic',
      'switching gears',
    ];
    return shiftPhrases.some((phrase) => text.includes(phrase));
  }

  /**
   * Schedule time warnings
   */
  private scheduleTimeWarnings(): void {
    if (!this.context) return;

    const durationMs = this.context.duration * 60 * 1000;

    // 5 minutes before end
    setTimeout(() => {
      this.sendPrompt({
        type: 'time_warning',
        title: '5 Minutes Remaining',
        message: 'Meeting ends soon',
        priority: 'normal',
      });
    }, durationMs - 5 * 60 * 1000);

    // At scheduled end time
    setTimeout(() => {
      this.sendPrompt({
        type: 'time_warning',
        title: 'Meeting Time Elapsed',
        message: 'Scheduled time has ended',
        priority: 'high',
      });
    }, durationMs);
  }

  /**
   * Send prompt to listeners
   */
  private sendPrompt(
    prompt: Omit<LivePrompt, 'id' | 'timestamp'>
  ): void {
    const fullPrompt: LivePrompt = {
      ...prompt,
      id: `prompt-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date(),
    };

    this.lastPromptTime = Date.now();

    // Notify all listeners
    this.promptListeners.forEach((listener) => {
      listener(fullPrompt);
    });

    console.log('[MeetingAssistant] Prompt sent:', fullPrompt);
  }

  /**
   * Subscribe to prompts
   */
  onPrompt(callback: (prompt: LivePrompt) => void): () => void {
    this.promptListeners.add(callback);

    // Return unsubscribe function
    return () => {
      this.promptListeners.delete(callback);
    };
  }

  /**
   * Get current session
   */
  getCurrentSession(): MeetingSession | null {
    return this.currentSession;
  }

  /**
   * Get current context
   */
  getContext(): MeetingContext | null {
    return this.context;
  }
}

// Singleton instance
export const meetingAssistant = new MeetingAssistant();

// Export the class for testing
export { MeetingAssistant };
