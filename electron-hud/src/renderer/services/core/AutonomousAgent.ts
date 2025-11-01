/**
 * Autonomous Agent
 *
 * The main autopilot that:
 * - Continuously monitors inbox and calendar
 * - Makes decisions using DecisionEngine
 * - Executes actions using ActionExecutor
 * - Surfaces confirmations to UI
 * - Maintains audit trail
 */

import type { Email, CalendarEvent } from '../types';
import type { Decision } from './DecisionEngine';
import type { ExecutionResult } from './ActionExecutor';
import { decisionEngine } from './DecisionEngine';
import { actionExecutor } from './ActionExecutor';
import { apiCache } from './APICache';
import { gmailAdapter } from '../email/GmailAdapter';
import { googleCalendarAdapter } from '../calendar/GoogleCalendarAdapter';
import { llmService } from '../ai/LLMService';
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

export interface AgentConfig {
  enabled: boolean;
  pollIntervalSeconds: number;
  maxActionsPerCycle: number;
  pauseMode: boolean; // Emergency stop
}

export interface AgentState {
  isRunning: boolean;
  lastCycleAt?: Date;
  totalActionsExecuted: number;
  totalDecisionsMade: number;
  pendingConfirmations: number;
}

class AutonomousAgent {
  private config: AgentConfig;
  private state: AgentState;
  private pollInterval: NodeJS.Timeout | null = null;
  private listeners: Set<(event: AgentEvent) => void> = new Set();

  constructor() {
    this.config = {
      enabled: false, // Start disabled by default
      pollIntervalSeconds: 300, // Check every 5 minutes (reduced API calls)
      maxActionsPerCycle: 10, // Process up to 10 actions per cycle
      pauseMode: false,
    };

    this.state = {
      isRunning: false,
      totalActionsExecuted: 0,
      totalDecisionsMade: 0,
      pendingConfirmations: 0,
    };
  }

  /**
   * Start the autonomous agent
   */
  start(): void {
    if (this.state.isRunning) {
      console.log('[AutonomousAgent] Already running');
      return;
    }

    console.log('[AutonomousAgent] 🚀 Starting autonomous agent');
    this.state.isRunning = true;
    this.config.enabled = true;

    // Run immediately
    this.runCycle();

    // Then poll at interval
    this.pollInterval = setInterval(() => {
      this.runCycle();
    }, this.config.pollIntervalSeconds * 1000);

    this.emit({ type: 'agent_started', timestamp: new Date() });
  }

  /**
   * Stop the autonomous agent
   */
  stop(): void {
    console.log('[AutonomousAgent] 🛑 Stopping autonomous agent');
    this.state.isRunning = false;
    this.config.enabled = false;

    if (this.pollInterval) {
      clearInterval(this.pollInterval);
      this.pollInterval = null;
    }

    this.emit({ type: 'agent_stopped', timestamp: new Date() });
  }

  /**
   * Emergency pause (all actions become SUGGEST only)
   */
  pause(): void {
    console.log('[AutonomousAgent] ⏸️  Emergency pause');
    this.config.pauseMode = true;
    this.emit({ type: 'agent_paused', timestamp: new Date() });
  }

  /**
   * Resume from pause
   */
  resume(): void {
    console.log('[AutonomousAgent] ▶️  Resuming');
    this.config.pauseMode = false;
    this.emit({ type: 'agent_resumed', timestamp: new Date() });
  }

