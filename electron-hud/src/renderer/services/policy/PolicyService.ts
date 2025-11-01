/**
 * Policy Service
 *
 * Central service for consent management, privacy controls, and audit logging.
 * Enforces confirmation policies before sensitive actions.
 */

import type {
  ConsentResult,
  ConsentPolicy,
  TrustedContact,
  Action,
  ConsentRequest,
  ConsentResponse,
  PrivacyMode,
} from './types';
import { auditLogger } from './AuditLogger';
import { redactionEngine } from './RedactionEngine';
import { featureFlagsService } from '../config/FeatureFlagsService';

const STORAGE_KEY_POLICY = 'executive_assistant_consent_policy';
const STORAGE_KEY_TRUSTED = 'executive_assistant_trusted_contacts';
const STORAGE_KEY_PRIVACY = 'executive_assistant_privacy_mode';

const DEFAULT_POLICY: ConsentPolicy = {
  send_emails: 'ask_unless_trusted',
  delete_emails: 'always_ask',
  calendar_changes: 'ask_unless_trivial',
  meeting_transcription: 'always_ask',
  data_access: 'auto_approve',
};

const DEFAULT_PRIVACY_MODE: PrivacyMode = {
  mode: 'normal',
  piiRedaction: true,
  localOnly: false,
  cloudFallbackAllowed: true,
};

class PolicyService {
  private policy: ConsentPolicy;
  private trustedContacts: Map<string, TrustedContact>;
  private privacyMode: PrivacyMode;
  private pendingRequests: Map<string, ConsentRequest>;
  private listeners: Set<(request: ConsentRequest) => void>;

  constructor() {
    this.policy = this.loadPolicy();
    this.trustedContacts = this.loadTrustedContacts();
    this.privacyMode = this.loadPrivacyMode();
    this.pendingRequests = new Map();
    this.listeners = new Set();
  }

  /**
   * Load consent policy from localStorage
   */
  private loadPolicy(): ConsentPolicy {
    try {
      const stored = localStorage.getItem(STORAGE_KEY_POLICY);
      if (stored) {
        return { ...DEFAULT_POLICY, ...JSON.parse(stored) };
      }
    } catch (error) {
      console.error('[PolicyService] Error loading policy:', error);
    }
    return { ...DEFAULT_POLICY };
  }

  /**
   * Save consent policy to localStorage
   */
  private savePolicy(): void {
    try {
      localStorage.setItem(STORAGE_KEY_POLICY, JSON.stringify(this.policy));
    } catch (error) {
      console.error('[PolicyService] Error saving policy:', error);
    }
  }

  /**
   * Load trusted contacts from localStorage
   */
  private loadTrustedContacts(): Map<string, TrustedContact> {
    try {
      const stored = localStorage.getItem(STORAGE_KEY_TRUSTED);
      if (stored) {
        const contacts: TrustedContact[] = JSON.parse(stored);
        return new Map(contacts.map((c) => [c.email.toLowerCase(), c]));
      }
    } catch (error) {
      console.error('[PolicyService] Error loading trusted contacts:', error);
    }
    return new Map();
  }

  /**
   * Save trusted contacts to localStorage
   */
  private saveTrustedContacts(): void {
    try {
      const contacts = Array.from(this.trustedContacts.values());
      localStorage.setItem(STORAGE_KEY_TRUSTED, JSON.stringify(contacts));
    } catch (error) {
      console.error('[PolicyService] Error saving trusted contacts:', error);
    }
  }

  /**
   * Load privacy mode from localStorage
   */
  private loadPrivacyMode(): PrivacyMode {
    try {
      const stored = localStorage.getItem(STORAGE_KEY_PRIVACY);
      if (stored) {
        return { ...DEFAULT_PRIVACY_MODE, ...JSON.parse(stored) };
      }
    } catch (error) {
      console.error('[PolicyService] Error loading privacy mode:', error);
    }

    // Check feature flags for zero-retention mode
    if (featureFlagsService.isEnabled('zero_retention_mode')) {
      return {
        mode: 'zero_retention',
        piiRedaction: true,
        localOnly: true,
        cloudFallbackAllowed: false,
      };
    }

    return { ...DEFAULT_PRIVACY_MODE };
  }

