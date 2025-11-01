/**
 * Feature Flags Service
 *
 * Controls rollout of features with localStorage persistence.
 * Enables safe gradual deployment and A/B testing.
 */

export interface FeatureFlags {
  // M1: Scheduling & Calendar
  calendar_fast_path: boolean;
  calendar_weekly_audit: boolean;
  multi_calendar_support: boolean;

  // M2: Inbox Command
  inbox_action_extraction: boolean;
  inbox_draft_in_voice: boolean;
  inbox_relationship_memory: boolean;

  // M3: Meeting Overlay
  meeting_overlay_live_prompts: boolean;
  meeting_live_transcription: boolean;
  meeting_pre_briefs: boolean;
  meeting_post_notes: boolean;

  // M4: Business Data Hub
  business_data_kpi_dashboard: boolean;
  business_data_crm_integration: boolean;
  business_data_docs_search: boolean;
  business_data_comms_integration: boolean;

  // M5: Priority & Planning
  autoschedule_tasks_to_calendar: boolean;
  priority_engine_advanced: boolean;
  morning_brief_enhanced: boolean;
  end_of_day_rollover: boolean;

  // F: Safety & Trust
  zero_retention_mode: boolean;
  on_device_speech: boolean;
  audit_logging: boolean;
  pii_redaction: boolean;

  // Dev & Testing
  demo_mode: boolean;
  debug_logging: boolean;
}

export type FeatureFlagKey = keyof FeatureFlags;

export interface FeatureFlagMetadata {
  name: string;
  description: string;
  category: 'scheduling' | 'inbox' | 'meeting' | 'business' | 'priority' | 'safety' | 'dev';
  requiresRestart?: boolean;
  dependencies?: FeatureFlagKey[];
  betaWarning?: string;
}

