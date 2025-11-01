/**
 * Gmail API Adapter
 *
 * Implements EmailAdapter interface for Gmail using Google's Gmail API.
 * Handles fetching, sending, modifying, archiving, and deleting emails.
 */

import type { Email, EmailFilter, EmailDraft, EmailAdapter } from '../types';
import { oauthManager } from '../auth/OAuthManager';
import { tokenStorage } from '../auth/TokenStorage';
import { policyService } from '../policy/PolicyService';
import { featureFlagsService } from '../config/FeatureFlagsService';

const GMAIL_API_BASE = 'https://gmail.googleapis.com/gmail/v1/users/me';

class GmailAdapter implements EmailAdapter {
  name = 'Gmail';
  private accountId: string | null = null;

  /**
   * Connect to Gmail (ensure account is authenticated)
   */
  async connect(): Promise<boolean> {
    try {
      // Get default Google account
      const account = await tokenStorage.getDefaultAccount('google');

      if (!account) {
        console.log('[GmailAdapter] No Google account found, starting OAuth flow...');

        // Check if in demo mode
        if (featureFlagsService.isEnabled('demo_mode')) {
          console.log('[GmailAdapter] Demo mode enabled, using mock data');
          return false;
        }

        // Start OAuth flow
        const newAccount = await oauthManager.startAuthFlow('google', [
          'email.read',
          'email.send',
          'email.modify',
        ]);

        if (!newAccount) {
          console.error('[GmailAdapter] OAuth flow cancelled or failed');
          return false;
        }

        this.accountId = newAccount.id;
      } else {
        this.accountId = account.id;
      }

      console.log('[GmailAdapter] Connected to Gmail');
      return true;
    } catch (error) {
      console.error('[GmailAdapter] Connection error:', error);
      return false;
    }
  }

