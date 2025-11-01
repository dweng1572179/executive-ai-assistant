/**
 * Decision Engine
 *
 * Core autonomous decision-making system that:
 * - Evaluates actions against policies
 * - Determines authority level (AUTO/CONFIRM/SUGGEST)
 * - Calculates priority and urgency
 * - Executes actions or surfaces for confirmation
 */

import type { Email, CalendarEvent, Action } from '../types';

export type AuthorityLevel = 'AUTO' | 'CONFIRM' | 'SUGGEST';
export type UrgencyBand = 'URGENT' | 'TIME_SENSITIVE' | 'NORMAL' | 'FYI';

export interface Decision {
  id: string;
  action: Action;
  authorityLevel: AuthorityLevel;
  urgency: UrgencyBand;
  priority: number; // 0-100
  rationale: string;
  signals: DecisionSignal[];
  canUndo: boolean;
  undoWindowSeconds?: number;
}

export interface DecisionSignal {
  type: 'sender_importance' | 'deadline_proximity' | 'monetary_impact' | 'relationship_history' | 'model_confidence';
  value: number; // 0-1
  weight: number; // 0-1
}

export interface PolicyConfig {
  trustedDomains: string[];
  vipContacts: string[];
  noTouchList: string[];
  defaultAuthorityLevel: AuthorityLevel;
  delayedSendSeconds: number;
  quietHoursEnabled: boolean;
}

class DecisionEngine {
  private config: PolicyConfig;

  constructor(config?: Partial<PolicyConfig>) {
    this.config = {
      trustedDomains: config?.trustedDomains || ['company.com'],
      vipContacts: config?.vipContacts || [],
      noTouchList: config?.noTouchList || [],
      defaultAuthorityLevel: config?.defaultAuthorityLevel || 'CONFIRM',
      delayedSendSeconds: config?.delayedSendSeconds || 15,
      quietHoursEnabled: config?.quietHoursEnabled || false,
    };
  }

  /**
   * Evaluate whether to send an email
   */
  evaluateSendEmail(email: Email, draftContent: string): Decision {
    const signals: DecisionSignal[] = [];

    // Check if trusted contact/domain
    const isTrusted = this.isTrustedContact(email.from);
    signals.push({
      type: 'sender_importance',
      value: isTrusted ? 1 : 0.3,
      weight: 0.4,
    });

    // Check for sensitive content
    const hasSensitiveContent = this.detectSensitiveContent(draftContent);
    signals.push({
      type: 'model_confidence',
      value: hasSensitiveContent ? 0.3 : 0.9,
      weight: 0.6,
    });

    // Determine authority level
    let authorityLevel: AuthorityLevel = 'CONFIRM';

    if (isTrusted && !hasSensitiveContent && this.isSafeTemplate(draftContent)) {
      authorityLevel = 'AUTO';
    } else if (hasSensitiveContent || this.isNewContact(email.from)) {
      authorityLevel = 'CONFIRM';
    }

    const priority = this.calculatePriority(signals);

    return {
      id: `decision-${Date.now()}`,
      action: {
        type: 'send_email',
        target: email.from,
        payload: { draft: draftContent },
      },
      authorityLevel,
      urgency: this.determineUrgency(email),
      priority,
      rationale: this.generateRationale(authorityLevel, signals),
      signals,
      canUndo: true,
      undoWindowSeconds: this.config.delayedSendSeconds,
    };
  }

  /**
   * Evaluate whether to delete/archive an email
   */
  evaluateDeleteEmail(email: Email): Decision {
    const signals: DecisionSignal[] = [];

    // Check if bulk/newsletter
    const isBulk = this.isBulkEmail(email);
    signals.push({
      type: 'sender_importance',
      value: isBulk ? 0.1 : 0.5,
      weight: 0.5,
    });

    // Check age
    const ageInDays = (Date.now() - email.receivedAt.getTime()) / (1000 * 60 * 60 * 24);
    signals.push({
      type: 'deadline_proximity',
      value: ageInDays > 30 ? 0.9 : 0.3,
      weight: 0.3,
    });

    let authorityLevel: AuthorityLevel = 'CONFIRM';

    if (isBulk && ageInDays > 30 && !this.isVIP(email.from)) {
      authorityLevel = 'AUTO';
    } else if (this.isVIP(email.from)) {
      authorityLevel = 'SUGGEST';
    }

    return {
      id: `decision-${Date.now()}`,
      action: {
        type: 'delete_email',
        target: email.id,
      },
      authorityLevel,
      urgency: 'NORMAL',
      priority: this.calculatePriority(signals),
      rationale: this.generateRationale(authorityLevel, signals),
      signals,
      canUndo: true,
      undoWindowSeconds: 30,
    };
  }

