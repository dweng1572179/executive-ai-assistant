/**
 * Core type definitions for Executive AI Assistant services
 * Following the adapter pattern for multi-vendor support
 */

// ============================================================================
// Common Types
// ============================================================================

export type Priority = 'urgent' | 'high' | 'normal' | 'low';
export type ConfidenceLevel = 'certain' | 'high' | 'medium' | 'low';

export interface TimeSlot {
  start: Date;
  end: Date;
  durationMinutes: number;
}

export interface ContactInfo {
  email: string;
  name?: string;
  timezone?: string;
  preferences?: ContactPreferences;
}

export interface ContactPreferences {
  preferredMeetingTimes?: string[]; // e.g., ["2pm-4pm", "morning"]
  preferredLocations?: string[];
  communicationStyle?: 'formal' | 'casual' | 'brief';
  pronouns?: string;
  notes?: string;
}

// ============================================================================
// Email Types
// ============================================================================

export interface Email {
  id: string;
  threadId?: string;
  from: string;
  from_name?: string; // Sender's name (e.g., "John Doe")
  from_email?: string; // Sender's email (e.g., "john@example.com")
  to: string | string[];
  to_email?: string; // Recipient email
  cc?: string[];
  subject: string;
  body: string;
  snippet: string;
  timestamp: Date;
  labels?: string[];
  attachments?: EmailAttachment[];
  inReplyTo?: string;
  references?: string[];
  unread?: boolean;
  classification?: {
    category: string;
    urgency: 'urgent' | 'high' | 'medium' | 'low';
    requires_response: boolean;
    rationale: string;
  };
}

export interface EmailAttachment {
  id: string;
  filename: string;
  mimeType: string;
  size: number;
  url?: string;
}

export interface EmailThread {
  id: string;
  subject: string;
  messages: Email[];
  participants: string[];
  lastActivity: Date;
}

export interface EmailBundle {
  id: string;
  type: 'sender' | 'topic' | 'thread';
  title: string;
  emails: Email[];
  summary?: string;
  actionable: boolean;
}

export interface DraftEmail {
  to: string | string[];
  cc?: string[];
  subject: string;
  body: string;
  inReplyTo?: string;
  threadId?: string;
}

// ============================================================================
// Calendar Types
// ============================================================================

export interface CalendarEvent {
  id: string;
  calendarId: string;
  title: string;
  description?: string;
  location?: string;
  start: Date;
  end: Date;
  attendees?: Attendee[];
  organizer?: ContactInfo;
  status?: 'confirmed' | 'tentative' | 'cancelled';
  recurringEventId?: string;
  conferenceData?: ConferenceData;
  reminders?: Reminder[];
}

export interface Attendee {
  email: string;
  name?: string;
  responseStatus?: 'accepted' | 'declined' | 'tentative' | 'needsAction';
  organizer?: boolean;
  optional?: boolean;
}

export interface ConferenceData {
  type: 'zoom' | 'meet' | 'teams' | 'other';
  url: string;
  id?: string;
  password?: string;
}

export interface Reminder {
  method: 'email' | 'popup' | 'sms';
  minutesBefore: number;
}

export interface CalendarConstraints {
  workingHours?: {
    start: string; // "09:00"
    end: string; // "17:00"
    days: number[]; // 0-6, Sunday=0
  };
  bufferMinutes?: number; // minimum time between meetings
  focusBlocks?: TimeSlot[]; // protected deep work time
  doNotBook?: TimeSlot[]; // hard no-meeting times
  travelTime?: {
    [location: string]: number; // minutes needed to travel
  };
}

// ============================================================================
// Scheduling Types
// ============================================================================

export interface SchedulingRequest {
  id: string;
  emailId: string;
  detectedAt: Date;
  requester: ContactInfo;
  proposedTimes?: TimeSlot[];
  duration?: number; // minutes
  location?: string;
  virtual?: boolean;
  attendees?: string[];
  context?: string; // extracted from email
  confidence: ConfidenceLevel;
  fastPathEligible: boolean;
}

export interface SchedulingProposal {
  id: string;
  requestId: string;
  options: TimeSlot[];
  conflicts: CalendarEvent[];
  recommendation: TimeSlot;
  rationale: string;
  autoApprove: boolean; // fast-path decision
}

export interface SchedulingAction {
  type: 'accept' | 'propose_alternative' | 'decline' | 'request_more_info';
  selectedTime?: TimeSlot;
  alternativeTimes?: TimeSlot[];
  message?: string;
  sendEmail: boolean;
}

