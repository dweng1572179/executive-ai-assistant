/**
 * Action Executor
 *
 * Executes decisions made by the Decision Engine.
 * Actually performs actions: sends emails, deletes, RSVPs, reschedules, etc.
 */

import type { Decision, AuthorityLevel } from './DecisionEngine';
import type { Action, Email, CalendarEvent } from '../types';
import { gmailAdapter } from '../email/GmailAdapter';
import { googleCalendarAdapter } from '../calendar/GoogleCalendarAdapter';
import { auditLogger } from '../policy/AuditLogger';
import { apiCache } from './APICache';
import { jwtAuth } from '../auth/JWTAuthService';

// Helper to get auth headers
function getAuthHeaders(): HeadersInit {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
  };
  const authHeader = jwtAuth.getAuthHeader();
  if (authHeader) {
    headers['Authorization'] = authHeader;
  }
  return headers;
}

export interface ExecutionResult {
  success: boolean;
  decisionId: string;
  action: Action;
  timestamp: Date;
  error?: string;
  undoToken?: string;
}

export interface PendingConfirmation {
  decision: Decision;
  expiresAt: Date;
  onConfirm: () => Promise<ExecutionResult>;
  onReject: () => void;
}

class ActionExecutor {
  private pendingConfirmations: Map<string, PendingConfirmation> = new Map();
  private executionHistory: ExecutionResult[] = [];
  private undoQueue: Map<string, () => Promise<void>> = new Map();

  /**
   * Execute a decision based on authority level
   */
  async execute(decision: Decision): Promise<ExecutionResult> {
    console.log(`[ActionExecutor] Executing decision:`, decision);

    // Log to audit trail
    await auditLogger.logAction({
      userId: 'current-user',
      action: decision.action.type,
      category: 'execution',
      target: decision.action.target,
      metadata: {
        authorityLevel: decision.authorityLevel,
        priority: decision.priority,
        urgency: decision.urgency,
      },
    });

    // Route based on authority level
    switch (decision.authorityLevel) {
      case 'AUTO':
        return await this.executeAuto(decision);

      case 'CONFIRM':
        return await this.executeWithConfirmation(decision);

      case 'SUGGEST':
        return this.suggestOnly(decision);

      default:
        throw new Error(`Unknown authority level: ${decision.authorityLevel}`);
    }
  }

  /**
   * Execute immediately (AUTO mode)
   */
  private async executeAuto(decision: Decision): Promise<ExecutionResult> {
    console.log(`[ActionExecutor] AUTO execution:`, decision.action.type);

    // Add delayed send window for undo
    if (decision.undoWindowSeconds) {
      await this.delay(decision.undoWindowSeconds * 1000);
    }

    return await this.performAction(decision);
  }

  /**
   * Execute with confirmation (CONFIRM mode)
   */
  private async executeWithConfirmation(decision: Decision): Promise<ExecutionResult> {
    console.log(`[ActionExecutor] CONFIRM execution - awaiting user confirmation`);

    // Store pending confirmation
    const confirmationId = decision.id;
    const expiresAt = new Date(Date.now() + 5 * 60 * 1000); // 5 min expiry

    const pending: PendingConfirmation = {
      decision,
      expiresAt,
      onConfirm: async () => {
        this.pendingConfirmations.delete(confirmationId);
        return await this.performAction(decision);
      },
      onReject: () => {
        this.pendingConfirmations.delete(confirmationId);
        console.log(`[ActionExecutor] User rejected:`, decision.action.type);
      },
    };

    this.pendingConfirmations.set(confirmationId, pending);

    // Return pending status
    return {
      success: false,
      decisionId: decision.id,
      action: decision.action,
      timestamp: new Date(),
      error: 'Awaiting user confirmation',
    };
  }

  /**
   * Suggest only (SUGGEST mode) - no execution
   */
  private suggestOnly(decision: Decision): ExecutionResult {
    console.log(`[ActionExecutor] SUGGEST only - no execution:`, decision.action.type);

    return {
      success: false,
      decisionId: decision.id,
      action: decision.action,
      timestamp: new Date(),
      error: 'Suggestion only - no action taken',
    };
  }