  /**
   * Fetch emails from Gmail
   */
  async fetchEmails(filter?: EmailFilter): Promise<Email[]> {
    if (!this.accountId) {
      throw new Error('Not connected to Gmail');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    // Build query
    const query = this.buildQuery(filter);
    const maxResults = filter?.limit || 50;

    // Fetch message IDs
    const listUrl = `${GMAIL_API_BASE}/messages?q=${encodeURIComponent(query)}&maxResults=${maxResults}`;

    const listResponse = await fetch(listUrl, {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!listResponse.ok) {
      throw new Error(`Failed to fetch emails: ${listResponse.statusText}`);
    }

    const listData = await listResponse.json();
    const messageIds: string[] = listData.messages?.map((m: { id: string }) => m.id) || [];

    if (messageIds.length === 0) {
      return [];
    }

    // Fetch full message details in parallel (max 10 at a time)
    const emails: Email[] = [];
    const batchSize = 10;

    for (let i = 0; i < messageIds.length; i += batchSize) {
      const batch = messageIds.slice(i, i + batchSize);
      const batchEmails = await Promise.all(
        batch.map((id) => this.fetchEmail(id, token))
      );
      emails.push(...batchEmails.filter((e): e is Email => e !== null));
    }

    return emails;
  }

  /**
   * Fetch a single email by ID
   */
  private async fetchEmail(id: string, token: string): Promise<Email | null> {
    try {
      const url = `${GMAIL_API_BASE}/messages/${id}?format=full`;

      const response = await fetch(url, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        console.error(`[GmailAdapter] Failed to fetch email ${id}:`, response.statusText);
        return null;
      }

      const data = await response.json();
      return this.parseGmailMessage(data);
    } catch (error) {
      console.error(`[GmailAdapter] Error fetching email ${id}:`, error);
      return null;
    }
  }

  /**
   * Parse Gmail API message to our Email type
   */
  private parseGmailMessage(message: unknown): Email {
    const data = message as {
      id: string;
      threadId: string;
      labelIds: string[];
      snippet: string;
      payload: {
        headers: Array<{ name: string; value: string }>;
        body?: { data?: string; size: number };
        parts?: Array<{
          mimeType: string;
          body?: { data?: string };
          filename?: string;
        }>;
      };
      internalDate: string;
    };

    const headers = data.payload.headers;
    const getHeader = (name: string) =>
      headers.find((h) => h.name.toLowerCase() === name.toLowerCase())?.value || '';

    // Get body
    let body = '';
    if (data.payload.body?.data) {
      body = this.decodeBase64Url(data.payload.body.data);
    } else if (data.payload.parts) {
      // Find text/plain or text/html part
      const textPart = data.payload.parts.find(
        (p) => p.mimeType === 'text/plain' || p.mimeType === 'text/html'
      );
      if (textPart?.body?.data) {
        body = this.decodeBase64Url(textPart.body.data);
      }
    }

    // Get attachments
    const attachments =
      data.payload.parts
        ?.filter((p) => p.filename && p.filename.length > 0)
        .map((p) => ({
          filename: p.filename!,
          mimeType: p.mimeType,
          size: 0, // Would need additional API call to get size
        })) || [];

    return {
      id: data.id,
      threadId: data.threadId,
      from: getHeader('From'),
      to: getHeader('To'),
      cc: getHeader('Cc') ? getHeader('Cc').split(',').map((s) => s.trim()) : undefined,
      subject: getHeader('Subject'),
      body,
      snippet: data.snippet,
      timestamp: new Date(parseInt(data.internalDate)),
      labels: data.labelIds,
      attachments: attachments.length > 0 ? attachments : undefined,
      inReplyTo: getHeader('In-Reply-To') || undefined,
    };
  }

  /**
   * Send an email
   */
  async sendEmail(draft: EmailDraft): Promise<void> {
    if (!this.accountId) {
      throw new Error('Not connected to Gmail');
    }

    // Request consent before sending
    const consent = await policyService.requestConfirmation({
      type: 'send_email',
      category: 'email',
      targets: Array.isArray(draft.to) ? draft.to : [draft.to],
      description: `Send email to ${Array.isArray(draft.to) ? draft.to.join(', ') : draft.to}: "${draft.subject}"`,
      metadata: { draft },
    });

    if (!consent) {
      console.log('[GmailAdapter] Send email cancelled by user');
      return;
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    // Build RFC 2822 message
    const message = this.buildRFC2822Message(draft);

    // Encode message
    const encodedMessage = this.encodeBase64Url(message);

    // Send via Gmail API
    const url = `${GMAIL_API_BASE}/messages/send`;

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        raw: encodedMessage,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to send email: ${response.statusText}`);
    }

    console.log('[GmailAdapter] Email sent successfully');
  }

  /**
   * Modify email labels
   */
  async modifyLabels(
    emailId: string,
    addLabels: string[],
    removeLabels: string[]
  ): Promise<void> {
    if (!this.accountId) {
      throw new Error('Not connected to Gmail');
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    const url = `${GMAIL_API_BASE}/messages/${emailId}/modify`;

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        addLabelIds: addLabels,
        removeLabelIds: removeLabels,
      }),
    });

    if (!response.ok) {
      throw new Error(`Failed to modify labels: ${response.statusText}`);
    }
  }

  /**
   * Archive an email (remove INBOX label)
   */
  async archiveEmail(emailId: string): Promise<void> {
    await this.modifyLabels(emailId, [], ['INBOX']);
    console.log('[GmailAdapter] Email archived:', emailId);
  }

  /**
   * Delete an email (move to trash)
   */
  async deleteEmail(emailId: string): Promise<void> {
    if (!this.accountId) {
      throw new Error('Not connected to Gmail');
    }

    // Request consent before deleting
    const consent = await policyService.requestConfirmation({
      type: 'delete_email',
      category: 'email',
      targets: [emailId],
      description: `Delete email ${emailId}`,
    });

    if (!consent) {
      console.log('[GmailAdapter] Delete email cancelled by user');
      return;
    }

    const token = await oauthManager.getValidToken(this.accountId);
    if (!token) {
      throw new Error('Failed to get valid access token');
    }

    const url = `${GMAIL_API_BASE}/messages/${emailId}/trash`;

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to delete email: ${response.statusText}`);
    }

    console.log('[GmailAdapter] Email deleted:', emailId);
  }

  /**
   * Build Gmail query from filter
   */
  private buildQuery(filter?: EmailFilter): string {
    const parts: string[] = [];

    if (filter?.from) {
      parts.push(`from:${filter.from}`);
    }

    if (filter?.to) {
      parts.push(`to:${filter.to}`);
    }

    if (filter?.subject) {
      parts.push(`subject:${filter.subject}`);
    }

    if (filter?.labels && filter.labels.length > 0) {
      parts.push(...filter.labels.map((label) => `label:${label}`));
    }

    if (filter?.hasAttachment) {
      parts.push('has:attachment');
    }

    if (filter?.isUnread !== undefined) {
      parts.push(filter.isUnread ? 'is:unread' : 'is:read');
    }

    if (filter?.afterDate) {
      const dateStr = filter.afterDate.toISOString().split('T')[0];
      parts.push(`after:${dateStr}`);
    }

    if (filter?.beforeDate) {
      const dateStr = filter.beforeDate.toISOString().split('T')[0];
      parts.push(`before:${dateStr}`);
    }

    return parts.length > 0 ? parts.join(' ') : 'in:inbox';
  }

  /**
   * Build RFC 2822 email message
   */
  private buildRFC2822Message(draft: EmailDraft): string {
    const lines: string[] = [];

    lines.push(`To: ${Array.isArray(draft.to) ? draft.to.join(', ') : draft.to}`);

    if (draft.cc) {
      const cc = Array.isArray(draft.cc) ? draft.cc.join(', ') : draft.cc;
      lines.push(`Cc: ${cc}`);
    }

    if (draft.bcc) {
      const bcc = Array.isArray(draft.bcc) ? draft.bcc.join(', ') : draft.bcc;
      lines.push(`Bcc: ${bcc}`);
    }

    lines.push(`Subject: ${draft.subject}`);

    if (draft.inReplyTo) {
      lines.push(`In-Reply-To: ${draft.inReplyTo}`);
      lines.push(`References: ${draft.inReplyTo}`);
    }

    lines.push('Content-Type: text/plain; charset=utf-8');
    lines.push('');
    lines.push(draft.body);

    return lines.join('\r\n');
  }

  /**
   * Encode string to base64url
   */
  private encodeBase64Url(str: string): string {
    return btoa(unescape(encodeURIComponent(str)))
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=+$/, '');
  }

  /**
   * Decode base64url string
   */
  private decodeBase64Url(str: string): string {
    // Add padding if necessary
    const padded = str + '=='.substring(0, (3 * str.length) % 4);

    // Replace URL-safe characters
    const base64 = padded.replace(/-/g, '+').replace(/_/g, '/');

    // Decode
    return decodeURIComponent(escape(atob(base64)));
  }
}

// Singleton instance
export const gmailAdapter = new GmailAdapter();

// Export the class for testing
export { GmailAdapter };