const FEATURE_FLAG_METADATA: Record<FeatureFlagKey, FeatureFlagMetadata> = {
  // Scheduling & Calendar
  calendar_fast_path: {
    name: 'Fast-Path Scheduling',
    description: 'Auto-send meeting reschedules in <60s for trusted contacts',
    category: 'scheduling',
  },
  calendar_weekly_audit: {
    name: 'Weekly Calendar Audit',
    description: 'Automated calendar hygiene checks every Sunday',
    category: 'scheduling',
  },
  multi_calendar_support: {
    name: 'Multi-Calendar Support',
    description: 'Manage work + personal calendars simultaneously',
    category: 'scheduling',
    requiresRestart: true,
  },

  // Inbox Command
  inbox_action_extraction: {
    name: 'Action Extraction',
    description: 'Automatically extract tasks from emails',
    category: 'inbox',
  },
  inbox_draft_in_voice: {
    name: 'Draft-in-Voice',
    description: 'Compose email drafts using voice input',
    category: 'inbox',
    dependencies: ['on_device_speech'],
  },
  inbox_relationship_memory: {
    name: 'Relationship Memory',
    description: 'Learn and remember per-contact preferences',
    category: 'inbox',
  },

  // Meeting Overlay
  meeting_overlay_live_prompts: {
    name: 'Live Meeting Prompts',
    description: 'AI-powered "what to say" suggestions during meetings',
    category: 'meeting',
    betaWarning: 'Beta: May require meeting window permissions',
  },
  meeting_live_transcription: {
    name: 'Live Transcription',
    description: 'Real-time speech-to-text during meetings',
    category: 'meeting',
    dependencies: ['on_device_speech'],
    betaWarning: 'Requires explicit consent from all participants',
  },
  meeting_pre_briefs: {
    name: 'Pre-Meeting Briefs',
    description: 'Context, attendee bios, and open issues before meetings',
    category: 'meeting',
  },
  meeting_post_notes: {
    name: 'Post-Meeting Notes',
    description: 'Structured meeting summaries with action items',
    category: 'meeting',
  },

  // Business Data Hub
  business_data_kpi_dashboard: {
    name: 'KPI Dashboard',
    description: 'Live business metrics from Shopify, Stripe, HubSpot',
    category: 'business',
  },
  business_data_crm_integration: {
    name: 'CRM Integration',
    description: 'Connect HubSpot, Salesforce for deal/contact data',
    category: 'business',
    requiresRestart: true,
  },
  business_data_docs_search: {
    name: 'Docs Search',
    description: 'Search across Notion, Google Drive, Dropbox',
    category: 'business',
  },
  business_data_comms_integration: {
    name: 'Communications Integration',
    description: 'Pull mentions from Slack, Teams, Discord',
    category: 'business',
    requiresRestart: true,
  },

  // Priority & Planning
  autoschedule_tasks_to_calendar: {
    name: 'Auto-Schedule Tasks',
    description: 'Automatically block calendar time for tasks',
    category: 'priority',
  },
  priority_engine_advanced: {
    name: 'Advanced Priority Scoring',
    description: '6-signal priority engine with ML',
    category: 'priority',
    betaWarning: 'Beta: Learning from your behavior',
  },
  morning_brief_enhanced: {
    name: 'Enhanced Morning Brief',
    description: 'CRM updates, market data, and timebox plans',
    category: 'priority',
  },
  end_of_day_rollover: {
    name: 'End-of-Day Rollover',
    description: 'Daily review and tomorrow planning at 5:30 PM',
    category: 'priority',
  },

  // Safety & Trust
  zero_retention_mode: {
    name: 'Zero-Retention Mode',
    description: 'Never store raw email/meeting data; process on-device only',
    category: 'safety',
    requiresRestart: true,
    betaWarning: 'May reduce AI quality; no cloud fallback',
  },
  on_device_speech: {
    name: 'On-Device Speech',
    description: 'Use local Whisper model for speech-to-text',
    category: 'safety',
    requiresRestart: true,
  },
  audit_logging: {
    name: 'Audit Logging',
    description: 'Log all actions to local database',
    category: 'safety',
  },
  pii_redaction: {
    name: 'PII Redaction',
    description: 'Automatically redact SSN, credit cards, API keys from logs',
    category: 'safety',
  },

  // Dev & Testing
  demo_mode: {
    name: 'Demo Mode',
    description: 'Use mock data instead of real APIs',
    category: 'dev',
  },
  debug_logging: {
    name: 'Debug Logging',
    description: 'Verbose console logging for troubleshooting',
    category: 'dev',
  },
};

const DEFAULT_FLAGS: FeatureFlags = {
  // Start with safe defaults (mostly disabled)
  calendar_fast_path: false,
  calendar_weekly_audit: false,
  multi_calendar_support: false,

  inbox_action_extraction: true,  // Safe to enable
  inbox_draft_in_voice: false,
  inbox_relationship_memory: false,

  meeting_overlay_live_prompts: false,
  meeting_live_transcription: false,
  meeting_pre_briefs: true,  // Safe to enable
  meeting_post_notes: false,

  business_data_kpi_dashboard: true,  // Demo mode safe
  business_data_crm_integration: false,
  business_data_docs_search: false,
  business_data_comms_integration: false,

  autoschedule_tasks_to_calendar: false,
  priority_engine_advanced: false,
  morning_brief_enhanced: true,  // Safe to enable
  end_of_day_rollover: false,

  zero_retention_mode: false,
  on_device_speech: false,
  audit_logging: true,  // Always log for debugging
  pii_redaction: true,  // Always redact for safety

  demo_mode: true,  // Start in demo mode
  debug_logging: false,
};

const STORAGE_KEY = 'executive_assistant_feature_flags';

class FeatureFlagsService {
  private flags: FeatureFlags;
  private listeners: Set<(flags: FeatureFlags) => void> = new Set();

  constructor() {
    this.flags = this.loadFlags();
  }