  /**
   * Main agent cycle
   */
  private async runCycle(): Promise<void> {
    if (!this.config.enabled || this.config.pauseMode) {
      return;
    }

    console.log('[AutonomousAgent] 🔄 Running cycle...');
    this.state.lastCycleAt = new Date();

    try {
      // 1. Fetch new emails
      const emails = await this.fetchNewEmails();
      console.log(`[AutonomousAgent] Found ${emails.length} emails to process`);

      if (emails.length === 0) {
        console.log('[AutonomousAgent] No new emails to process');
        return;
      }

      // 2. Batch-classify all emails with LLM (parallel processing)
      let classifications: Map<string, any> | null = null;
      if (llmService.isEnabled()) {
        try {
          console.log(`[AutonomousAgent] 🧠 Batch-classifying ${emails.length} emails with LLM...`);
          classifications = await llmService.classifyBatch(
            emails.map(e => ({
              from: e.from,
              subject: e.subject,
              body: e.body,
              snippet: e.snippet
            }))
          );
          console.log(`[AutonomousAgent] ✅ Classified ${classifications.size} emails`);
        } catch (error) {
          console.warn('[AutonomousAgent] Batch classification error, falling back:', error);
        }
      }

      // 3. Process each email with pre-computed classification
      let actionsThisCycle = 0;
      for (const email of emails) {
        if (actionsThisCycle >= this.config.maxActionsPerCycle) {
          console.log('[AutonomousAgent] Max actions reached, deferring rest');
          break;
        }

        // Get pre-computed classification if available
        const classification = classifications?.get(email.subject);
        await this.processEmail(email, classification);
        actionsThisCycle++;
      }

      // 4. Check calendar for conflicts/RSVPs needed
      await this.processCalendar();

      // 4. Update state
      this.state.pendingConfirmations = actionExecutor.getPendingConfirmations().length;

      this.emit({
        type: 'cycle_complete',
        timestamp: new Date(),
        data: { actionsThisCycle },
      });

    } catch (error: any) {
      console.error('[AutonomousAgent] Error in cycle:', error);
      this.emit({
        type: 'cycle_error',
        timestamp: new Date(),
        data: { error: error.message },
      });
    }
  }

  /**
   * Fetch new/unread emails from Flask API (with aggressive caching)
   */
  private async fetchNewEmails(): Promise<Email[]> {
    return await apiCache.get(
      'emails:unread',
      async () => {
        // Skip if not authenticated
        if (!jwtAuth.isAuthenticated()) {
          console.log('[AutonomousAgent] Skipping fetchNewEmails - not authenticated');
          return [];
        }

        try {
          const response = await fetch('http://localhost:5002/api/emails', {
            headers: getAuthHeaders(),
          });

          // Handle 401/403 gracefully
          if (response.status === 401 || response.status === 403) {
            console.log('[AutonomousAgent] Authentication required for fetchNewEmails');
            return [];
          }

          if (!response.ok) {
            throw new Error(`Flask API error: ${response.status}`);
          }

          const data = await response.json();

          // Combine all email categories
          const allEmails: Email[] = [
            ...(data.emails?.urgent || []),
            ...(data.emails?.time_sensitive || []),
            ...(data.emails?.approval || []),
            ...(data.emails?.later || []),
            ...(data.emails?.fyi || []),
          ];

          // Return unread emails in inbox only (ignore archived)
          return allEmails.filter(email =>
            email.labels?.includes('UNREAD') &&
            email.labels?.includes('INBOX')  // Exclude archived emails
          ).slice(0, 10);

        } catch (error) {
          console.error('[AutonomousAgent] Error fetching emails:', error);
          return [];
        }
      },
      30000 // Cache for 30 seconds
    );
  }

  /**
   * Process a single email (LLM-enhanced)
   * @param email - Email to process
   * @param preComputedClassification - Optional pre-computed LLM classification from batch processing
   */
  private async processEmail(email: Email, preComputedClassification?: any): Promise<void> {
    console.log(`[AutonomousAgent] Processing email: ${email.subject}`);

    const decisions: Decision[] = [];

    // Use pre-computed classification if available, otherwise fetch individually
    let classification = preComputedClassification;

    if (!classification && llmService.isEnabled()) {
      try {
        classification = await llmService.classifyEmail({
          from: email.from,
          subject: email.subject,
          body: email.body,
          snippet: email.snippet
        });
      } catch (error) {
        console.warn('[AutonomousAgent] LLM classification error:', error);
      }
    }

    // Process with LLM classification if available
    if (classification) {
      console.log(`[AutonomousAgent] LLM classified "${email.subject}" as:`, classification.category);

      // Handle based on LLM classification

      // 1. Delete spam with high confidence
      if (classification.category === 'spam' && classification.confidence > 0.8) {
        console.log(`[AutonomousAgent] 🗑️  DELETING SPAM (${Math.round(classification.confidence * 100)}% confidence): "${email.subject}"`);
        console.log(`   Reason: ${classification.rationale}`);
        const decision = decisionEngine.evaluateDeleteEmail(email);
        decision.rationale = `Spam detected: ${classification.rationale}`;
        decisions.push(decision);
      }
      // 2. Reply to emails that require response (not low urgency)
      else if (classification.requires_response && classification.urgency !== 'low') {
        console.log(`[AutonomousAgent] 📧 DRAFTING REPLY (urgency: ${classification.urgency}): "${email.subject}"`);
        console.log(`   Reason: ${classification.rationale}`);
        const draft = await this.generateReplyWithLLM(email);
        if (draft) {
          console.log(`   Draft: ${draft.substring(0, 100)}...`);
          const decision = decisionEngine.evaluateSendEmail(email, draft);
          decision.rationale = `Response needed (${classification.urgency}): ${classification.rationale}`;
          decisions.push(decision);
        }
      }
      // 3. Handle meeting requests
      else if (classification.is_actual_meeting_request) {
        console.log(`[AutonomousAgent] 📅 MEETING REQUEST: "${email.subject}"`);
        console.log(`   Action: Forwarding to SchedulingDetector for proposal generation`);
        // Let SchedulingDetector handle this
      }
      // 4. Log but don't act on newsletters, FYI emails, etc.
      else {
        console.log(`[AutonomousAgent] ℹ️  No action (${classification.category}): "${email.subject}"`);
        console.log(`   Rationale: ${classification.rationale}`);
      }

      // Execute decisions
      for (const decision of decisions) {
        this.state.totalDecisionsMade++;

        const result = await actionExecutor.execute(decision);

        if (result.success) {
          this.state.totalActionsExecuted++;
        }

        this.emit({
          type: 'action_executed',
          timestamp: new Date(),
          data: { decision, result },
        });
      }

      return; // LLM processing complete
    }

    // Fallback to keyword-based heuristics if LLM unavailable
    await this.processEmailHeuristic(email);
  }