  /**
   * Save privacy mode to localStorage
   */
  private savePrivacyMode(): void {
    try {
      localStorage.setItem(STORAGE_KEY_PRIVACY, JSON.stringify(this.privacyMode));
    } catch (error) {
      console.error('[PolicyService] Error saving privacy mode:', error);
    }
  }

  /**
   * Check if consent is required for an action
   */
  async checkConsent(action: Action): Promise<ConsentResult> {
    // Check if audit logging is enabled
    if (featureFlagsService.isEnabled('audit_logging')) {
      await auditLogger.log({
        actor: 'system',
        action: action.type,
        targets: action.targets,
        rationale: `Checking consent for: ${action.description}`,
        result: 'pending',
      });
    }

    // Check policy based on action type
    switch (action.type) {
      case 'send_email':
        return this.checkEmailSendConsent(action);

      case 'delete_email':
        return this.policy.delete_emails === 'always_ask' ? 'ask' : 'granted';

      case 'archive_email':
        return 'granted'; // Archiving is generally safe

      case 'create_calendar_event':
      case 'update_calendar_event':
        return this.checkCalendarConsent(action);

      case 'delete_calendar_event':
        return this.policy.calendar_changes === 'always_ask' ? 'ask' : 'granted';

      case 'start_transcription':
        return this.checkTranscriptionConsent(action);

      case 'capture_meeting_notes':
        return 'granted'; // User-initiated

      case 'access_crm_data':
      case 'access_docs':
      case 'access_slack':
        return this.policy.data_access === 'always_ask' ? 'ask' : 'granted';

      default:
        return 'ask'; // Default to asking
    }
  }

  /**
   * Check consent for sending emails
   */
  private checkEmailSendConsent(action: Action): ConsentResult {
    const recipientEmail = action.targets[0]; // First target is recipient

    if (this.policy.send_emails === 'auto_approve') {
      return 'granted';
    }

    if (this.policy.send_emails === 'ask_unless_trusted') {
      const contact = this.trustedContacts.get(recipientEmail.toLowerCase());
      if (contact && contact.autoApproveActions.includes('send_email')) {
        // Trusted contact with high trust score
        if (contact.trustScore >= 70) {
          return 'granted';
        }
      }
    }

    return 'ask';
  }

  /**
   * Check consent for calendar changes
   */
  private checkCalendarConsent(action: Action): ConsentResult {
    if (this.policy.calendar_changes === 'auto_approve') {
      return 'granted';
    }

    if (this.policy.calendar_changes === 'ask_unless_trivial') {
      // Trivial changes: <15min time shift, no attendee changes
      const isTrivial = action.metadata?.trivial === true;
      if (isTrivial) {
        return 'granted';
      }
    }

    return 'ask';
  }

  /**
   * Check consent for meeting transcription
   */
  private checkTranscriptionConsent(action: Action): ConsentResult {
    // Always ask for transcription (enterprise safety requirement)
    return 'ask';
  }

  /**
   * Request confirmation from user
   */
  async requestConfirmation(action: Action): Promise<boolean> {
    const consentResult = await this.checkConsent(action);

    if (consentResult === 'granted') {
      // Auto-approved, log and proceed
      await this.logAction(action, 'success', 'Auto-approved by policy');
      return true;
    }

    if (consentResult === 'denied') {
      await this.logAction(action, 'denied', 'Denied by policy');
      return false;
    }

    // Need to ask user - create pending request
    const request: ConsentRequest = {
      id: this.generateRequestId(),
      action,
      timestamp: new Date(),
      requiresExplicitConsent: action.type === 'start_transcription',
      warning: this.getActionWarning(action),
    };

    this.pendingRequests.set(request.id, request);

    // Notify listeners (UI components)
    this.notifyListeners(request);

    // Return false for now - UI will call respondToConsent when user decides
    return false;
  }

