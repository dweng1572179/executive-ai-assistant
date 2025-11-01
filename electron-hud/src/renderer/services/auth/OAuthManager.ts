/**
 * OAuth Manager
 *
 * Manages OAuth authentication flows for Google and Microsoft.
 * Handles token refresh, multi-account support, and scope management.
 */

import type { Provider, Account, OAuthToken, OAuthConfig, Scope } from './types';
import { tokenStorage } from './TokenStorage';

// OAuth configurations
const OAUTH_CONFIGS: Record<Provider, OAuthConfig> = {
  google: {
    provider: 'google',
    credentials: {
      clientId: import.meta.env.VITE_GOOGLE_CLIENT_ID || '',
      clientSecret: import.meta.env.VITE_GOOGLE_CLIENT_SECRET || '',
      redirectUri: 'http://localhost:5173/oauth/callback',
    },
    scopes: [
      'email.read',
      'email.send',
      'email.modify',
      'calendar.read',
      'calendar.write',
    ],
    authUrl: 'https://accounts.google.com/o/oauth2/v2/auth',
    tokenUrl: 'https://oauth2.googleapis.com/token',
  },
  microsoft: {
    provider: 'microsoft',
    credentials: {
      clientId: import.meta.env.VITE_MICROSOFT_CLIENT_ID || '',
      clientSecret: import.meta.env.VITE_MICROSOFT_CLIENT_SECRET || '',
      redirectUri: 'http://localhost:5173/oauth/callback',
    },
    scopes: ['email.read', 'email.send', 'calendar.read', 'calendar.write'],
    authUrl: 'https://login.microsoftonline.com/common/oauth2/v2.0/authorize',
    tokenUrl: 'https://login.microsoftonline.com/common/oauth2/v2.0/token',
  },
};

// Map internal scopes to provider-specific scopes
const SCOPE_MAPPINGS: Record<Provider, Record<Scope, string>> = {
  google: {
    'email.read': 'https://www.googleapis.com/auth/gmail.readonly',
    'email.send': 'https://www.googleapis.com/auth/gmail.send',
    'email.modify': 'https://www.googleapis.com/auth/gmail.modify',
    'calendar.read': 'https://www.googleapis.com/auth/calendar.readonly',
    'calendar.write': 'https://www.googleapis.com/auth/calendar',
    'drive.read': 'https://www.googleapis.com/auth/drive.readonly',
    'crm.read': '',
    'crm.write': '',
  },
  microsoft: {
    'email.read': 'https://graph.microsoft.com/Mail.Read',
    'email.send': 'https://graph.microsoft.com/Mail.Send',
    'email.modify': 'https://graph.microsoft.com/Mail.ReadWrite',
    'calendar.read': 'https://graph.microsoft.com/Calendars.Read',
    'calendar.write': 'https://graph.microsoft.com/Calendars.ReadWrite',
    'drive.read': 'https://graph.microsoft.com/Files.Read',
    'crm.read': '',
    'crm.write': '',
  },
};

class OAuthManager {
  private authWindow: Window | null = null;

  /**
   * Start OAuth flow for a provider
   */
  async startAuthFlow(
    provider: Provider,
    scopes: Scope[]
  ): Promise<Account | null> {
    const config = OAUTH_CONFIGS[provider];
    if (!config) {
      throw new Error(`Unknown provider: ${provider}`);
    }

    // Build authorization URL
    const authUrl = this.buildAuthUrl(provider, scopes);

    // Open popup window
    const code = await this.openAuthWindow(authUrl);
    if (!code) {
      console.log('[OAuthManager] Authorization cancelled');
      return null;
    }

    // Exchange code for tokens
    const token = await this.exchangeCodeForToken(provider, code);
    if (!token) {
      throw new Error('Failed to exchange authorization code for token');
    }

    // Get user info
    const userInfo = await this.getUserInfo(provider, token);

    // Create account
    const account: Account = {
      id: this.generateAccountId(provider, userInfo.email),
      provider,
      email: userInfo.email,
      displayName: userInfo.displayName,
      avatarUrl: userInfo.avatarUrl,
      token,
      scopes,
      isDefault: true,
      addedAt: new Date(),
    };

    // Save account
    await tokenStorage.saveAccount(account);

    console.log('[OAuthManager] Account added:', account.email);
    return account;
  }

  /**
   * Build authorization URL
   */
  private buildAuthUrl(provider: Provider, scopes: Scope[]): string {
    const config = OAUTH_CONFIGS[provider];

    // Map scopes to provider-specific scopes
    const providerScopes = scopes
      .map((scope) => SCOPE_MAPPINGS[provider][scope])
      .filter(Boolean)
      .join(' ');

    const params = new URLSearchParams({
      client_id: config.credentials.clientId,
      redirect_uri: config.credentials.redirectUri,
      response_type: 'code',
      scope: providerScopes,
      access_type: 'offline', // Request refresh token
      prompt: 'consent', // Force consent screen
    });

    return `${config.authUrl}?${params.toString()}`;
  }

