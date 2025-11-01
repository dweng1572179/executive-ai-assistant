/**
 * JWT Authentication Service
 *
 * Manages JWT tokens for backend API authentication.
 * Separate from OAuth tokens (which are for Google/Microsoft APIs).
 */

const JWT_STORAGE_KEY = 'executive_assistant_jwt_token';
const JWT_USER_KEY = 'executive_assistant_jwt_user';

export interface JWTSession {
  token: string;
  user_id: string;
  email: string;
  expires_in: number;
  token_type: string;
}

class JWTAuthService {
  private token: string | null = null;
  private userEmail: string | null = null;
  private verificationCache: { result: boolean; timestamp: number } | null = null;
  private verificationInProgress: Promise<boolean> | null = null;

  constructor() {
    // Load token from localStorage on initialization
    this.loadFromStorage();
  }

  /**
   * Create JWT session with backend
   */
  async createSession(gmailEmail: string): Promise<boolean> {
    try {
      const response = await fetch('http://localhost:5002/api/auth/session', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ gmail_email: gmailEmail }),
      });

      if (!response.ok) {
        // Silent fail for 401/403 (OAuth not configured - expected in dev mode)
        if (response.status === 401 || response.status === 403) {
          console.log('[JWTAuth] OAuth not configured (expected in dev mode)');
        } else {
          console.error('[JWTAuth] Session creation failed:', response.statusText);
        }
        return false;
      }

      const session: JWTSession = await response.json();

      // Store token and user info
      this.token = session.token;
      this.userEmail = session.email;

      // Persist to localStorage
      localStorage.setItem(JWT_STORAGE_KEY, session.token);
      localStorage.setItem(JWT_USER_KEY, session.email);

      console.log('[JWTAuth] Session created for:', session.email);
      return true;
    } catch (error) {
      console.error('[JWTAuth] Session creation error:', error);
      return false;
    }
  }

  /**
   * Get current JWT token
   */
  getToken(): string | null {
    return this.token;
  }

  /**
   * Get current user email
   */
  getUserEmail(): string | null {
    return this.userEmail;
  }

  /**
   * Check if authenticated
   */
  isAuthenticated(): boolean {
    return this.token !== null;
  }

  /**
   * Get Authorization header value
   */
  getAuthHeader(): string | null {
    if (!this.token) {
      return null;
    }
    return `Bearer ${this.token}`;
  }

  /**
   * Load token from localStorage
   */
  private loadFromStorage(): void {
    this.token = localStorage.getItem(JWT_STORAGE_KEY);
    this.userEmail = localStorage.getItem(JWT_USER_KEY);

    if (this.token) {
      console.log('[JWTAuth] Loaded session from storage:', this.userEmail);
    }
  }

  /**
   * Clear session (logout)
   */
  clearSession(): void {
    this.token = null;
    this.userEmail = null;
    this.verificationCache = null;
    this.verificationInProgress = null;
    localStorage.removeItem(JWT_STORAGE_KEY);
    localStorage.removeItem(JWT_USER_KEY);
    console.log('[JWTAuth] Session cleared');
  }

  /**
   * Verify token with backend (with caching to prevent rate limiting)
   */
  async verifyToken(): Promise<boolean> {
    if (!this.token) {
      return false;
    }

    // Check cache (5 second TTL)
    const now = Date.now();
    if (this.verificationCache && (now - this.verificationCache.timestamp) < 5000) {
      console.log('[JWTAuth] Using cached verification result');
      return this.verificationCache.result;
    }

    // If verification is already in progress, wait for it
    if (this.verificationInProgress) {
      console.log('[JWTAuth] Verification already in progress, waiting...');
      return this.verificationInProgress;
    }

    // Start new verification
    this.verificationInProgress = this._doVerification();
    const result = await this.verificationInProgress;
    this.verificationInProgress = null;

    return result;
  }

  private async _doVerification(): Promise<boolean> {
    if (!this.token) {
      return false;
    }

    try {
      const response = await fetch('http://localhost:5002/api/auth/verify', {
        headers: {
          'Authorization': `Bearer ${this.token}`,
        },
      });

      if (!response.ok) {
        console.error('[JWTAuth] Token verification failed');
        this.clearSession();
        this.verificationCache = { result: false, timestamp: Date.now() };
        return false;
      }

      const result = await response.json();
      const isValid = result.valid === true;

      // Cache the result
      this.verificationCache = { result: isValid, timestamp: Date.now() };

      return isValid;
    } catch (error) {
      console.error('[JWTAuth] Token verification error:', error);
      this.clearSession();
      this.verificationCache = { result: false, timestamp: Date.now() };
      return false;
    }
  }
}

// Singleton instance
export const jwtAuth = new JWTAuthService();

// Export class for testing
export { JWTAuthService };
