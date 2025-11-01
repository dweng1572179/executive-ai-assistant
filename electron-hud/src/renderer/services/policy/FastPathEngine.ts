/**
 * Fast-Path / HITL Decision Engine
 * Determines whether actions can be auto-approved or need human review
 * Part of M1: Scheduling parity with safety controls
 */

import type {
  Email,
  SchedulingRequest,
  SchedulingAction,
  TrustScore,
  ConfidenceLevel,
  ConsentSettings,
  AuditEntry,
} from '../types';

interface FastPathDecision {
  approved: boolean;
  reason: string;
  requiresConfirmation: boolean;
  timeoutSeconds: number;
  fallbackAction?: 'queue' | 'reject' | 'notify';
}

export class FastPathEngine {
  private trustScores: Map<string, TrustScore> = new Map();
  private consentSettings: ConsentSettings;
  private auditLog: AuditEntry[] = [];

  // Thresholds (configurable per user)
  private readonly TRUST_THRESHOLD = 70; // 0-100
  private readonly CONFIDENCE_THRESHOLD: ConfidenceLevel = 'high';
  private readonly AUTO_SEND_TIMEOUT_MS = 60000; // 60 seconds

  constructor(consentSettings: ConsentSettings) {
    this.consentSettings = consentSettings;
    this.loadTrustScores();
  }

  /**
   * Evaluate if a scheduling action can take the fast path
   */
  evaluateSchedulingAction(
    request: SchedulingRequest,
    action: SchedulingAction,
    email: Email
  ): FastPathDecision {
    const reasons: string[] = [];
    let approved = false;

    // Check 1: User consent settings
    if (this.consentSettings.emailAutoSend === 'never') {
      return {
        approved: false,
        reason: 'User has disabled auto-send in settings',
        requiresConfirmation: true,
        timeoutSeconds: 0,
      };
    }

    // Check 2: Request confidence
    if (this.isConfidenceTooLow(request.confidence)) {
      reasons.push(`Confidence ${request.confidence} below threshold`);
      return {
        approved: false,
        reason: reasons.join('; '),
        requiresConfirmation: true,
        timeoutSeconds: 0,
        fallbackAction: 'queue',
      };
    } else {
      reasons.push(`Confidence: ${request.confidence}`);
    }

    // Check 3: Contact trust score
    const trustScore = this.getTrustScore(email.from);
    if (trustScore && trustScore.score >= this.TRUST_THRESHOLD) {
      reasons.push(`Trusted contact (score: ${trustScore.score})`);
      approved = true;
    } else if (this.consentSettings.emailAutoSend === 'trusted') {
      reasons.push(`Contact not trusted (score: ${trustScore?.score || 0})`);
      return {
        approved: false,
        reason: reasons.join('; '),
        requiresConfirmation: true,
        timeoutSeconds: 0,
        fallbackAction: 'queue',
      };
    }

    // Check 4: Domain trust
    const domain = email.from.split('@')[1];
    if (this.isTrustedDomain(domain)) {
      reasons.push(`Trusted domain: ${domain}`);
      approved = true;
    }

    // Check 5: Action risk level
    const riskLevel = this.assessActionRisk(action);
    if (riskLevel === 'high') {
      reasons.push('High-risk action detected');
      return {
        approved: false,
        reason: reasons.join('; '),
        requiresConfirmation: true,
        timeoutSeconds: 0,
        fallbackAction: 'queue',
      };
    } else if (riskLevel === 'medium') {
      reasons.push('Medium-risk action');
      // Medium risk can be fast-pathed with user confirmation timeout
    } else {
      reasons.push('Low-risk action');
    }

    // Check 6: Request explicitly marked as fast-path eligible
    if (!request.fastPathEligible) {
      reasons.push('Not marked as fast-path eligible');
      approved = false;
    }

    // Final decision
    if (approved && this.consentSettings.emailAutoSend === 'always') {
      return {
        approved: true,
        reason: reasons.join('; '),
        requiresConfirmation: true, // Still show confirmation with timeout
        timeoutSeconds: this.AUTO_SEND_TIMEOUT_MS / 1000,
      };
    } else if (approved) {
      return {
        approved: true,
        reason: reasons.join('; '),
        requiresConfirmation: true,
        timeoutSeconds: this.AUTO_SEND_TIMEOUT_MS / 1000,
      };
    } else {
      return {
        approved: false,
        reason: reasons.join('; '),
        requiresConfirmation: true,
        timeoutSeconds: 0,
        fallbackAction: 'queue',
      };
    }
  }