  /**
   * Open auth window and wait for callback
   */
  private async openAuthWindow(authUrl: string): Promise<string | null> {
    return new Promise((resolve) => {
      const width = 500;
      const height = 600;
      const left = window.screen.width / 2 - width / 2;
      const top = window.screen.height / 2 - height / 2;

      this.authWindow = window.open(
        authUrl,
        'OAuth Authorization',
        `width=${width},height=${height},left=${left},top=${top}`
      );

      if (!this.authWindow) {
        console.error('[OAuthManager] Failed to open auth window');
        resolve(null);
        return;
      }

      // Poll for callback
      const checkInterval = setInterval(() => {
        try {
          if (!this.authWindow || this.authWindow.closed) {
            clearInterval(checkInterval);
            resolve(null);
            return;
          }

          const url = new URL(this.authWindow.location.href);
          if (url.pathname === '/oauth/callback') {
            const code = url.searchParams.get('code');
            clearInterval(checkInterval);
            this.authWindow.close();
            this.authWindow = null;
            resolve(code);
          }
        } catch (error) {
          // Cross-origin error while waiting for redirect
        }
      }, 100);

      // Timeout after 5 minutes
      setTimeout(() => {
        clearInterval(checkInterval);
        if (this.authWindow) {
          this.authWindow.close();
          this.authWindow = null;
        }
        resolve(null);
      }, 5 * 60 * 1000);
    });
  }

  /**
   * Exchange authorization code for access token
   */
  private async exchangeCodeForToken(
    provider: Provider,
    code: string
  ): Promise<OAuthToken | null> {
    const config = OAUTH_CONFIGS[provider];

    const params = new URLSearchParams({
      code,
      client_id: config.credentials.clientId,
      client_secret: config.credentials.clientSecret,
      redirect_uri: config.credentials.redirectUri,
      grant_type: 'authorization_code',
    });

    try {
      const response = await fetch(config.tokenUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: params.toString(),
      });

      if (!response.ok) {
        throw new Error(`Token exchange failed: ${response.statusText}`);
      }

      const data = await response.json();

      const expiresAt = new Date();
      expiresAt.setSeconds(expiresAt.getSeconds() + data.expires_in);

      return {
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
        expiresAt,
        scope: data.scope.split(' '),
        tokenType: 'Bearer',
      };
    } catch (error) {
      console.error('[OAuthManager] Token exchange error:', error);
      return null;
    }
  }

  /**
   * Refresh access token using refresh token
   */
  async refreshToken(account: Account): Promise<OAuthToken | null> {
    const config = OAUTH_CONFIGS[account.provider];

    if (!account.token.refreshToken) {
      console.error('[OAuthManager] No refresh token available');
      return null;
    }

    const params = new URLSearchParams({
      refresh_token: account.token.refreshToken,
      client_id: config.credentials.clientId,
      client_secret: config.credentials.clientSecret,
      grant_type: 'refresh_token',
    });

    try {
      const response = await fetch(config.tokenUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: params.toString(),
      });

      if (!response.ok) {
        throw new Error(`Token refresh failed: ${response.statusText}`);
      }

      const data = await response.json();

      const expiresAt = new Date();
      expiresAt.setSeconds(expiresAt.getSeconds() + data.expires_in);

      const newToken: OAuthToken = {
        accessToken: data.access_token,
        refreshToken: data.refresh_token || account.token.refreshToken,
        expiresAt,
        scope: data.scope ? data.scope.split(' ') : account.token.scope,
        tokenType: 'Bearer',
      };

      // Update account with new token
      account.token = newToken;
      await tokenStorage.saveAccount(account);

      console.log('[OAuthManager] Token refreshed for:', account.email);
      return newToken;
    } catch (error) {
      console.error('[OAuthManager] Token refresh error:', error);
      return null;
    }
  }

  /**
   * Get user info from provider
   */
  private async getUserInfo(
    provider: Provider,
    token: OAuthToken
  ): Promise<{ email: string; displayName: string; avatarUrl?: string }> {
    if (provider === 'google') {
      const response = await fetch(
        'https://www.googleapis.com/oauth2/v2/userinfo',
        {
          headers: {
            Authorization: `Bearer ${token.accessToken}`,
          },
        }
      );

      const data = await response.json();
      return {
        email: data.email,
        displayName: data.name,
        avatarUrl: data.picture,
      };
    } else {
      // Microsoft
      const response = await fetch('https://graph.microsoft.com/v1.0/me', {
        headers: {
          Authorization: `Bearer ${token.accessToken}`,
        },
      });

      const data = await response.json();
      return {
        email: data.mail || data.userPrincipalName,
        displayName: data.displayName,
        avatarUrl: undefined,
      };
    }
  }

  /**
   * Get valid access token (refreshes if needed)
   */
  async getValidToken(accountId: string): Promise<string | null> {
    const account = await tokenStorage.getAccount(accountId);
    if (!account) {
      console.error('[OAuthManager] Account not found:', accountId);
      return null;
    }

    // Check if token needs refresh
    if (tokenStorage.isTokenExpiringSoon(account.token)) {
      console.log('[OAuthManager] Token expiring soon, refreshing...');
      const newToken = await this.refreshToken(account);
      if (!newToken) {
        return null;
      }
      return newToken.accessToken;
    }

    // Update last used
    await tokenStorage.updateLastUsed(accountId);

    return account.token.accessToken;
  }

  /**
   * Generate account ID
   */
  private generateAccountId(provider: Provider, email: string): string {
    return `${provider}-${email.toLowerCase().replace(/[^a-z0-9]/g, '-')}`;
  }

  /**
   * Revoke access token
   */
  async revokeToken(accountId: string): Promise<void> {
    const account = await tokenStorage.getAccount(accountId);
    if (!account) return;

    const config = OAUTH_CONFIGS[account.provider];

    // Revoke token with provider
    if (account.provider === 'google') {
      await fetch(
        `https://oauth2.googleapis.com/revoke?token=${account.token.accessToken}`,
        {
          method: 'POST',
        }
      );
    }

    // Remove from storage
    await tokenStorage.removeAccount(accountId);

    console.log('[OAuthManager] Token revoked for:', account.email);
  }
}

// Singleton instance
export const oauthManager = new OAuthManager();

// Export the class for testing
export { OAuthManager };