  /**
   * Evaluate RSVP to calendar event
   */
  evaluateRSVP(event: CalendarEvent, response: 'accepted' | 'declined' | 'tentative'): Decision {
    const signals: DecisionSignal[] = [];

    // Check for conflicts
    const hasConflicts = false; // TODO: check against calendar
    signals.push({
      type: 'deadline_proximity',
      value: hasConflicts ? 0.2 : 0.9,
      weight: 0.6,
    });

    // Check organizer importance
    const isVIPOrganizer = this.isVIP(event.organizer?.email || '');
    signals.push({
      type: 'sender_importance',
      value: isVIPOrganizer ? 1 : 0.5,
      weight: 0.4,
    });

    let authorityLevel: AuthorityLevel = 'CONFIRM';

    if (!hasConflicts && response === 'accepted') {
      authorityLevel = 'AUTO';
    } else if (hasConflicts || isVIPOrganizer) {
      authorityLevel = 'CONFIRM';
    }

    return {
      id: `decision-${Date.now()}`,
      action: {
        type: 'calendar_rsvp',
        target: event.id,
        payload: { response },
      },
      authorityLevel,
      urgency: this.isUpcoming(event) ? 'TIME_SENSITIVE' : 'NORMAL',
      priority: this.calculatePriority(signals),
      rationale: this.generateRationale(authorityLevel, signals),
      signals,
      canUndo: true,
      undoWindowSeconds: 60,
    };
  }

  /**
   * Calculate overall priority from signals
   */
  private calculatePriority(signals: DecisionSignal[]): number {
    let weightedSum = 0;
    let totalWeight = 0;

    for (const signal of signals) {
      weightedSum += signal.value * signal.weight;
      totalWeight += signal.weight;
    }

    return totalWeight > 0 ? Math.round((weightedSum / totalWeight) * 100) : 50;
  }

  /**
   * Determine urgency band
   */
  private determineUrgency(email: Email): UrgencyBand {
    if (email.labels?.includes('urgent') || email.subject.toLowerCase().includes('urgent')) {
      return 'URGENT';
    }
    if (email.labels?.includes('today')) {
      return 'TIME_SENSITIVE';
    }
    return 'NORMAL';
  }

  /**
   * Check if contact is trusted
   */
  private isTrustedContact(email: string): boolean {
    const domain = email.split('@')[1];
    return this.config.trustedDomains.includes(domain) || this.config.vipContacts.includes(email);
  }

  /**
   * Check if contact is VIP
   */
  private isVIP(email: string): boolean {
    return this.config.vipContacts.includes(email);
  }

  /**
   * Check if new contact
   */
  private isNewContact(email: string): boolean {
    // TODO: Check against relationship memory
    return false;
  }

  /**
   * Check if bulk/newsletter email
   */
  private isBulkEmail(email: Email): boolean {
    const bulkIndicators = ['unsubscribe', 'newsletter', 'promotional', 'bulk'];
    return bulkIndicators.some(indicator =>
      email.snippet?.toLowerCase().includes(indicator) ||
      email.subject.toLowerCase().includes(indicator)
    );
  }

  /**
   * Detect sensitive content (legal, HR, financial)
   */
  private detectSensitiveContent(content: string): boolean {
    const sensitiveKeywords = ['confidential', 'legal', 'hr', 'lawsuit', 'termination', 'salary', 'budget', 'contract'];
    return sensitiveKeywords.some(keyword => content.toLowerCase().includes(keyword));
  }

  /**
   * Check if draft uses safe template
   */
  private isSafeTemplate(content: string): boolean {
    const safePatterns = [
      /^(yes|confirmed|sounds good|thank you)/i,
      /^(no|unfortunately|sorry)/i,
      /^(will do|on it|got it)/i,
    ];
    return safePatterns.some(pattern => pattern.test(content.trim()));
  }

  /**
   * Check if event is upcoming
   */
  private isUpcoming(event: CalendarEvent): boolean {
    const hoursUntil = (event.start.getTime() - Date.now()) / (1000 * 60 * 60);
    return hoursUntil < 24;
  }

  /**
   * Generate human-readable rationale
   */
  private generateRationale(authorityLevel: AuthorityLevel, signals: DecisionSignal[]): string {
    const topSignal = signals.sort((a, b) => (b.value * b.weight) - (a.value * a.weight))[0];

    const reasons = {
      AUTO: 'Low risk: trusted contact, safe content',
      CONFIRM: 'Medium risk: requires your review',
      SUGGEST: 'High risk: sensitive or uncertain',
    };

    return reasons[authorityLevel] || 'Needs review';
  }

  /**
   * Update policy configuration
   */
  updateConfig(updates: Partial<PolicyConfig>): void {
    this.config = { ...this.config, ...updates };
  }

  /**
   * Get current configuration
   */
  getConfig(): PolicyConfig {
    return { ...this.config };
  }
}

export const decisionEngine = new DecisionEngine();
export { DecisionEngine };