  /**
   * Process email using heuristics (fallback)
   */
  private async processEmailHeuristic(email: Email): Promise<void> {
    const decisions: Decision[] = [];

    // Check if it needs a reply
    if (this.needsReply(email)) {
      const draft = await this.generateReply(email);
      const decision = decisionEngine.evaluateSendEmail(email, draft);
      decisions.push(decision);
    }

    // Check if it should be archived/deleted
    if (this.shouldArchive(email)) {
      const decision = decisionEngine.evaluateDeleteEmail(email);
      decisions.push(decision);
    }

    // Execute decisions
    for (const decision of decisions) {
      this.state.totalDecisionsMade++;

      const result = await actionExecutor.execute(decision);

      if (result.success) {
        this.state.totalActionsExecuted++;
      }

      this.emit({
        type: 'action_executed',
        timestamp: new Date(),
        data: { decision, result },
      });
    }
  }

  /**
   * Process calendar for RSVP/rescheduling
   */
  private async processCalendar(): Promise<void> {
    try {
      const now = new Date();
      const tomorrow = new Date(now.getTime() + 24 * 60 * 60 * 1000);

      const events = await googleCalendarAdapter.fetchEvents({
        start: now,
        end: tomorrow,
      });

      for (const event of events) {
        // Check if RSVP needed
        if (this.needsRSVP(event)) {
          const decision = decisionEngine.evaluateRSVP(event, 'accepted');
          const result = await actionExecutor.execute(decision);

          if (result.success) {
            this.state.totalActionsExecuted++;
          }

          this.emit({
            type: 'action_executed',
            timestamp: new Date(),
            data: { decision, result },
          });
        }
      }
    } catch (error) {
      console.error('[AutonomousAgent] Error processing calendar:', error);
    }
  }

  /**
   * Check if email needs a reply
   */
  private needsReply(email: Email): boolean {
    // Simple heuristic: question mark in subject or body
    return (
      email.subject.includes('?') ||
      email.snippet?.includes('?') ||
      email.labels?.includes('needs-reply')
    );
  }

