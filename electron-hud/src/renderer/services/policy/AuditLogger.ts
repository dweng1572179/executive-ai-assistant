/**
 * Audit Logger
 *
 * Logs all actions to IndexedDB for audit trail.
 * Provides search, filter, and export capabilities.
 */

import type { AuditEntry, AuditFilters, ActionType } from './types';
import { redactionEngine } from './RedactionEngine';

const DB_NAME = 'ExecutiveAssistant';
const STORE_NAME = 'audit_log';
const DB_VERSION = 1;

class AuditLogger {
  private db: IDBDatabase | null = null;
  private initPromise: Promise<void>;

  constructor() {
    this.initPromise = this.initDatabase();
  }

  /**
   * Initialize IndexedDB database
   */
  private async initDatabase(): Promise<void> {
    return new Promise((resolve) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);

      request.onerror = () => {
        console.warn('[AuditLogger] Failed to open database:', request.error);
        console.warn('[AuditLogger] Audit logging will be disabled');
        // Resolve anyway to prevent breaking the app
        resolve();
      };

      request.onsuccess = () => {
        this.db = request.result;
        console.log('[AuditLogger] Database initialized');
        resolve();
      };

      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;

        // Create audit log store if it doesn't exist
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, {
            keyPath: 'id',
            autoIncrement: false,
          });

          // Create indices for efficient querying
          store.createIndex('timestamp', 'timestamp', { unique: false });
          store.createIndex('actor', 'actor', { unique: false });
          store.createIndex('action', 'action', { unique: false });
          store.createIndex('result', 'result', { unique: false });

