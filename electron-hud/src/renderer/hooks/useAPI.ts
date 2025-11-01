import { useState, useEffect } from 'react';
import { apiCache } from '../services/core/APICache';
import { jwtAuth } from '../services/auth/JWTAuthService';

const API_URL = 'http://localhost:5002/api';

/**
 * Get headers with JWT authentication
 */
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

interface Email {
  id: string;
  from: string;
  subject: string;
  snippet: string;
  category: string;
  timestamp: string;
}

interface CalendarEvent {
  id: string;
  title: string;
  start: string;
  end: string;
  attendees?: string[];
}

interface APIResponse<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  refetch: () => Promise<void>;
}

export function useEmails(): APIResponse<{ emails: Record<string, Email[]> }> {
  const [data, setData] = useState<{ emails: Record<string, Email[]> } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);

      // Use APICache for request deduplication and caching
      const result = await apiCache.get(
        'emails:all',
        async () => {
          const response = await fetch(`${API_URL}/emails`, {
            headers: getAuthHeaders(),
          });
          if (!response.ok) throw new Error('Failed to fetch emails');
          return response.json();
        },
        30000 // 30 second cache
      );

      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Refresh every 30 seconds (cache will handle deduplication)
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  return { data, loading, error, refetch: fetchData };
}

export function useCalendarEvents(days: number = 1): APIResponse<{ events: CalendarEvent[] }> {
  const [data, setData] = useState<{ events: CalendarEvent[] } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);

      // Use APICache for request deduplication and caching
      const result = await apiCache.get(
        `calendar:events:${days}`,
        async () => {
          const response = await fetch(`${API_URL}/calendar/events?days=${days}`, {
            headers: getAuthHeaders(),
          });
          if (!response.ok) throw new Error('Failed to fetch calendar events');
          return response.json();
        },
        60000 // 1 minute cache for calendar
      );

      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error');
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // Refresh every 60 seconds (cache will handle deduplication)
    const interval = setInterval(fetchData, 60000);
    return () => clearInterval(interval);
  }, [days]);

  return { data, loading, error, refetch: fetchData };
}

export function useHealthCheck() {
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await fetch(`${API_URL}/health`);
        setConnected(response.ok);
      } catch {
        setConnected(false);
      }
    };

    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return connected;
}

// Action functions
export async function sendChatMessage(message: string): Promise<string> {
  const response = await fetch(`${API_URL}/chat`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({ message }),
  });

  if (!response.ok) throw new Error('Failed to send message');
  const result = await response.json();
  return result.response;
}

export async function archiveEmail(emailId: string, markRead = true): Promise<void> {
  // Invalidate cache immediately (optimistic)
  apiCache.invalidatePattern('emails:*');

  const response = await fetch(`${API_URL}/email/${emailId}/archive`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({ mark_read: markRead }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'Failed to archive email' }));
    // Re-invalidate on error to force refresh
    apiCache.invalidatePattern('emails:*');
    throw new Error(error.error || 'Failed to archive email');
  }
}

export async function deleteEmail(emailId: string): Promise<void> {
  // Invalidate cache immediately (optimistic)
  apiCache.invalidatePattern('emails:*');

  const response = await fetch(`${API_URL}/email/${emailId}/delete`, {
    method: 'POST',
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'Failed to delete email' }));
    // Re-invalidate on error to force refresh
    apiCache.invalidatePattern('emails:*');
    throw new Error(error.error || 'Failed to delete email');
  }
}

export async function sendEmail(
  to: string,
  subject: string,
  body: string,
  threadId?: string
): Promise<void> {
  const response = await fetch(`${API_URL}/email/send`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({ to, subject, body, thread_id: threadId }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'Failed to send email' }));
    throw new Error(error.error || 'Failed to send email');
  }

  // Invalidate cache after sending to refresh inbox
  apiCache.invalidatePattern('emails:*');
}

export interface DraftReplyResponse {
  draft: string;
  subject: string;
  tone?: string;
}

export async function draftReply(
  email: Email,
  instructions?: string,
  includeCalendar = false
): Promise<DraftReplyResponse> {
  const response = await fetch(`${API_URL}/draft`, {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({
      email,
      instructions,
      include_calendar: includeCalendar,
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'Failed to draft reply' }));
    throw new Error(error.error || 'Failed to draft reply');
  }

  return response.json();
}
