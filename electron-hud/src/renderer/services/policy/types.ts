/**
 * Policy Service Type Definitions
 *
 * Types for consent, audit, privacy, and PII redaction
 */

export type ConsentResult = 'granted' | 'denied' | 'ask' | 'not_required';

export type ActionType =
  | 'send_email'
  | 'delete_email'
  | 'archive_email'
  | 'create_calendar_event'
  | 'update_calendar_event'
  | 'delete_calendar_event'
  | 'start_transcription'
  | 'capture_meeting_notes'
  | 'access_crm_data'
  | 'access_docs'
  | 'access_slack';

export type ActionCategory = 'email' | 'calendar' | 'meeting' | 'data_access';

export interface Action {
  type: ActionType;
  category: ActionCategory;
  targets: string[];
  description: string;
  metadata?: Record<string, unknown>;
}

export interface ConsentPolicy {
  send_emails: 'always_ask' | 'ask_unless_trusted' | 'auto_approve';
  delete_emails: 'always_ask' | 'auto_approve';
  calendar_changes: 'always_ask' | 'ask_unless_trivial' | 'auto_approve';
  meeting_transcription: 'always_ask' | 'auto_approve';
  data_access: 'always_ask' | 'auto_approve';
}

export interface TrustedContact {
  email: string;
  trustScore: number; // 0-100
  autoApproveActions: ActionType[];
  addedAt: Date;
}

export interface AuditEntry {
  id: string;
  timestamp: Date;
  actor: 'user' | 'system' | 'ai';
  action: ActionType;
  targets: string[];
  rationale: string;
  before?: Record<string, unknown>;
  after?: Record<string, unknown>;
  result: 'success' | 'failure' | 'denied' | 'pending';
  metadata?: Record<string, unknown>;
}

export interface AuditFilters {
  startDate?: Date;
  endDate?: Date;
  actor?: AuditEntry['actor'];
  action?: ActionType;
  category?: ActionCategory;
  result?: AuditEntry['result'];
  searchText?: string;
}

export interface PrivacyMode {
  mode: 'normal' | 'zero_retention';
  piiRedaction: boolean;
  localOnly: boolean;
  cloudFallbackAllowed: boolean;
}

export interface PIIPattern {
  name: string;
  pattern: RegExp;
  replacement: string;
  category: 'ssn' | 'credit_card' | 'api_key' | 'password' | 'email' | 'phone' | 'custom';
}

export interface ConsentRequest {
  id: string;
  action: Action;
  timestamp: Date;
  requiresExplicitConsent: boolean;
  warning?: string;
}

export interface ConsentResponse {
  requestId: string;
  granted: boolean;
  rememberChoice?: boolean;
  timestamp: Date;
}
