/**
 * Relationship Memory Database
 *
 * Stores per-contact preferences, trust scores, and interaction history.
 * Uses IndexedDB for persistent storage.
 * Part of M2: Inbox command center
 */

import type { ContactInfo, ContactPreferences, TrustScore } from '../types';

const DB_NAME = 'relationship_memory';
const DB_VERSION = 1;
const CONTACTS_STORE = 'contacts';
const TRUST_SCORES_STORE = 'trust_scores';
const INTERACTIONS_STORE = 'interactions';

/**
 * Interaction record for tracking communication history
 */
export interface Interaction {
  id: string;
  contactEmail: string;
  type: 'email_sent' | 'email_received' | 'meeting' | 'task_completed';
  timestamp: Date;
  subject?: string;
  metadata?: Record<string, unknown>;
  aiActionTaken?: boolean; // Was an AI action taken and approved?
  aiActionSuccess?: boolean; // Did the AI action have the desired outcome?
}

/**
 * Extended contact info with preferences
 */
export interface StoredContact extends ContactInfo {
  email: string; // Primary key
  name?: string;
  timezone?: string;
  preferences?: ContactPreferences;
  lastInteraction?: Date;
  interactionCount: number;
  addedAt: Date;
  updatedAt: Date;
}

class RelationshipMemoryDB {
  private db: IDBDatabase | null = null;
  private initPromise: Promise<void> | null = null;

  /**
   * Initialize the database
   */
  async init(): Promise<void> {
    if (this.db) return;
    if (this.initPromise) return this.initPromise;

    this.initPromise = new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Failed to open database:', request.error);
        reject(request.error);
      };

      request.onsuccess = () => {
        this.db = request.result;
        console.log('[RelationshipMemoryDB] Database initialized');
        resolve();
      };

      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;

        // Contacts store
        if (!db.objectStoreNames.contains(CONTACTS_STORE)) {
          const contactsStore = db.createObjectStore(CONTACTS_STORE, {
            keyPath: 'email',
          });
          contactsStore.createIndex('name', 'name', { unique: false });
          contactsStore.createIndex('lastInteraction', 'lastInteraction', {
            unique: false,
          });
        }

        // Trust scores store
        if (!db.objectStoreNames.contains(TRUST_SCORES_STORE)) {
          const trustStore = db.createObjectStore(TRUST_SCORES_STORE, {
            keyPath: 'contact',
          });
          trustStore.createIndex('score', 'score', { unique: false });
        }

        // Interactions store
        if (!db.objectStoreNames.contains(INTERACTIONS_STORE)) {
          const interactionsStore = db.createObjectStore(INTERACTIONS_STORE, {
            keyPath: 'id',
          });
          interactionsStore.createIndex('contactEmail', 'contactEmail', {
            unique: false,
          });
          interactionsStore.createIndex('timestamp', 'timestamp', {
            unique: false,
          });
          interactionsStore.createIndex('type', 'type', { unique: false });
        }

