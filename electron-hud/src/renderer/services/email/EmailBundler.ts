/**
 * Email Bundler Service
 * Groups emails by sender, topic, or thread for easier triage
 * Part of M2: Enhanced inbox command
 */

import type { Email, EmailBundle } from '../types';

export class EmailBundler {
  /**
   * Safely get timestamp for sorting (handles undefined/invalid timestamps)
   */
  private getTimestamp(email: Email): number {
    if (!email.timestamp) {
      return 0; // Put emails without timestamps at the end
    }
    if (email.timestamp instanceof Date) {
      return email.timestamp.getTime();
    }
    // Try to parse if it's a string
    const parsed = new Date(email.timestamp as any);
    return isNaN(parsed.getTime()) ? 0 : parsed.getTime();
  }

  /**
   * Bundle emails by sender
   */
  bundleBySender(emails: Email[]): EmailBundle[] {
    const senderMap = new Map<string, Email[]>();

    emails.forEach(email => {
      const sender = email.from;
      if (!senderMap.has(sender)) {
        senderMap.set(sender, []);
      }
      senderMap.get(sender)!.push(email);
    });

    return Array.from(senderMap.entries())
      .filter(([_, emails]) => emails.length >= 2) // Only bundle if 2+ emails
      .map(([sender, emails]) => ({
        id: `sender-${sender}`,
        type: 'sender' as const,
        title: `${emails.length} emails from ${this.extractName(sender)}`,
        emails: emails.sort((a, b) => this.getTimestamp(b) - this.getTimestamp(a)),
        summary: this.generateSenderSummary(emails),
        actionable: this.isActionable(emails),
      }));
  }

  /**
   * Bundle emails by thread
   */
  bundleByThread(emails: Email[]): EmailBundle[] {
    const threadMap = new Map<string, Email[]>();

    emails.forEach(email => {
      const threadId = email.threadId || email.id;
      if (!threadMap.has(threadId)) {
        threadMap.set(threadId, []);
      }
      threadMap.get(threadId)!.push(email);
    });

    return Array.from(threadMap.entries())
      .filter(([_, emails]) => emails.length >= 2)
      .map(([threadId, emails]) => ({
        id: `thread-${threadId}`,
        type: 'thread' as const,
        title: emails[0].subject,
        emails: emails.sort((a, b) => this.getTimestamp(a) - this.getTimestamp(b)),
        summary: this.generateThreadSummary(emails),
        actionable: this.isActionable(emails),
      }));
  }

  /**
   * Bundle emails by topic using simple keyword matching
   * In production, would use ML clustering
   */
  bundleByTopic(emails: Email[]): EmailBundle[] {
    const topics = [
      { name: 'Invoices & Payments', keywords: ['invoice', 'payment', 'receipt', 'bill', 'charge'] },
      { name: 'Meetings & Calls', keywords: ['meeting', 'call', 'schedule', 'calendar', 'sync'] },
      { name: 'Support & Issues', keywords: ['support', 'issue', 'problem', 'help', 'bug', 'error'] },
      { name: 'Marketing', keywords: ['newsletter', 'promotion', 'sale', 'offer', 'discount'] },
      { name: 'Social Updates', keywords: ['notification', 'mentioned', 'liked', 'comment', 'follow'] },
    ];

    const bundles: EmailBundle[] = [];

    topics.forEach(topic => {
      const matching = emails.filter(email =>
        topic.keywords.some(keyword =>
          email.subject.toLowerCase().includes(keyword) ||
          email.snippet.toLowerCase().includes(keyword)
        )
      );

      if (matching.length >= 2) {
        bundles.push({
          id: `topic-${topic.name.replace(/\s+/g, '-').toLowerCase()}`,
          type: 'topic',
          title: `${matching.length} ${topic.name}`,
          emails: matching.sort((a, b) => this.getTimestamp(b) - this.getTimestamp(a)),
          summary: `${matching.length} emails about ${topic.name.toLowerCase()}`,
          actionable: this.isActionable(matching),
        });
      }
    });

    return bundles;
  }

  /**
   * Get all bundles (sender, thread, topic)
   */
  getAllBundles(emails: Email[]): EmailBundle[] {
    return [
      ...this.bundleBySender(emails),
      ...this.bundleByThread(emails),
      ...this.bundleByTopic(emails),
    ];
  }

  /**
   * Generate summary for sender bundle
   */
  private generateSenderSummary(emails: Email[]): string {
    if (emails.length === 2) {
      return `2 emails from ${this.extractName(emails[0].from)}`;
    }
    const latest = emails[0];
    return `${emails.length} emails, most recent: "${latest.subject}"`;
  }

  /**
   * Generate summary for thread bundle
   */
  private generateThreadSummary(emails: Email[]): string {
    return `${emails.length} messages in this thread`;
  }

  /**
   * Check if bundle contains actionable emails
   */
  private isActionable(emails: Email[]): boolean {
    const actionKeywords = ['?', 'please', 'need', 'asap', 'urgent', 'reply', 'respond'];
    return emails.some(email =>
      actionKeywords.some(keyword =>
        email.subject.toLowerCase().includes(keyword) ||
        email.snippet.toLowerCase().includes(keyword)
      )
    );
  }

  /**
   * Extract name from email address
   */
  private extractName(email: string | undefined): string {
    if (!email) return 'Unknown Sender';

    if (!email.includes('@')) return email;

    const namePart = email.split('@')[0];
    return namePart
      .split(/[._-]/)
      .map(word => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  }
}

export const emailBundler = new EmailBundler();
