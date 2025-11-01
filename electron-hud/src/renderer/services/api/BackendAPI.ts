/**
 * Backend API Service
 *
 * Connects to Flask backend multi-agent orchestrator
 * All email fetching and agent interactions go through this service
 */

import { jwtAuth } from '../auth/JWTAuthService';

const BACKEND_URL = 'http://localhost:5002';

export interface BackendEmail {
  id: string;
  thread_id: string;
  subject: string;
  from_email: string;
  to_email: string;
  snippet: string;
  body: string;
  labels: string[];
  received_at: string;
  synced_at: string;
}

export interface AgentStats {
  cache: {
    total_emails: number;
    unread_emails: number;
    classified_emails: number;
    pending_actions: number;
    last_sync: string;
  };
  orchestrator: {
    total_actions: number;
    total_decisions: number;
    pending_confirmations: number;
    running: boolean;
  };
  agents: {
    sync_agent: {
      running: boolean;
      interval_seconds: number;
    };
    classification_agent: {
      running: boolean;
      interval_seconds: number;
    };
    action_orchestrator: {
      running: boolean;
      interval_seconds: number;
    };
  };
}

export interface AgentAction {
  id: number;
  email_id: string;
  action_type: string;
  status: string;
  rationale: string;
  payload: any;
  created_at: string;
  subject?: string;
  from_email?: string;
}

class BackendAPIService {
  private baseUrl: string;

  constructor(baseUrl: string = BACKEND_URL) {
    this.baseUrl = baseUrl;
  }

  /**
   * Get headers with JWT authentication
   */
  private getHeaders(): HeadersInit {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    };

    const authHeader = jwtAuth.getAuthHeader();
    if (authHeader) {
      headers['Authorization'] = authHeader;
    }

    return headers;
  }

  /**
   * Fetch emails from cache (instant, no Gmail API calls)
   */
  async getEmails(maxResults: number = 50): Promise<BackendEmail[]> {
    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[BackendAPI] Skipping getEmails - not authenticated');
      return [];
    }

    try {
      const response = await fetch(`${this.baseUrl}/api/emails?max_results=${maxResults}`, {
        headers: this.getHeaders(),
      });

      // Handle 401/403 gracefully
      if (response.status === 401 || response.status === 403) {
        console.log('[BackendAPI] Authentication required for getEmails');
        return [];
      }

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data.emails || [];
    } catch (error) {
      console.error('[BackendAPI] Error fetching emails:', error);
      return [];
    }
  }

  /**
   * Get agent statistics (running, actions, classifications)
   */
  async getAgentStats(): Promise<AgentStats | null> {
    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[BackendAPI] Skipping getAgentStats - not authenticated');
      return null;
    }

    try {
      const response = await fetch(`${this.baseUrl}/api/agent/stats`, {
        headers: this.getHeaders(),
      });

      // Handle 401/403 gracefully
      if (response.status === 401 || response.status === 403) {
        console.log('[BackendAPI] Authentication required for getAgentStats');
        return null;
      }

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data as AgentStats;
    } catch (error) {
      console.error('[BackendAPI] Error fetching agent stats:', error);
      return null;
    }
  }

  /**
   * Get pending actions that need user confirmation
   */
  async getPendingActions(): Promise<AgentAction[]> {
    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[BackendAPI] Skipping getPendingActions - not authenticated');
      return [];
    }

    try {
      const response = await fetch(`${this.baseUrl}/api/agent/actions/pending`, {
        headers: this.getHeaders(),
      });

      // Handle 401/403 gracefully
      if (response.status === 401 || response.status === 403) {
        console.log('[BackendAPI] Authentication required for getPendingActions');
        return [];
      }

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data.actions || [];
    } catch (error) {
      console.error('[BackendAPI] Error fetching pending actions:', error);
      return [];
    }
  }

  /**
   * Confirm an action (execute it)
   */
  async confirmAction(actionId: number): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api/agent/actions/${actionId}/confirm`, {
        method: 'POST',
        headers: this.getHeaders(),
      });

      return response.ok;
    } catch (error) {
      console.error('[BackendAPI] Error confirming action:', error);
      return false;
    }
  }

  /**
   * Reject an action
   */
  async rejectAction(actionId: number): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api/agent/actions/${actionId}/reject`, {
        method: 'POST',
        headers: this.getHeaders(),
      });

      return response.ok;
    } catch (error) {
      console.error('[BackendAPI] Error rejecting action:', error);
      return false;
    }
  }

  /**
   * Get all emails in a thread, sorted chronologically
   */
  async getEmailThread(threadId: string): Promise<BackendEmail[]> {
    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[BackendAPI] Skipping getEmailThread - not authenticated');
      return [];
    }

    try {
      const response = await fetch(`${this.baseUrl}/api/emails/thread/${threadId}`, {
        headers: this.getHeaders(),
      });

      // Handle 401/403 gracefully
      if (response.status === 401 || response.status === 403) {
        console.log('[BackendAPI] Authentication required for getEmailThread');
        return [];
      }

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data.emails || [];
    } catch (error) {
      console.error('[BackendAPI] Error fetching email thread:', error);
      return [];
    }
  }

  /**
   * Trigger manual email sync
   */
  async triggerSync(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api/agent/sync`, {
        method: 'POST',
        headers: this.getHeaders(),
      });

      return response.ok;
    } catch (error) {
      console.error('[BackendAPI] Error triggering sync:', error);
      return false;
    }
  }

  /**
   * Check backend health
   */
  async healthCheck(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api/health`);
      return response.ok;
    } catch (error) {
      return false;
    }
  }

  /**
   * Convert backend email format to frontend Email type
   */
  convertToFrontendEmail(backendEmail: BackendEmail): any {
    // Parse timestamp safely
    let timestamp: Date | undefined;
    if (backendEmail.received_at) {
      const parsed = new Date(backendEmail.received_at);
      timestamp = isNaN(parsed.getTime()) ? undefined : parsed;
    }

    return {
      id: backendEmail.id,
      threadId: backendEmail.thread_id,
      subject: backendEmail.subject,
      from: backendEmail.from_email,
      to: backendEmail.to_email,
      snippet: backendEmail.snippet,
      body: backendEmail.body,
      labels: backendEmail.labels,
      date: backendEmail.received_at,
      timestamp: timestamp, // Add timestamp as Date object for EmailBundler
      unread: backendEmail.labels.includes('UNREAD'),
      classification: backendEmail.classification, // Include classification data
    };
  }
}

// Export singleton instance
export const backendAPI = new BackendAPIService();
