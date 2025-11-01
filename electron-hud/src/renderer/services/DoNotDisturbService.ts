/**
 * Do-Not-Disturb Service (NON-AI, RULE-BASED)
 *
 * Smart notification filtering based on:
 * - Work hours (9am-6pm default)
 * - Calendar events (in meeting = suppress)
 * - Manual DND mode
 * - Focus sessions
 *
 * NO AI CALLS - Pure rule-based logic for cost efficiency
 */

export type DNDMode = 'off' | 'work-hours' | 'meetings-only' | 'focus-mode' | 'full';

export interface DNDSettings {
  mode: DNDMode;
  workHoursStart: number; // 0-23
  workHoursEnd: number; // 0-23
  allowCriticalOnly: boolean; // Allow urgent notifications even in DND
  manualUntil?: Date; // Manual DND until specific time
}

export interface DNDStatus {
  isActive: boolean;
  reason: string;
  allowedTypes: string[]; // Which notification types are allowed
}

const STORAGE_KEY = 'dnd_settings';

class DoNotDisturbServiceClass {
  private settings: DNDSettings;

  constructor() {
    this.settings = this.loadSettings();
  }

  /**
   * Load DND settings from localStorage
   */
  private loadSettings(): DNDSettings {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      try {
        return JSON.parse(stored);
      } catch (e) {
        console.error('[DND] Error parsing settings:', e);
      }
    }

    // Default settings
    return {
      mode: 'work-hours',
      workHoursStart: 9,
      workHoursEnd: 18,
      allowCriticalOnly: true,
    };
  }

  /**
   * Save settings to localStorage
   */
  private saveSettings(): void {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(this.settings));
  }

  /**
   * Get current DND status (RULE-BASED, NO AI)
   */
  getDNDStatus(): DNDStatus {
    const now = new Date();
    const hour = now.getHours();

    // Check manual DND
    if (this.settings.manualUntil && now < this.settings.manualUntil) {
      return {
        isActive: true,
        reason: `Manual DND until ${this.settings.manualUntil.toLocaleTimeString()}`,
        allowedTypes: this.settings.allowCriticalOnly ? ['critical'] : [],
      };
    }

    // Check mode-specific rules
    switch (this.settings.mode) {
      case 'off':
        return {
          isActive: false,
          reason: 'DND disabled',
          allowedTypes: ['all'],
        };

      case 'work-hours':
        // Active OUTSIDE work hours
        if (hour < this.settings.workHoursStart || hour >= this.settings.workHoursEnd) {
          return {
            isActive: true,
            reason: 'Outside work hours',
            allowedTypes: this.settings.allowCriticalOnly ? ['critical'] : [],
          };
        }
        return {
          isActive: false,
          reason: 'Within work hours',
          allowedTypes: ['all'],
        };

      case 'meetings-only':
        // Would check calendar here (mock for now)
        // In real implementation, integrate with calendar API
        return {
          isActive: false, // Placeholder
          reason: 'No active meeting',
          allowedTypes: ['all'],
        };

      case 'focus-mode':
        return {
          isActive: true,
          reason: 'Focus mode active',
          allowedTypes: this.settings.allowCriticalOnly ? ['critical'] : [],
        };

      case 'full':
        return {
          isActive: true,
          reason: 'Full DND mode',
          allowedTypes: [], // Block ALL notifications
        };

      default:
        return {
          isActive: false,
          reason: 'Unknown mode',
          allowedTypes: ['all'],
        };
    }
  }

  /**
   * Check if a notification should be shown (RULE-BASED)
   */
  shouldShowNotification(urgency: 'urgent' | 'high' | 'medium' | 'low'): boolean {
    const status = this.getDNDStatus();

    if (!status.isActive) {
      return true; // DND not active, show all
    }

    // DND is active - check allowed types
    if (status.allowedTypes.includes('all')) {
      return true;
    }

    if (status.allowedTypes.includes('critical') && urgency === 'urgent') {
      return true; // Allow critical notifications
    }

    return false; // Suppress notification
  }

  /**
   * Set DND mode
   */
  setMode(mode: DNDMode): void {
    this.settings.mode = mode;
    this.saveSettings();
    console.log(`[DND] Mode set to: ${mode}`);
  }

  /**
   * Set manual DND for a duration (in minutes)
   */
  setManualDND(minutes: number): void {
    const until = new Date(Date.now() + minutes * 60 * 1000);
    this.settings.manualUntil = until;
    this.saveSettings();
    console.log(`[DND] Manual DND set until ${until.toLocaleTimeString()}`);
  }

  /**
   * Clear manual DND
   */
  clearManualDND(): void {
    this.settings.manualUntil = undefined;
    this.saveSettings();
    console.log('[DND] Manual DND cleared');
  }

  /**
   * Set work hours
   */
  setWorkHours(start: number, end: number): void {
    this.settings.workHoursStart = start;
    this.settings.workHoursEnd = end;
    this.saveSettings();
    console.log(`[DND] Work hours set: ${start}:00 - ${end}:00`);
  }

  /**
   * Toggle critical-only notifications
   */
  setAllowCriticalOnly(allow: boolean): void {
    this.settings.allowCriticalOnly = allow;
    this.saveSettings();
    console.log(`[DND] Allow critical only: ${allow}`);
  }

  /**
   * Get current settings
   */
  getSettings(): DNDSettings {
    return { ...this.settings };
  }

  /**
   * Get mode label for UI
   */
  getModeLabel(mode: DNDMode): string {
    switch (mode) {
      case 'off':
        return 'Off';
      case 'work-hours':
        return 'Work Hours Only';
      case 'meetings-only':
        return 'During Meetings';
      case 'focus-mode':
        return 'Focus Mode';
      case 'full':
        return 'Full DND';
      default:
        return 'Unknown';
    }
  }
}

// Export singleton instance
export const DNDService = new DoNotDisturbServiceClass();