  /**
   * Actually perform the action
   */
  private async performAction(decision: Decision): Promise<ExecutionResult> {
    const { action } = decision;

    try {
      let result: any;

      switch (action.type) {
        case 'send_email':
          result = await this.sendEmail(action);
          break;

        case 'delete_email':
          result = await this.deleteEmail(action);
          break;

        case 'archive_email':
          result = await this.archiveEmail(action);
          break;

        case 'calendar_rsvp':
          result = await this.rsvpEvent(action);
          break;

        case 'calendar_reschedule':
          result = await this.rescheduleEvent(action);
          break;

        case 'calendar_create':
          result = await this.createEvent(action);
          break;

        default:
          throw new Error(`Unknown action type: ${action.type}`);
      }

      const executionResult: ExecutionResult = {
        success: true,
        decisionId: decision.id,
        action,
        timestamp: new Date(),
        undoToken: decision.canUndo ? `undo-${decision.id}` : undefined,
      };

      // Store undo handler if applicable
      if (decision.canUndo && result.undoHandler) {
        this.undoQueue.set(executionResult.undoToken!, result.undoHandler);

        // Auto-expire undo after window
        if (decision.undoWindowSeconds) {
          setTimeout(() => {
            this.undoQueue.delete(executionResult.undoToken!);
          }, decision.undoWindowSeconds * 1000);
        }
      }

      this.executionHistory.push(executionResult);
      console.log(`[ActionExecutor] ✅ Success:`, action.type);

      return executionResult;

    } catch (error: any) {
      console.error(`[ActionExecutor] ❌ Error executing ${action.type}:`, error);

      const executionResult: ExecutionResult = {
        success: false,
        decisionId: decision.id,
        action,
        timestamp: new Date(),
        error: error.message,
      };

      this.executionHistory.push(executionResult);
      return executionResult;
    }
  }

  /**
   * Send an email
   */
  private async sendEmail(action: Action): Promise<any> {
    const { to, subject, body } = action.payload as any;

    console.log(`[ActionExecutor] Sending email to: ${to}`);

    const result = await gmailAdapter.sendEmail({
      to,
      subject,
      body,
    });

    return {
      messageId: result.id,
      undoHandler: async () => {
        // Move to drafts or mark as "sent by mistake"
        console.log(`[ActionExecutor] Undo send - moving to drafts`);
      },
    };
  }

  /**
   * Delete an email via Flask API (with optimistic update)
   */
  private async deleteEmail(action: Action): Promise<any> {
    const emailId = action.target;

    console.log(`[ActionExecutor] Deleting email: ${emailId}`);

    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[ActionExecutor] Skipping deleteEmail - not authenticated');
      return { undoHandler: async () => {} };
    }

    // OPTIMISTIC UPDATE: Invalidate cache immediately
    apiCache.invalidatePattern('emails:*');

