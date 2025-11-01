import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import io, { Socket } from 'socket.io-client';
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
  archiveEmail: (emailId: string) => Promise<boolean>;
  markAsRead: (emailId: string) => Promise<boolean>;
  refreshEmails: () => Promise<void>;
}

const EmailContext = createContext<EmailContextValue | undefined>(undefined);

export function EmailProvider({ children }: { children: ReactNode }) {
  const [emails, setEmails] = useState<Email[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [socket, setSocket] = useState<Socket | null>(null);

  // Initialize Socket.IO connection
  useEffect(() => {
    // Wait for JWT auth to be ready before connecting Socket.IO
    const connectSocket = () => {
      const token = jwtAuth.getToken();

      const socketInstance = io('http://localhost:5002', {
        query: {
          token: token || '', // Include JWT token for authentication
        },
        transports: ['websocket', 'polling'],
        reconnection: true,
        reconnectionAttempts: 5,
        reconnectionDelay: 1000,
      });

      socketInstance.on('connect', () => {
        console.log('[EmailContext] ✅ Connected to Socket.IO');
      });

      socketInstance.on('disconnect', () => {
        console.log('[EmailContext] ⚠️  Disconnected from Socket.IO');
      });

      socketInstance.on('connect_error', (error) => {
        console.error('[EmailContext] ❌ Socket.IO connection error:', error.message);
      });

      socketInstance.on('error', (error) => {
        console.error('[EmailContext] ❌ Socket.IO error:', error);
      });

      // Listen for email state changes from backend
      socketInstance.on('email_deleted', (data: { email_id: string }) => {
        console.log('[EmailContext] Email deleted:', data.email_id);
        setEmails(prev => prev.filter(e => e.id !== data.email_id));
      });

      socketInstance.on('email_archived', (data: { email_id: string }) => {
        console.log('[EmailContext] Email archived:', data.email_id);
        setEmails(prev => prev.filter(e => e.id !== data.email_id));
      });

      socketInstance.on('email_read', (data: { email_id: string }) => {
        console.log('[EmailContext] Email marked as read:', data.email_id);
        setEmails(prev => prev.map(e =>
          e.id === data.email_id ? { ...e, unread: false } : e
        ));
      });

      setSocket(socketInstance);

      return () => {
        socketInstance.disconnect();
      };
    };

    // If JWT is not ready yet, wait 1 second and retry
    if (!jwtAuth.isAuthenticated()) {
      console.log('[EmailContext] Waiting for JWT authentication...');
      const timeout = setTimeout(() => {
        connectSocket();
      }, 1000);
      return () => clearTimeout(timeout);
    } else {
      return connectSocket();
    }
  }, []);

  // Convert backend email format to frontend Email type
  const convertBackendEmail = useCallback((backendEmail: any): Email => {
    return {
      id: backendEmail.id,
      threadId: backendEmail.thread_id || undefined,
      from: backendEmail.from_email || 'Unknown Sender',
      to: backendEmail.to_email || '',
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

  const archiveEmail = useCallback(async (emailId: string): Promise<boolean> => {
    try {
      console.log('[EmailContext] Archiving email:', emailId);

      const response = await fetch(`http://localhost:5002/api/email/${emailId}/archive`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });

      if (!response.ok) {
        throw new Error('Failed to archive email');
      }

      // Optimistic update (will be confirmed by Socket.IO event)
      setEmails(prev => prev.filter(e => e.id !== emailId));
      return true;
    } catch (err) {
      console.error('[EmailContext] Archive error:', err);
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
    archiveEmail,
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
