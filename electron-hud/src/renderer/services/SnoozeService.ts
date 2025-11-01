/**
 * SnoozeService - Manages email snoozing functionality
 *
 * Stores snoozed emails in localStorage with wake-up times
 * Filters snoozed emails from notifications
 * Automatically "wakes up" emails when their snooze expires
 */

export interface SnoozedEmail {
  emailId: string;
  wakeUpTime: number; // timestamp
  snoozedAt: number; // timestamp
  snoozeLabel: string; // e.g., "1 hour", "Tomorrow 9 AM"
}

const STORAGE_KEY = 'snoozed_emails';

class SnoozeServiceClass {
  /**
   * Snooze an email for a specific duration
   */
  snoozeEmail(emailId: string, durationMs: number, label: string): void {
    const now = Date.now();
    const wakeUpTime = now + durationMs;

    const snoozed: SnoozedEmail = {
      emailId,
      wakeUpTime,
      snoozedAt: now,
      snoozeLabel: label,
    };

    // Get existing snoozed emails
    const existing = this.getAllSnoozedEmails();

    // Remove if already snoozed (re-snooze)
    const filtered = existing.filter((s) => s.emailId !== emailId);

    // Add new snooze
    filtered.push(snoozed);

    // Save to localStorage
    localStorage.setItem(STORAGE_KEY, JSON.stringify(filtered));

    console.log(`[SnoozeService] Snoozed email ${emailId} until ${new Date(wakeUpTime).toLocaleString()}`);
  }

  /**
   * Get all snoozed emails (including expired ones)
   */
  getAllSnoozedEmails(): SnoozedEmail[] {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (!stored) return [];

    try {
      return JSON.parse(stored);
    } catch (e) {
      console.error('[SnoozeService] Error parsing snoozed emails:', e);
      return [];
    }
  }

  /**
   * Get active snoozed emails (not yet expired)
   */
  getActiveSnoozedEmails(): SnoozedEmail[] {
    const now = Date.now();
    return this.getAllSnoozedEmails().filter((s) => s.wakeUpTime > now);
  }

  /**
   * Get expired snoozed emails (ready to wake up)
   */
  getExpiredSnoozedEmails(): SnoozedEmail[] {
    const now = Date.now();
    return this.getAllSnoozedEmails().filter((s) => s.wakeUpTime <= now);
  }

  /**
   * Check if an email is currently snoozed
   */
  isEmailSnoozed(emailId: string): boolean {
    const active = this.getActiveSnoozedEmails();
    return active.some((s) => s.emailId === emailId);
  }

  /**
   * Unsnooze an email (remove from snoozed list)
   */
  unsnoozeEmail(emailId: string): void {
    const existing = this.getAllSnoozedEmails();
    const filtered = existing.filter((s) => s.emailId !== emailId);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(filtered));

    console.log(`[SnoozeService] Unsnoozed email ${emailId}`);
  }

  /**
   * Clean up expired snoozes
   * Should be called periodically to prevent localStorage bloat
   */
  cleanupExpiredSnoozes(): void {
    const active = this.getActiveSnoozedEmails();
    localStorage.setItem(STORAGE_KEY, JSON.stringify(active));
  }

  /**
   * Get wake-up time for a snoozed email
   */
  getWakeUpTime(emailId: string): number | null {
    const snoozed = this.getActiveSnoozedEmails().find((s) => s.emailId === emailId);
    return snoozed ? snoozed.wakeUpTime : null;
  }

  /**
   * Get time remaining until wake-up (in milliseconds)
   */
  getTimeRemaining(emailId: string): number | null {
    const wakeUpTime = this.getWakeUpTime(emailId);
    if (!wakeUpTime) return null;

    const remaining = wakeUpTime - Date.now();
    return remaining > 0 ? remaining : 0;
  }

  /**
   * Get human-readable time remaining
   */
  getTimeRemainingString(emailId: string): string | null {
    const remaining = this.getTimeRemaining(emailId);
    if (remaining === null) return null;

    const hours = Math.floor(remaining / (60 * 60 * 1000));
    const minutes = Math.floor((remaining % (60 * 60 * 1000)) / (60 * 1000));

    if (hours > 24) {
      const days = Math.floor(hours / 24);
      return `${days} day${days > 1 ? 's' : ''}`;
    } else if (hours > 0) {
      return `${hours}h ${minutes}m`;
    } else {
      return `${minutes}m`;
    }
  }

  /**
   * Clear all snoozed emails (useful for debugging)
   */
  clearAll(): void {
    localStorage.removeItem(STORAGE_KEY);
    console.log('[SnoozeService] Cleared all snoozed emails');
  }
}

// Export singleton instance
export const SnoozeService = new SnoozeServiceClass();
