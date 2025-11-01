import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import type { Email } from '../services/types';
import { jwtAuth } from '../services/auth/JWTAuthService';

// Helper to get auth headers
function getAuthHeaders(): HeadersInit {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
  };
  const authHeader = jwtAuth.getAuthHeader();
  if (authHeader) {
    headers['Authorization'] = authHeader;
  }
  return headers;
}

interface EmailContextValue {
  emails: Email[];
  loading: boolean;
  error: string | null;
  deleteEmail: (emailId: string) => Promise<boolean>;
  doneWithEmail: (emailId: string) => Promise<boolean>; // Mark as read + remove from inbox (was "archive")
  markAsRead: (emailId: string) => Promise<boolean>;
  refreshEmails: () => Promise<void>;
}

const EmailContext = createContext<EmailContextValue | undefined>(undefined);

export function EmailProvider({ children }: { children: ReactNode }) {
  const [emails, setEmails] = useState<Email[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Convert backend email format to frontend Email type
  const convertBackendEmail = useCallback((backendEmail: any): Email => {
    return {
      id: backendEmail.id,
      threadId: backendEmail.thread_id || undefined,
      from: backendEmail.from_email || backendEmail.from_name || 'Unknown Sender',
      from_name: backendEmail.from_name || '',
      from_email: backendEmail.from_email || '',
      to: backendEmail.to_email || '',
      to_email: backendEmail.to_email || '',
      subject: backendEmail.subject || '(No Subject)',
      body: backendEmail.body || '',
      snippet: backendEmail.snippet || '',
      timestamp: backendEmail.received_at ? new Date(backendEmail.received_at) : new Date(),
      labels: backendEmail.labels || [],
      // Preserve backend classification for intelligent suggestions
      classification: backendEmail.classification,
      unread: backendEmail.labels?.includes('UNREAD') || false,
    } as any; // Use 'as any' to allow extra fields
  }, []);

  const refreshEmails = useCallback(async () => {
    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[EmailContext] Skipping email fetch - not authenticated');
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError(null);

      const response = await fetch('http://localhost:5002/api/emails?max_results=50', {
        headers: getAuthHeaders(),
      });

      // Handle 401/403 gracefully (OAuth not configured)
      if (response.status === 401 || response.status === 403) {
        console.log('[EmailContext] Authentication required - OAuth not configured');
        setLoading(false);
        return;
      }

      if (!response.ok) throw new Error('Failed to fetch emails');

      const data = await response.json();
      const convertedEmails = (data.emails || []).map(convertBackendEmail);
      setEmails(convertedEmails);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load emails';
      setError(message);
      console.error('[EmailContext] Error fetching emails:', err);
    } finally {
      setLoading(false);
    }
  }, [convertBackendEmail]);

  // Fetch emails on mount, but wait for JWT authentication
  useEffect(() => {
    // Wait for JWT to be ready before fetching emails
    const waitForAuthAndFetch = async () => {
      // Poll for JWT readiness
      let attempts = 0;
      while (!jwtAuth.isAuthenticated() && attempts < 30) {
        console.log('[EmailContext] Waiting for JWT... attempt', attempts + 1);
        await new Promise(resolve => setTimeout(resolve, 100));
        attempts++;
      }

      if (jwtAuth.isAuthenticated()) {
        console.log('[EmailContext] JWT ready, fetching emails...');
        refreshEmails();
      } else {
        console.error('[EmailContext] JWT not ready after 3 seconds');
      }
    };

    waitForAuthAndFetch();
  }, [refreshEmails]);

  const deleteEmail = useCallback(async (emailId: string): Promise<boolean> => {
    try {
      console.log('[EmailContext] Deleting email:', emailId);

      const response = await fetch(`http://localhost:5002/api/email/${emailId}/delete`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error('Failed to delete email');
      }

      // Optimistic update (will be confirmed by Socket.IO event)
      setEmails(prev => prev.filter(e => e.id !== emailId));
      return true;
    } catch (err) {
      console.error('[EmailContext] Delete error:', err);
      return false;
    }
  }, []);

  const doneWithEmail = useCallback(async (emailId: string): Promise<boolean> => {
    try {
      console.log('[EmailContext] Marking email as done (read + remove from inbox):', emailId);

      const response = await fetch(`http://localhost:5002/api/email/${emailId}/archive`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error('Failed to mark email as done');
      }

      // Optimistic update - remove from queue immediately
      setEmails(prev => prev.filter(e => e.id !== emailId));
      return true;
    } catch (err) {
      console.error('[EmailContext] Done error:', err);
      return false;
    }
  }, []);

  const markAsRead = useCallback(async (emailId: string): Promise<boolean> => {
    try {
      console.log('[EmailContext] Marking email as read:', emailId);

      const response = await fetch(`http://localhost:5002/api/email/${emailId}/read`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error('Failed to mark email as read');
      }

      // Optimistic update (will be confirmed by Socket.IO event)
      setEmails(prev => prev.map(e =>
        e.id === emailId ? { ...e, unread: false } : e
      ));
      return true;
    } catch (err) {
      console.error('[EmailContext] Mark read error:', err);
      return false;
    }
  }, []);

  const value: EmailContextValue = {
    emails,
    loading,
    error,
    deleteEmail,
    doneWithEmail,
    markAsRead,
    refreshEmails,
  };

  return (
    <EmailContext.Provider value={value}>
      {children}
    </EmailContext.Provider>
  );
}

export function useEmails() {
  const context = useContext(EmailContext);
  if (!context) {
    throw new Error('useEmails must be used within EmailProvider');
  }
  return context;
}
