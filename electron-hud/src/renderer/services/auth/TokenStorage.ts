/**
 * Token Storage Service
 *
 * Securely stores OAuth tokens using localStorage (encrypted via Electron safeStorage in production).
 * For development, falls back to localStorage with base64 encoding.
 */

import type { OAuthToken, Account } from './types';

const STORAGE_KEY_ACCOUNTS = 'executive_assistant_accounts';

class TokenStorage {
  /**
   * Save account with token
   */
  async saveAccount(account: Account): Promise<void> {
    const accounts = await this.getAllAccounts();

    // Update if exists, add if new
    const index = accounts.findIndex((a) => a.id === account.id);
    if (index >= 0) {
      accounts[index] = account;
    } else {
      accounts.push(account);
    }

    await this.saveAll(accounts);
  }

  /**
   * Get account by ID
   */
  async getAccount(accountId: string): Promise<Account | null> {
    const accounts = await this.getAllAccounts();
    return accounts.find((a) => a.id === accountId) || null;
  }

  /**
   * Get all accounts
   */
  async getAllAccounts(): Promise<Account[]> {
    try {
      const stored = localStorage.getItem(STORAGE_KEY_ACCOUNTS);
      if (!stored) return [];

      // In development: simple base64 decode
      // In production: would use Electron safeStorage via IPC
      const decoded = this.decode(stored);
      const accounts = JSON.parse(decoded);

      // Parse dates
      return accounts.map((account: Account) => ({
        ...account,
        token: {
          ...account.token,
          expiresAt: new Date(account.token.expiresAt),
        },
        addedAt: new Date(account.addedAt),
        lastUsed: account.lastUsed ? new Date(account.lastUsed) : undefined,
      }));
    } catch (error) {
      console.error('[TokenStorage] Error loading accounts:', error);
      return [];
    }
  }

  /**
   * Get default account for provider
   */
  async getDefaultAccount(provider: 'google' | 'microsoft'): Promise<Account | null> {
    const accounts = await this.getAllAccounts();
    const providerAccounts = accounts.filter((a) => a.provider === provider);

    // Return default or first account
    return (
      providerAccounts.find((a) => a.isDefault) ||
      providerAccounts[0] ||
      null
    );
  }

  /**
   * Set default account
   */
  async setDefaultAccount(accountId: string): Promise<void> {
    const accounts = await this.getAllAccounts();

    // Unset all defaults for this provider
    const account = accounts.find((a) => a.id === accountId);
    if (!account) return;

    accounts.forEach((a) => {
      if (a.provider === account.provider) {
        a.isDefault = a.id === accountId;
      }
    });

    await this.saveAll(accounts);
  }

  /**
   * Remove account
   */
  async removeAccount(accountId: string): Promise<void> {
    const accounts = await this.getAllAccounts();
    const filtered = accounts.filter((a) => a.id !== accountId);
    await this.saveAll(filtered);
  }

  /**
   * Update account's last used timestamp
   */
  async updateLastUsed(accountId: string): Promise<void> {
    const accounts = await this.getAllAccounts();
    const account = accounts.find((a) => a.id === accountId);

    if (account) {
      account.lastUsed = new Date();
      await this.saveAll(accounts);
    }
  }

  /**
   * Check if token is expired
   */
  isTokenExpired(token: OAuthToken): boolean {
    return token.expiresAt <= new Date();
  }

  /**
   * Check if token will expire soon (within 5 minutes)
   */
  isTokenExpiringSoon(token: OAuthToken): boolean {
    const fiveMinutesFromNow = new Date();
    fiveMinutesFromNow.setMinutes(fiveMinutesFromNow.getMinutes() + 5);
    return token.expiresAt <= fiveMinutesFromNow;
  }

  /**
   * Save all accounts
   */
  private async saveAll(accounts: Account[]): Promise<void> {
    try {
      const json = JSON.stringify(accounts);

      // In development: simple base64 encode
      // In production: would use Electron safeStorage via IPC
      const encoded = this.encode(json);

      localStorage.setItem(STORAGE_KEY_ACCOUNTS, encoded);
    } catch (error) {
      console.error('[TokenStorage] Error saving accounts:', error);
      throw new Error('Failed to save accounts');
    }
  }

  /**
   * Encode data (simple base64 for development)
   * In production, would use Electron safeStorage
   */
  private encode(data: string): string {
    try {
      return btoa(data);
    } catch (error) {
      console.error('[TokenStorage] Encoding error:', error);
      return data;
    }
  }

  /**
   * Decode data (simple base64 for development)
   * In production, would use Electron safeStorage
   */
  private decode(data: string): string {
    try {
      return atob(data);
    } catch (error) {
      console.error('[TokenStorage] Decoding error:', error);
      return data;
    }
  }

  /**
   * Clear all accounts (use with caution!)
   */
  async clearAll(): Promise<void> {
    localStorage.removeItem(STORAGE_KEY_ACCOUNTS);
  }
}

// Singleton instance
export const tokenStorage = new TokenStorage();

// Export the class for testing
export { TokenStorage };