        console.log('[RelationshipMemoryDB] Database schema created');
      };
    });

    return this.initPromise;
  }

  /**
   * Get or create contact
   */
  async getContact(email: string): Promise<StoredContact | null> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([CONTACTS_STORE], 'readonly');
      const store = transaction.objectStore(CONTACTS_STORE);
      const request = store.get(email.toLowerCase());

      request.onsuccess = () => {
        const contact = request.result as StoredContact | undefined;
        if (contact) {
          // Parse dates
          contact.lastInteraction = contact.lastInteraction
            ? new Date(contact.lastInteraction)
            : undefined;
          contact.addedAt = new Date(contact.addedAt);
          contact.updatedAt = new Date(contact.updatedAt);
        }
        resolve(contact || null);
      };

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Error getting contact:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Save or update contact
   */
  async saveContact(contact: ContactInfo): Promise<void> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    const existing = await this.getContact(contact.email);

    const stored: StoredContact = {
      email: contact.email.toLowerCase(),
      name: contact.name || existing?.name,
      timezone: contact.timezone || existing?.timezone,
      preferences: contact.preferences || existing?.preferences,
      lastInteraction: existing?.lastInteraction,
      interactionCount: existing?.interactionCount || 0,
      addedAt: existing?.addedAt || new Date(),
      updatedAt: new Date(),
    };

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([CONTACTS_STORE], 'readwrite');
      const store = transaction.objectStore(CONTACTS_STORE);
      const request = store.put(stored);

      request.onsuccess = () => {
        resolve();
      };

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Error saving contact:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Update contact preferences
   */
  async updatePreferences(
    email: string,
    preferences: Partial<ContactPreferences>
  ): Promise<void> {
    const contact = await this.getContact(email);
    if (!contact) {
      // Create new contact with preferences
      await this.saveContact({ email, preferences: preferences as ContactPreferences });
      return;
    }

    // Merge preferences
    const updated: StoredContact = {
      ...contact,
      preferences: {
        ...contact.preferences,
        ...preferences,
      } as ContactPreferences,
      updatedAt: new Date(),
    };

    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([CONTACTS_STORE], 'readwrite');
      const store = transaction.objectStore(CONTACTS_STORE);
      const request = store.put(updated);

      request.onsuccess = () => {
        resolve();
      };

      request.onerror = () => {
        console.error(
          '[RelationshipMemoryDB] Error updating preferences:',
          request.error
        );
        reject(request.error);
      };
    });
  }

  /**
   * Get all contacts
   */
  async getAllContacts(): Promise<StoredContact[]> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([CONTACTS_STORE], 'readonly');
      const store = transaction.objectStore(CONTACTS_STORE);
      const request = store.getAll();

      request.onsuccess = () => {
        const contacts = request.result as StoredContact[];
        // Parse dates
        contacts.forEach((contact) => {
          contact.lastInteraction = contact.lastInteraction
            ? new Date(contact.lastInteraction)
            : undefined;
          contact.addedAt = new Date(contact.addedAt);
          contact.updatedAt = new Date(contact.updatedAt);
        });
        resolve(contacts);
      };

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Error getting all contacts:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Get trust score for a contact
   */
  async getTrustScore(email: string): Promise<TrustScore | null> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([TRUST_SCORES_STORE], 'readonly');
      const store = transaction.objectStore(TRUST_SCORES_STORE);
      const request = store.get(email.toLowerCase());

      request.onsuccess = () => {
        const score = request.result as TrustScore | undefined;
        if (score) {
          score.lastInteraction = new Date(score.lastInteraction);
        }
        resolve(score || null);
      };

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Error getting trust score:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Update trust score for a contact
   */
  async updateTrustScore(
    email: string,
    aiActionSuccess: boolean
  ): Promise<TrustScore> {
    const existing = await this.getTrustScore(email);

    let score: number;
    let interactions: number;
    let successRate: number;

    if (existing) {
      // Update existing score
      interactions = existing.interactions + 1;
      const totalSuccess = existing.successRate * existing.interactions;
      successRate = (totalSuccess + (aiActionSuccess ? 1 : 0)) / interactions;

      // Score is weighted: 70% success rate, 30% interaction count
      const interactionScore = Math.min(interactions / 20, 1) * 100; // Max out at 20 interactions
      score = successRate * 70 + interactionScore * 0.3;
    } else {
      // New trust score
      interactions = 1;
      successRate = aiActionSuccess ? 1 : 0;
      score = successRate * 70 + 1.5; // Small bonus for first interaction
    }

    const trustScore: TrustScore = {
      contact: email.toLowerCase(),
      score: Math.round(score),
      interactions,
      successRate,
      lastInteraction: new Date(),
      domain: email.split('@')[1],
    };

    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([TRUST_SCORES_STORE], 'readwrite');
      const store = transaction.objectStore(TRUST_SCORES_STORE);
      const request = store.put(trustScore);

      request.onsuccess = () => {
        resolve(trustScore);
      };

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Error updating trust score:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Record an interaction
   */
  async recordInteraction(interaction: Omit<Interaction, 'id'>): Promise<void> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    const fullInteraction: Interaction = {
      ...interaction,
      id: `int-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
    };

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(
        [INTERACTIONS_STORE, CONTACTS_STORE, TRUST_SCORES_STORE],
        'readwrite'
      );

      // Add interaction
      const interactionsStore = transaction.objectStore(INTERACTIONS_STORE);
      const interactionRequest = interactionsStore.add(fullInteraction);

      interactionRequest.onerror = () => {
        console.error(
          '[RelationshipMemoryDB] Error recording interaction:',
          interactionRequest.error
        );
        reject(interactionRequest.error);
      };

      // Update contact's last interaction and count
      const contactsStore = transaction.objectStore(CONTACTS_STORE);
      const contactRequest = contactsStore.get(interaction.contactEmail.toLowerCase());

      contactRequest.onsuccess = () => {
        const contact = contactRequest.result as StoredContact | undefined;

        if (contact) {
          contact.lastInteraction = fullInteraction.timestamp;
          contact.interactionCount += 1;
          contact.updatedAt = new Date();
          contactsStore.put(contact);
        }

        // Update trust score if AI action was taken
        if (interaction.aiActionTaken && interaction.aiActionSuccess !== undefined) {
          this.updateTrustScore(
            interaction.contactEmail,
            interaction.aiActionSuccess
          ).catch((error) => {
            console.error('[RelationshipMemoryDB] Error updating trust score:', error);
          });
        }
      };

      transaction.oncomplete = () => {
        resolve();
      };

      transaction.onerror = () => {
        console.error('[RelationshipMemoryDB] Transaction error:', transaction.error);
        reject(transaction.error);
      };
    });
  }

  /**
   * Get interaction history for a contact
   */
  async getInteractions(
    email: string,
    limit: number = 50
  ): Promise<Interaction[]> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([INTERACTIONS_STORE], 'readonly');
      const store = transaction.objectStore(INTERACTIONS_STORE);
      const index = store.index('contactEmail');
      const request = index.getAll(email.toLowerCase(), limit);

      request.onsuccess = () => {
        const interactions = request.result as Interaction[];
        // Parse dates and sort by most recent
        interactions.forEach((interaction) => {
          interaction.timestamp = new Date(interaction.timestamp);
        });
        interactions.sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime());
        resolve(interactions);
      };

      request.onerror = () => {
        console.error('[RelationshipMemoryDB] Error getting interactions:', request.error);
        reject(request.error);
      };
    });
  }

  /**
   * Get top trusted contacts
   */
  async getTopTrustedContacts(limit: number = 10): Promise<TrustScore[]> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction([TRUST_SCORES_STORE], 'readonly');
      const store = transaction.objectStore(TRUST_SCORES_STORE);
      const request = store.getAll();

      request.onsuccess = () => {
        const scores = request.result as TrustScore[];
        // Parse dates and sort by score
        scores.forEach((score) => {
          score.lastInteraction = new Date(score.lastInteraction);
        });
        scores.sort((a, b) => b.score - a.score);
        resolve(scores.slice(0, limit));
      };

      request.onerror = () => {
        console.error(
          '[RelationshipMemoryDB] Error getting top trusted contacts:',
          request.error
        );
        reject(request.error);
      };
    });
  }

  /**
   * Clear all data (use with caution!)
   */
  async clearAll(): Promise<void> {
    await this.init();
    if (!this.db) throw new Error('Database not initialized');

    return new Promise((resolve, reject) => {
      const transaction = this.db!.transaction(
        [CONTACTS_STORE, TRUST_SCORES_STORE, INTERACTIONS_STORE],
        'readwrite'
      );

      const contactsStore = transaction.objectStore(CONTACTS_STORE);
      const trustStore = transaction.objectStore(TRUST_SCORES_STORE);
      const interactionsStore = transaction.objectStore(INTERACTIONS_STORE);

      contactsStore.clear();
      trustStore.clear();
      interactionsStore.clear();

      transaction.oncomplete = () => {
        console.log('[RelationshipMemoryDB] All data cleared');
        resolve();
      };

      transaction.onerror = () => {
        console.error('[RelationshipMemoryDB] Error clearing data:', transaction.error);
        reject(transaction.error);
      };
    });
  }
}

// Singleton instance
export const relationshipMemoryDB = new RelationshipMemoryDB();

// Export the class for testing
export { RelationshipMemoryDB };
