/**
 * API Cache - Aggressive caching to prevent rate limits
 *
 * Caches API responses in memory and localStorage
 * Implements request deduplication and batching
 */

interface CacheEntry<T> {
  data: T;
  timestamp: number;
  expiresAt: number;
}

class APICache {
  private memoryCache = new Map<string, CacheEntry<any>>();
  private pendingRequests = new Map<string, Promise<any>>();

  // Cache durations
  private readonly CACHE_DURATIONS = {
    emails: 30 * 1000,        // 30 seconds - emails change frequently
    calendar: 60 * 1000,       // 1 minute
    contacts: 5 * 60 * 1000,   // 5 minutes
    settings: 10 * 60 * 1000,  // 10 minutes
  };

  /**
   * Get cached data or fetch if needed
   */
  async get<T>(
    key: string,
    fetcher: () => Promise<T>,
    cacheDuration?: number
  ): Promise<T> {
    // Check if request is already in flight (deduplication)
    const pending = this.pendingRequests.get(key);
    if (pending) {
      console.log(`[APICache] Deduplicating request: ${key}`);
      return pending;
    }

    // Check memory cache
    const cached = this.memoryCache.get(key);
    if (cached && Date.now() < cached.expiresAt) {
      console.log(`[APICache] HIT (memory): ${key}`);
      return cached.data;
    }

    // Check localStorage cache
    const localCached = this.getFromLocalStorage<T>(key);
    if (localCached) {
      console.log(`[APICache] HIT (localStorage): ${key}`);
      // Also populate memory cache
      this.memoryCache.set(key, localCached);
      return localCached.data;
    }

    // Fetch fresh data
    console.log(`[APICache] MISS: ${key} - fetching...`);
    const promise = fetcher();
    this.pendingRequests.set(key, promise);

    try {
      const data = await promise;
      const duration = cacheDuration || this.CACHE_DURATIONS.emails;
      this.set(key, data, duration);
      return data;
    } finally {
      this.pendingRequests.delete(key);
    }
  }

  /**
   * Set cache entry
   */
  set<T>(key: string, data: T, duration: number): void {
    const entry: CacheEntry<T> = {
      data,
      timestamp: Date.now(),
      expiresAt: Date.now() + duration,
    };

    // Store in memory
    this.memoryCache.set(key, entry);

    // Store in localStorage (async, don't block)
    this.setInLocalStorage(key, entry);
  }

  /**
   * Invalidate specific cache entry
   */
  invalidate(key: string): void {
    console.log(`[APICache] Invalidating: ${key}`);
    this.memoryCache.delete(key);
    localStorage.removeItem(`cache:${key}`);
  }

  /**
   * Invalidate by pattern (e.g., "emails/*")
   */
  invalidatePattern(pattern: string): void {
    const regex = new RegExp(pattern.replace('*', '.*'));

    // Memory cache
    for (const key of this.memoryCache.keys()) {
      if (regex.test(key)) {
        this.memoryCache.delete(key);
      }
    }

    // localStorage
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (key?.startsWith('cache:') && regex.test(key.substring(6))) {
        localStorage.removeItem(key);
      }
    }

    console.log(`[APICache] Invalidated pattern: ${pattern}`);
  }

  /**
   * Clear all cache
   */
  clear(): void {
    this.memoryCache.clear();
    this.pendingRequests.clear();

    // Clear localStorage cache
    for (let i = localStorage.length - 1; i >= 0; i--) {
      const key = localStorage.key(i);
      if (key?.startsWith('cache:')) {
        localStorage.removeItem(key);
      }
    }

    console.log('[APICache] Cleared all cache');
  }

  /**
   * Get cache stats
   */
  getStats() {
    return {
      memoryEntries: this.memoryCache.size,
      pendingRequests: this.pendingRequests.size,
      localStorageEntries: this.countLocalStorageEntries(),
    };
  }

  /**
   * Get from localStorage
   */
  private getFromLocalStorage<T>(key: string): CacheEntry<T> | null {
    try {
      const stored = localStorage.getItem(`cache:${key}`);
      if (!stored) return null;

      const entry: CacheEntry<T> = JSON.parse(stored);

      // Check expiry
      if (Date.now() >= entry.expiresAt) {
        localStorage.removeItem(`cache:${key}`);
        return null;
      }

      return entry;
    } catch (error) {
      console.error('[APICache] Error reading from localStorage:', error);
      return null;
    }
  }

  /**
   * Set in localStorage
   */
  private setInLocalStorage<T>(key: string, entry: CacheEntry<T>): void {
    try {
      localStorage.setItem(`cache:${key}`, JSON.stringify(entry));
    } catch (error) {
      // localStorage full - clear old entries
      console.warn('[APICache] localStorage full, clearing old entries');
      this.clearOldLocalStorageEntries();

      try {
        localStorage.setItem(`cache:${key}`, JSON.stringify(entry));
      } catch (e) {
        console.error('[APICache] Failed to write to localStorage:', e);
      }
    }
  }

  /**
   * Clear old localStorage entries
   */
  private clearOldLocalStorageEntries(): void {
    const entries: Array<{ key: string; timestamp: number }> = [];

    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (key?.startsWith('cache:')) {
        try {
          const data = JSON.parse(localStorage.getItem(key)!);
          entries.push({ key, timestamp: data.timestamp || 0 });
        } catch (e) {
          // Invalid entry, remove it
          localStorage.removeItem(key);
        }
      }
    }

    // Sort by timestamp and remove oldest 50%
    entries.sort((a, b) => a.timestamp - b.timestamp);
    const toRemove = entries.slice(0, Math.floor(entries.length / 2));

    for (const { key } of toRemove) {
      localStorage.removeItem(key);
    }
  }

  /**
   * Count localStorage entries
   */
  private countLocalStorageEntries(): number {
    let count = 0;
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (key?.startsWith('cache:')) count++;
    }
    return count;
  }
}

export const apiCache = new APICache();
export { APICache };