  /**
   * Update trust score for a contact based on outcome
   */
  updateTrustScore(
    email: string,
    success: boolean,
    userOverride: boolean
  ): void {
    let score = this.trustScores.get(email);

    if (!score) {
      score = {
        contact: email,
        score: 50, // Start at neutral
        interactions: 0,
        successRate: 0,
        lastInteraction: new Date(),
      };
    }

    score.interactions += 1;
    score.lastInteraction = new Date();

    // Calculate new success rate
    const prevSuccesses = score.successRate * (score.interactions - 1);
    const newSuccesses = success ? prevSuccesses + 1 : prevSuccesses;
    score.successRate = newSuccesses / score.interactions;

    // Adjust score based on success rate and user override
    if (success && !userOverride) {
      // Auto-approved and was correct
      score.score = Math.min(100, score.score + 5);
    } else if (success && userOverride) {
      // User had to fix something
      score.score = Math.max(0, score.score - 2);
    } else {
      // Failed
      score.score = Math.max(0, score.score - 10);
    }

    this.trustScores.set(email, score);
    this.saveTrustScores();
  }

  /**
   * Get trust score for a contact
   */
  getTrustScore(email: string): TrustScore | undefined {
    return this.trustScores.get(email);
  }

  /**
   * Check if confidence is too low
   */
  private isConfidenceTooLow(confidence: ConfidenceLevel): boolean {
    const levels: ConfidenceLevel[] = ['low', 'medium', 'high', 'certain'];
    const threshold = levels.indexOf(this.CONFIDENCE_THRESHOLD);
    const current = levels.indexOf(confidence);
    return current < threshold;
  }

  /**
   * Check if domain is trusted
   */
  private isTrustedDomain(domain: string): boolean {
    // Could be configured per user
    const trustedDomains = ['company.com', 'organization.org'];
    return trustedDomains.some(trusted => domain.endsWith(trusted));
  }

  /**
   * Assess risk level of an action
   */
  private assessActionRisk(action: SchedulingAction): 'low' | 'medium' | 'high' {
    // Declining is low risk
    if (action.type === 'decline') {
      return 'low';
    }

    // Requesting more info is low risk
    if (action.type === 'request_more_info') {
      return 'low';
    }

    // Accepting with no modifications is medium risk
    if (action.type === 'accept' && !action.message) {
      return 'medium';
    }

    // Proposing alternatives with custom message is medium-high risk
    if (action.type === 'propose_alternative' && action.message) {
      return 'medium';
    }

    return 'medium';
  }

  /**
   * Log action for audit trail
   */
  logAction(entry: AuditEntry): void {
    this.auditLog.push(entry);
    this.saveAuditLog();
  }

  /**
   * Get audit log
   */
  getAuditLog(limit?: number): AuditEntry[] {
    if (limit) {
      return this.auditLog.slice(-limit);
    }
    return [...this.auditLog];
  }

  /**
   * Load trust scores from storage
   */
  private loadTrustScores(): void {
    try {
      const stored = localStorage.getItem('ea_trust_scores');
      if (stored) {
        const data = JSON.parse(stored);
        this.trustScores = new Map(Object.entries(data));
      }
    } catch (error) {
      console.error('Failed to load trust scores:', error);
    }
  }

  /**
   * Save trust scores to storage
   */
  private saveTrustScores(): void {
    try {
      const data = Object.fromEntries(this.trustScores);
      localStorage.setItem('ea_trust_scores', JSON.stringify(data));
    } catch (error) {
      console.error('Failed to save trust scores:', error);
    }
  }

  /**
   * Save audit log to storage
   */
  private saveAuditLog(): void {
    try {
      // Only keep last 1000 entries in localStorage
      const toSave = this.auditLog.slice(-1000);
      localStorage.setItem('ea_audit_log', JSON.stringify(toSave));
    } catch (error) {
      console.error('Failed to save audit log:', error);
    }
  }

  /**
   * Update consent settings
   */
  updateConsentSettings(settings: Partial<ConsentSettings>): void {
    this.consentSettings = {
      ...this.consentSettings,
      ...settings,
    };
  }
}

// Create default instance
export const createFastPathEngine = (settings: ConsentSettings) => {
  return new FastPathEngine(settings);
};