// ============================================================================
// Task Types
// ============================================================================

export interface Task {
  id: string;
  title: string;
  description?: string;
  source: 'email' | 'chat' | 'meeting' | 'manual';
  sourceId?: string; // email ID, meeting ID, etc.
  owner?: string;
  dueDate?: Date;
  priority: Priority;
  estimatedMinutes?: number;
  dependencies?: string[]; // task IDs
  status: 'pending' | 'in_progress' | 'completed' | 'cancelled';
  tags?: string[];
  createdAt: Date;
  completedAt?: Date;
}

export interface TaskSchedulingHold {
  taskId: string;
  calendarEventId: string;
  scheduledTime: TimeSlot;
  includesBuffer: boolean;
  includesTravelTime: boolean;
}

// ============================================================================
// Meeting Types
// ============================================================================

export interface MeetingSession {
  id: string;
  platform: 'zoom' | 'meet' | 'teams' | 'other';
  calendarEventId?: string;
  startTime: Date;
  endTime?: Date;
  participants: string[];
  transcript?: MeetingTranscript;
  notes?: MeetingNotes;
  recordings?: MeetingRecording[];
}

export interface MeetingTranscript {
  segments: TranscriptSegment[];
  speakers: Speaker[];
  language: string;
}

export interface TranscriptSegment {
  id: string;
  speaker: string;
  text: string;
  timestamp: number; // seconds from start
  confidence: number;
}

export interface Speaker {
  id: string;
  name?: string;
  email?: string;
}

export interface MeetingNotes {
  summary: string;
  keyPoints: string[];
  decisions: Decision[];
  actionItems: ActionItem[];
  nextSteps: string[];
  attendees: string[];
}

export interface Decision {
  id: string;
  description: string;
  decidedBy?: string;
  timestamp: Date;
}

export interface ActionItem {
  id: string;
  description: string;
  owner?: string;
  dueDate?: Date;
  priority: Priority;
  completed: boolean;
}

export interface MeetingRecording {
  id: string;
  url: string;
  durationSeconds: number;
  format: string;
}

// ============================================================================
// Priority & Intelligence Types
// ============================================================================

export interface PrioritySignal {
  type: 'sender_importance' | 'dollar_value' | 'deadline' | 'time_to_impact' | 'calendar_fragmentation' | 'user_goal';
  value: number; // 0-1 normalized score
  weight: number; // importance of this signal
  rationale: string;
}

export interface PriorityScore {
  overall: number; // 0-100
  signals: PrioritySignal[];
  recommendation: 'act_now' | 'schedule_today' | 'schedule_this_week' | 'backlog' | 'delegate' | 'decline';
  reasoning: string;
}

export interface DailyPlan {
  date: Date;
  objectives: Objective[];
  timeboxedTasks: TaskSchedulingHold[];
  meetings: CalendarEvent[];
  bufferTime: TimeSlot[];
  focusBlocks: TimeSlot[];
  suggestedActions: SuggestedAction[];
}

export interface Objective {
  id: string;
  title: string;
  priority: Priority;
  progress: number; // 0-100
  tasks: string[]; // task IDs
  deadline?: Date;
}

export interface SuggestedAction {
  id: string;
  type: 'email' | 'meeting' | 'task' | 'calendar' | 'document';
  title: string;
  description: string;
  priority: Priority;
  estimatedMinutes: number;
  rationale: string;
  actions: ActionButton[];
}

export interface ActionButton {
  label: string;
  type: 'primary' | 'secondary' | 'tertiary';
  action: () => void | Promise<void>;
  disabled?: boolean;
}

// ============================================================================
// Policy & Audit Types
// ============================================================================

export interface ConsentSettings {
  emailAutoSend: 'never' | 'trusted' | 'always';
  meetingRecording: 'off' | 'ask' | 'on';
  dataRetention: 'zero' | '30days' | 'forever';
  onDeviceSpeech: boolean;
  shareAnalytics: boolean;
}

export interface TrustScore {
  contact: string;
  score: number; // 0-100
  interactions: number;
  successRate: number; // % of auto-approved actions that were correct
  lastInteraction: Date;
  domain?: string;
}

export interface AuditEntry {
  id: string;
  timestamp: Date;
  actor: 'user' | 'ai-assistant' | 'system';
  action: string;
  targets: string[];
  rationale: string;
  before?: any;
  after?: any;
  result: 'success' | 'failure' | 'pending';
  userConfirmed?: boolean;
  confidence?: ConfidenceLevel;
}