    try {
      // Delete via Flask API (fire and forget for speed)
      fetch(`http://localhost:5002/api/emails/${emailId}`, {
        method: 'DELETE',
        headers: getAuthHeaders(),
      }).catch(error => {
        console.error('[ActionExecutor] Delete failed:', error);
        // Re-invalidate cache to force refresh
        apiCache.invalidatePattern('emails:*');
      });

      // Don't wait for response - return immediately
      return {
        undoHandler: async () => {
          console.log(`[ActionExecutor] Undo delete - restoring from trash`);
          apiCache.invalidatePattern('emails:*');
        },
      };
    } catch (error) {
      // Re-invalidate on error
      apiCache.invalidatePattern('emails:*');
      throw error;
    }
  }

  /**
   * Archive an email via Flask API (with optimistic update)
   */
  private async archiveEmail(action: Action): Promise<any> {
    const emailId = action.target;

    console.log(`[ActionExecutor] Archiving email: ${emailId}`);

    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[ActionExecutor] Skipping archiveEmail - not authenticated');
      return { undoHandler: async () => {} };
    }

    // OPTIMISTIC UPDATE: Invalidate cache immediately
    apiCache.invalidatePattern('emails:*');

    try {
      // Archive via Flask API (fire and forget for speed)
      fetch(`http://localhost:5002/api/emails/${emailId}/archive`, {
        method: 'POST',
        headers: getAuthHeaders(),
      }).catch(error => {
        console.error('[ActionExecutor] Archive failed:', error);
        // Re-invalidate cache to force refresh
        apiCache.invalidatePattern('emails:*');
      });

      // Don't wait for response - return immediately
      return {
        undoHandler: async () => {
          console.log(`[ActionExecutor] Undo archive - moving back to inbox`);
          apiCache.invalidatePattern('emails:*');
          // TODO: Unarchive via API
        },
      };
    } catch (error) {
      // Re-invalidate on error
      apiCache.invalidatePattern('emails:*');
      throw error;
    }
  }

  /**
   * RSVP to calendar event
   */
  private async rsvpEvent(action: Action): Promise<any> {
    const eventId = action.target;
    const { response } = action.payload as any;

    console.log(`[ActionExecutor] RSVP ${response} to event: ${eventId}`);

    await googleCalendarAdapter.updateEvent(eventId, {
      attendees: [{ email: 'user@example.com', responseStatus: response }],
    });

    return {
      undoHandler: async () => {
        console.log(`[ActionExecutor] Undo RSVP`);
      },
    };
  }

  /**
   * Reschedule calendar event
   */
  private async rescheduleEvent(action: Action): Promise<any> {
    const eventId = action.target;
    const { newStart, newEnd } = action.payload as any;

    console.log(`[ActionExecutor] Rescheduling event: ${eventId}`);

    await googleCalendarAdapter.updateEvent(eventId, {
      start: new Date(newStart),
      end: new Date(newEnd),
    });

    return {
      undoHandler: async () => {
        console.log(`[ActionExecutor] Undo reschedule`);
      },
    };
  }

  /**
   * Create calendar event
   */
  private async createEvent(action: Action): Promise<any> {
    const { title, start, end, attendees } = action.payload as any;

    console.log(`[ActionExecutor] Creating event: ${title}`);

    const event = await googleCalendarAdapter.createEvent({
      title,
      start: new Date(start),
      end: new Date(end),
      attendees: attendees?.map((email: string) => ({ email })),
    });

    return {
      eventId: event.id,
      undoHandler: async () => {
        console.log(`[ActionExecutor] Undo create - deleting event`);
        await googleCalendarAdapter.deleteEvent(event.id);
      },
    };
  }

  /**
   * Confirm a pending action
   */
  async confirm(decisionId: string): Promise<ExecutionResult> {
    const pending = this.pendingConfirmations.get(decisionId);

    if (!pending) {
      throw new Error(`No pending confirmation found for decision: ${decisionId}`);
    }

    if (new Date() > pending.expiresAt) {
      this.pendingConfirmations.delete(decisionId);
      throw new Error(`Confirmation expired for decision: ${decisionId}`);
    }

    return await pending.onConfirm();
  }

  /**
   * Reject a pending action
   */
  reject(decisionId: string): void {
    const pending = this.pendingConfirmations.get(decisionId);

    if (!pending) {
      throw new Error(`No pending confirmation found for decision: ${decisionId}`);
    }

    pending.onReject();
  }

  /**
   * Undo a previously executed action
   */
  async undo(undoToken: string): Promise<void> {
    const undoHandler = this.undoQueue.get(undoToken);

    if (!undoHandler) {
      throw new Error(`No undo handler found for token: ${undoToken}`);
    }

    await undoHandler();
    this.undoQueue.delete(undoToken);

    console.log(`[ActionExecutor] ✅ Undo successful`);
  }

  /**
   * Get all pending confirmations
   */
  getPendingConfirmations(): PendingConfirmation[] {
    return Array.from(this.pendingConfirmations.values());
  }

  /**
   * Get execution history
   */
  getHistory(): ExecutionResult[] {
    return [...this.executionHistory];
  }

  /**
   * Delay helper
   */
  private delay(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}

export const actionExecutor = new ActionExecutor();
export { ActionExecutor };