  /**
   * User responds to consent request
   */
  async respondToConsent(response: ConsentResponse): Promise<void> {
    const request = this.pendingRequests.get(response.requestId);
    if (!request) {
      console.warn('[PolicyService] Unknown consent request:', response.requestId);
      return;
    }

    this.pendingRequests.delete(response.requestId);

    // Log the decision
    await this.logAction(
      request.action,
      response.granted ? 'success' : 'denied',
      response.granted ? 'User approved' : 'User denied'
    );

    // Remember choice if requested
    if (response.rememberChoice && response.granted) {
      await this.rememberApproval(request.action);
    }
  }

  /**
   * Remember user approval for future similar actions
   */
  private async rememberApproval(action: Action): Promise<void> {
    if (action.type === 'send_email' && action.targets.length > 0) {
      const email = action.targets[0].toLowerCase();
      const existing = this.trustedContacts.get(email);

      if (existing) {
        // Increase trust score
        existing.trustScore = Math.min(100, existing.trustScore + 10);
        if (!existing.autoApproveActions.includes(action.type)) {
          existing.autoApproveActions.push(action.type);
        }
      } else {
        // Add new trusted contact
        this.trustedContacts.set(email, {
          email,
          trustScore: 70,
          autoApproveActions: [action.type],
          addedAt: new Date(),
        });
      }

      this.saveTrustedContacts();
    }
  }

  /**
   * Get warning message for action
   */
  private getActionWarning(action: Action): string | undefined {
    switch (action.type) {
      case 'delete_email':
        return 'This action cannot be undone.';
      case 'start_transcription':
        return 'All participants must consent to being recorded.';
      case 'delete_calendar_event':
        return 'This will notify all attendees of cancellation.';
      default:
        return undefined;
    }
  }

  /**
   * Log action to audit trail
   */
  private async logAction(
    action: Action,
    result: 'success' | 'failure' | 'denied',
    rationale: string
  ): Promise<void> {
    if (!featureFlagsService.isEnabled('audit_logging')) {
      return;
    }

    await auditLogger.log({
      actor: 'user',
      action: action.type,
      targets: action.targets,
      rationale,
      result,
      metadata: action.metadata,
    });
  }

  /**
   * Generate unique request ID
   */
  private generateRequestId(): string {
    return `req-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Subscribe to consent requests
   */
  subscribe(listener: (request: ConsentRequest) => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /**
   * Notify all listeners of new consent request
   */
  private notifyListeners(request: ConsentRequest): void {
    this.listeners.forEach((listener) => listener(request));
  }

  /**
   * Get current consent policy
   */
  getPolicy(): ConsentPolicy {
    return { ...this.policy };
  }

  /**
   * Update consent policy
   */
  setPolicy(policy: Partial<ConsentPolicy>): void {
    this.policy = { ...this.policy, ...policy };
    this.savePolicy();
  }

  /**
   * Get trusted contacts
   */
  getTrustedContacts(): TrustedContact[] {
    return Array.from(this.trustedContacts.values());
  }

  /**
   * Add trusted contact
   */
  addTrustedContact(contact: TrustedContact): void {
    this.trustedContacts.set(contact.email.toLowerCase(), contact);
    this.saveTrustedContacts();
  }

  /**
   * Remove trusted contact
   */
  removeTrustedContact(email: string): void {
    this.trustedContacts.delete(email.toLowerCase());
    this.saveTrustedContacts();
  }

  /**
   * Get privacy mode
   */
  getPrivacyMode(): PrivacyMode {
    return { ...this.privacyMode };
  }

  /**
   * Set privacy mode
   */
  setPrivacyMode(mode: Partial<PrivacyMode>): void {
    this.privacyMode = { ...this.privacyMode, ...mode };
    this.savePrivacyMode();
  }

  /**
   * Redact PII from text
   */
  redactPII(text: string): string {
    if (!this.privacyMode.piiRedaction) {
      return text;
    }
    return redactionEngine.redact(text);
  }
}

// Singleton instance
export const policyService = new PolicyService();

// Export the class for testing
export { PolicyService };