// ============================================================================
// Business Data Types
// ============================================================================

export interface KPI {
  id: string;
  name: string;
  value: number;
  unit: string;
  change: number; // % change
  trend: 'up' | 'down' | 'stable';
  lastUpdated: Date;
}

export interface BusinessDelta {
  id: string;
  type: 'refund_spike' | 'inventory_low' | 'churn_risk' | 'pipeline_stall' | 'support_surge';
  severity: 'critical' | 'high' | 'medium' | 'low';
  title: string;
  description: string;
  affectedCount: number;
  suggestedActions: SuggestedAction[];
  detectedAt: Date;
}

export interface CRMContact {
  id: string;
  email: string;
  name: string;
  company?: string;
  role?: string;
  value?: number; // lifetime value
  stage?: string; // pipeline stage
  lastContact?: Date;
  nextAction?: string;
  tags?: string[];
}

// ============================================================================
// Feature Flags
// ============================================================================

export interface FeatureFlags {
  calendar_fast_path: boolean;
  inbox_action_extraction: boolean;
  meeting_overlay_live_prompts: boolean;
  business_data_kpi_dashboard: boolean;
  autoschedule_tasks_to_calendar: boolean;
  zero_retention_mode: boolean;
  on_device_speech: boolean;
}

export const DEFAULT_FEATURE_FLAGS: FeatureFlags = {
  calendar_fast_path: false, // start conservative
  inbox_action_extraction: true,
  meeting_overlay_live_prompts: false, // privacy-sensitive
  business_data_kpi_dashboard: false, // not implemented yet
  autoschedule_tasks_to_calendar: false,
  zero_retention_mode: false,
  on_device_speech: false, // requires Whisper.cpp integration
};

// ============================================================================
// Adapter Interfaces
// ============================================================================

/**
 * Email Filter for querying emails
 */
export interface EmailFilter {
  from?: string;
  to?: string;
  subject?: string;
  labels?: string[];
  hasAttachment?: boolean;
  isUnread?: boolean;
  afterDate?: Date;
  beforeDate?: Date;
  limit?: number;
}

/**
 * Email Draft for composing emails
 */
export interface EmailDraft {
  to: string | string[];
  cc?: string | string[];
  bcc?: string | string[];
  subject: string;
  body: string;
  inReplyTo?: string;
  threadId?: string;
  attachments?: File[];
}

/**
 * Email Adapter Interface
 * Implemented by Gmail, Outlook, etc.
 */
export interface EmailAdapter {
  readonly name: string;

  // Connection management
  connect(): Promise<boolean>;

  // Email operations
  fetchEmails(filter?: EmailFilter): Promise<Email[]>;
  sendEmail(draft: EmailDraft): Promise<void>;
  archiveEmail(emailId: string): Promise<void>;
  deleteEmail(emailId: string): Promise<void>;
  modifyLabels(
    emailId: string,
    addLabels: string[],
    removeLabels: string[]
  ): Promise<void>;
}

/**
 * Calendar Date Range for querying events
 */
export interface DateRange {
  start: Date;
  end: Date;
}

/**
 * Calendar Event Draft for creating events
 */
export interface EventDraft {
  calendarId?: string;
  title: string;
  description?: string;
  location?: string;
  start: Date;
  end: Date;
  attendees?: Attendee[];
  conferenceData?: ConferenceData;
  reminders?: Reminder[];
}

/**
 * Calendar Adapter Interface
 * Implemented by Google Calendar, Outlook Calendar, etc.
 */
export interface CalendarAdapter {
  readonly name: string;

  // Connection management
  connect(): Promise<boolean>;

  // Calendar operations
  fetchEvents(range: DateRange, calendarId?: string): Promise<CalendarEvent[]>;
  createEvent(event: EventDraft): Promise<CalendarEvent>;
  updateEvent(
    eventId: string,
    changes: Partial<EventDraft>
  ): Promise<CalendarEvent>;
  deleteEvent(eventId: string): Promise<void>;

  // Conflict checking
  checkConflicts(proposedTime: TimeSlot): Promise<CalendarEvent[]>;

  // Calendar management
  listCalendars(): Promise<Calendar[]>;
}

/**
 * Calendar metadata
 */
export interface Calendar {
  id: string;
  name: string;
  description?: string;
  primary: boolean;
  accessRole: 'owner' | 'writer' | 'reader';
  backgroundColor?: string;
}