  /**
   * Load flags from localStorage, merging with defaults
   */
  private loadFlags(): FeatureFlags {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        // Merge with defaults to handle new flags
        return { ...DEFAULT_FLAGS, ...parsed };
      }
    } catch (error) {
      console.error('[FeatureFlags] Error loading flags:', error);
    }
    return { ...DEFAULT_FLAGS };
  }

  /**
   * Save flags to localStorage
   */
  private saveFlags(): void {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.flags));
      this.notifyListeners();
    } catch (error) {
      console.error('[FeatureFlags] Error saving flags:', error);
    }
  }

  /**
   * Get all feature flags
   */
  getFlags(): FeatureFlags {
    return { ...this.flags };
  }

  /**
   * Get a specific flag value
   */
  isEnabled(key: FeatureFlagKey): boolean {
    return this.flags[key] ?? false;
  }

  /**
   * Toggle a feature flag
   */
  toggleFlag(key: FeatureFlagKey): void {
    this.flags[key] = !this.flags[key];

    // Check dependencies
    const metadata = FEATURE_FLAG_METADATA[key];
    if (this.flags[key] && metadata.dependencies) {
      // Auto-enable dependencies
      for (const dep of metadata.dependencies) {
        if (!this.flags[dep]) {
          console.log(`[FeatureFlags] Auto-enabling dependency: ${dep}`);
          this.flags[dep] = true;
        }
      }
    }

    this.saveFlags();

    if (metadata.requiresRestart) {
      console.warn(`[FeatureFlags] ${metadata.name} requires app restart`);
    }
  }

  /**
   * Set a specific flag value
   */
  setFlag(key: FeatureFlagKey, value: boolean): void {
    if (this.flags[key] !== value) {
      this.flags[key] = value;
      this.saveFlags();
    }
  }

  /**
   * Set multiple flags at once
   */
  setFlags(updates: Partial<FeatureFlags>): void {
    let changed = false;
    for (const [key, value] of Object.entries(updates)) {
      if (this.flags[key as FeatureFlagKey] !== value) {
        this.flags[key as FeatureFlagKey] = value as boolean;
        changed = true;
      }
    }
    if (changed) {
      this.saveFlags();
    }
  }

  /**
   * Reset all flags to defaults
   */
  resetToDefaults(): void {
    this.flags = { ...DEFAULT_FLAGS };
    this.saveFlags();
  }

  /**
   * Get metadata for a flag
   */
  getMetadata(key: FeatureFlagKey): FeatureFlagMetadata {
    return FEATURE_FLAG_METADATA[key];
  }

  /**
   * Get all metadata
   */
  getAllMetadata(): Record<FeatureFlagKey, FeatureFlagMetadata> {
    return { ...FEATURE_FLAG_METADATA };
  }

  /**
   * Get flags by category
   */
  getFlagsByCategory(category: FeatureFlagMetadata['category']): FeatureFlagKey[] {
    return Object.entries(FEATURE_FLAG_METADATA)
      .filter(([_, meta]) => meta.category === category)
      .map(([key]) => key as FeatureFlagKey);
  }

  /**
   * Subscribe to flag changes
   */
  subscribe(listener: (flags: FeatureFlags) => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /**
   * Notify all listeners of flag changes
   */
  private notifyListeners(): void {
    const flags = this.getFlags();
    this.listeners.forEach(listener => listener(flags));
  }

  /**
   * Export flags as JSON for backup
   */
  export(): string {
    return JSON.stringify(this.flags, null, 2);
  }

  /**
   * Import flags from JSON
   */
  import(json: string): void {
    try {
      const imported = JSON.parse(json);
      this.flags = { ...DEFAULT_FLAGS, ...imported };
      this.saveFlags();
    } catch (error) {
      console.error('[FeatureFlags] Error importing flags:', error);
      throw new Error('Invalid feature flags JSON');
    }
  }
}

// Singleton instance
export const featureFlagsService = new FeatureFlagsService();