          console.log('[AuditLogger] Object store created');
        }
      };
    });
  }

  /**
   * Ensure database is ready
   */
  private async ensureReady(): Promise<boolean> {
    await this.initPromise;
    return this.db !== null;
  }

  /**
   * Log an audit entry
   */
  async log(entry: Omit<AuditEntry, 'id' | 'timestamp'>): Promise<AuditEntry> {
    const isReady = await this.ensureReady();

    const fullEntry: AuditEntry = {
      ...entry,
      id: this.generateId(),
      timestamp: new Date(),
    };

    // If database is not available, just return the entry without storing
    if (!isReady) {
      console.warn('[AuditLogger] Database not available, entry not logged');
      return fullEntry;
    }

    // Redact PII from entry before storing
    const redactedEntry = this.redactEntry(fullEntry);

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.add(redactedEntry);

      request.onsuccess = () => {
        resolve(redactedEntry);
      };

      request.onerror = () => {
        console.error('[AuditLogger] Failed to log entry:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Redact PII from audit entry
   */
  private redactEntry(entry: AuditEntry): AuditEntry {
    return {
      ...entry,
      targets: entry.targets.map((t) => redactionEngine.redact(t)),
      rationale: redactionEngine.redact(entry.rationale),
      before: entry.before ? redactionEngine.redactObject(entry.before) : undefined,
      after: entry.after ? redactionEngine.redactObject(entry.after) : undefined,
      metadata: entry.metadata ? redactionEngine.redactObject(entry.metadata) : undefined,
    };
  }

  /**
   * Generate unique ID for audit entry
   */
  private generateId(): string {
    return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Get all audit entries (with optional filters)
   */
  async getEntries(filters?: AuditFilters): Promise<AuditEntry[]> {
    await this.ensureReady();

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.getAll();

      request.onsuccess = () => {
        let entries: AuditEntry[] = request.result;

        // Apply filters
        if (filters) {
          entries = this.filterEntries(entries, filters);
        }

        // Sort by timestamp (newest first)
        entries.sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());

        resolve(entries);
      };

      request.onerror = () => {
        console.error('[AuditLogger] Failed to get entries:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Filter audit entries
   */
  private filterEntries(entries: AuditEntry[], filters: AuditFilters): AuditEntry[] {
    return entries.filter((entry) => {
      // Date range filter
      if (filters.startDate && entry.timestamp < filters.startDate) {
        return false;
      }
      if (filters.endDate && entry.timestamp > filters.endDate) {
        return false;
      }

      // Actor filter
      if (filters.actor && entry.actor !== filters.actor) {
        return false;
      }

      // Action filter
      if (filters.action && entry.action !== filters.action) {
        return false;
      }

      // Result filter
      if (filters.result && entry.result !== filters.result) {
        return false;
      }

      // Text search (case-insensitive)
      if (filters.searchText) {
        const search = filters.searchText.toLowerCase();
        const searchableText = [
          entry.action,
          entry.rationale,
          ...entry.targets,
        ].join(' ').toLowerCase();

        if (!searchableText.includes(search)) {
          return false;
        }
      }

      return true;
    });
  }

  /**
   * Get entry by ID
   */
  async getEntry(id: string): Promise<AuditEntry | undefined> {
    await this.ensureReady();

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_NAME], 'readonly');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.get(id);

      request.onsuccess = () => {
        resolve(request.result);
      };

      request.onerror = () => {
        console.error('[AuditLogger] Failed to get entry:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Delete entries older than specified days
   */
  async deleteOldEntries(daysToKeep: number): Promise<number> {
    await this.ensureReady();

    const cutoffDate = new Date();
    cutoffDate.setDate(cutoffDate.getDate() - daysToKeep);

    const entries = await this.getEntries();
    const toDelete = entries.filter((e) => e.timestamp < cutoffDate);

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);

      let deleted = 0;

      for (const entry of toDelete) {
        const request = store.delete(entry.id);
        request.onsuccess = () => {
          deleted++;
        };
      }

      transaction.oncomplete = () => {
        console.log(`[AuditLogger] Deleted ${deleted} old entries`);
        resolve(deleted);
      };

      transaction.onerror = () => {
        console.error('[AuditLogger] Failed to delete entries:', transaction.error);
        reject(transaction.error);
      };
    });
  }

  /**
   * Export audit log as JSON
   */
  async export(filters?: AuditFilters): Promise<string> {
    const entries = await this.getEntries(filters);

    return JSON.stringify(
      {
        exportedAt: new Date().toISOString(),
        totalEntries: entries.length,
        filters: filters || {},
        entries: entries,
      },
      null,
      2
    );
  }

  /**
   * Clear all audit entries (use with caution!)
   */
  async clearAll(): Promise<void> {
    await this.ensureReady();

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([STORE_NAME], 'readwrite');
      const store = transaction.objectStore(STORE_NAME);
      const request = store.clear();

      request.onsuccess = () => {
        console.log('[AuditLogger] All entries cleared');
        resolve();
      };

      request.onerror = () => {
        console.error('[AuditLogger] Failed to clear entries:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Get statistics about audit log
   */
  async getStats(): Promise<{
    totalEntries: number;
    byAction: Record<ActionType, number>;
    byActor: Record<string, number>;
    byResult: Record<string, number>;
    oldestEntry?: Date;
    newestEntry?: Date;
  }> {
    const entries = await this.getEntries();

    const stats = {
      totalEntries: entries.length,
      byAction: {} as Record<ActionType, number>,
      byActor: {} as Record<string, number>,
      byResult: {} as Record<string, number>,
      oldestEntry: undefined as Date | undefined,
      newestEntry: undefined as Date | undefined,
    };

    if (entries.length === 0) {
      return stats;
    }

    // Calculate stats
    for (const entry of entries) {
      // By action
      stats.byAction[entry.action] = (stats.byAction[entry.action] || 0) + 1;

      // By actor
      stats.byActor[entry.actor] = (stats.byActor[entry.actor] || 0) + 1;

      // By result
      stats.byResult[entry.result] = (stats.byResult[entry.result] || 0) + 1;
    }

    // Date range
    const sorted = [...entries].sort((a, b) => a.timestamp.getTime() - b.timestamp.getTime());
    stats.oldestEntry = sorted[0].timestamp;
    stats.newestEntry = sorted[sorted.length - 1].timestamp;

    return stats;
  }

  /**
   * Close database connection
   */
  close(): void {
    if (this.db) {
      this.db.close();
      this.db = null;
    }
  }
}

// Singleton instance
export const auditLogger = new AuditLogger();

// Export the class for testing
export { AuditLogger };