  /**
   * Check if email should be archived (IMPROVED HEURISTICS)
   */
  private shouldArchive(email: Email): boolean {
    const subject = email.subject.toLowerCase();
    const snippet = (email.snippet || '').toLowerCase();
    const senderEmail = email.from.toLowerCase();
    const senderDomain = senderEmail.split('@')[1] || '';

    // 1. Auto-archive domains (newsletters, notifications)
    const autoArchiveDomains = [
      'noreply',
      'no-reply',
      'notifications',
      'updates',
      'newsletter',
      'marketing',
      'donotreply',
      'automated'
    ];
    if (autoArchiveDomains.some(domain => senderDomain.includes(domain))) {
      console.log(`[AutonomousAgent] Auto-archive: no-reply domain (${senderDomain})`);
      return true;
    }

    // 2. Subject line patterns (mass emails)
    const archiveSubjectPatterns = [
      /\bunsubscribe\b/i,
      /weekly\s+(digest|summary|update)/i,
      /daily\s+(digest|summary|report)/i,
      /\bnewsletter\b/i,
      /you\s+received\s+\d+\s+new/i,
      /\[.*notification.*\]/i,
      /\[automated\]/i,
      /social\s+media\s+update/i
    ];
    if (archiveSubjectPatterns.some(pattern => pattern.test(subject))) {
      console.log(`[AutonomousAgent] Auto-archive: mass email subject pattern`);
      return true;
    }

    // 3. Content analysis - check if it's a mass email
    const massEmailIndicators = [
      snippet.includes('unsubscribe'),
      snippet.includes('view in browser'),
      snippet.includes('email preferences'),
      snippet.includes('manage subscription'),
      snippet.includes('sent to you because'),
      /you('re| are) receiving this (email|message)/.test(snippet)
    ];
    const massEmailScore = massEmailIndicators.filter(Boolean).length;

    // 4. Check if email has personal addressing
    const personalIndicators = [
      /\b(hi|hello|hey|dear)\s+\w+/i.test(snippet),
      snippet.includes(this.getUserFirstName()),  // Would need user context
      /thanks\s+for/i.test(snippet),
      /looking\s+forward\s+to/i.test(snippet)
    ];
    const hasPersonalTouch = personalIndicators.some(Boolean);

    // Decision: Archive if it's a mass email without personal touch
    if (massEmailScore >= 2 && !hasPersonalTouch) {
      console.log(`[AutonomousAgent] Auto-archive: mass email (score: ${massEmailScore})`);
      return true;
    }

    return false;
  }

  /**
   * Get user's first name (stub - would come from settings)
   */
  private getUserFirstName(): string {
    // TODO: Get from user settings
    return 'there';
  }

  /**
   * Check if event needs RSVP
   */
  private needsRSVP(event: CalendarEvent): boolean {
    // Check if user hasn't responded
    const userResponse = event.attendees?.find(a => a.self)?.responseStatus;
    return userResponse === 'needsAction';
  }

  /**
   * Generate reply using LLM
   */
  private async generateReplyWithLLM(email: Email): Promise<string | null> {
    try {
      const draft = await llmService.draftReply({
        from: email.from,
        subject: email.subject,
        body: email.body
      });

      if (draft) {
        console.log(`[AutonomousAgent] Generated LLM reply for:`, email.subject);
        return draft;
      }
    } catch (error) {
      console.error('[AutonomousAgent] LLM draft error:', error);
    }

    // Fallback to template
    return this.generateReply(email);
  }

  /**
   * Generate reply to email (template fallback)
   */
  private async generateReply(email: Email): Promise<string> {
    // Template-based replies for when LLM unavailable

    if (email.subject.toLowerCase().includes('confirm')) {
      return 'Confirmed, thank you!';
    }

    if (email.subject.toLowerCase().includes('schedule')) {
      return 'That works for me. See you then!';
    }

    return 'Thank you for your email. I will review and get back to you shortly.';
  }

  /**
   * Listen to agent events
   */
  on(listener: (event: AgentEvent) => void): void {
    this.listeners.add(listener);
  }

  /**
   * Stop listening to agent events
   */
  off(listener: (event: AgentEvent) => void): void {
    this.listeners.delete(listener);
  }

  /**
   * Emit event to listeners
   */
  private emit(event: AgentEvent): void {
    for (const listener of this.listeners) {
      listener(event);
    }
  }

  /**
   * Get current agent state
   */
  getState(): AgentState {
    return { ...this.state };
  }

  /**
   * Get agent configuration
   */
  getConfig(): AgentConfig {
    return { ...this.config };
  }

  /**
   * Update agent configuration
   */
  updateConfig(updates: Partial<AgentConfig>): void {
    this.config = { ...this.config, ...updates };
    console.log('[AutonomousAgent] Config updated:', this.config);
  }
}

export interface AgentEvent {
  type: 'agent_started' | 'agent_stopped' | 'agent_paused' | 'agent_resumed' | 'cycle_complete' | 'cycle_error' | 'action_executed';
  timestamp: Date;
  data?: any;
}

export const autonomousAgent = new AutonomousAgent();
export { AutonomousAgent };
