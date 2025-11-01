/**
 * Task Extractor Service
 * Extracts actionable tasks from emails with owners, due dates, and priorities
 * Part of M2: Action extraction
 */

import type { Email, Task, Priority } from '../types';

const ACTION_VERBS = [
  'review', 'send', 'prepare', 'schedule', 'call', 'email', 'reply', 'respond',
  'complete', 'finish', 'submit', 'provide', 'update', 'check', 'confirm',
  'approve', 'sign', 'read', 'analyze', 'create', 'draft', 'book'
];

const URGENCY_INDICATORS = {
  urgent: ['asap', 'urgent', 'immediately', 'right away', 'by eod', 'today'],
  high: ['this week', 'by friday', 'soon', 'quick', 'priority'],
  normal: ['next week', 'when you can', 'sometime'],
  low: ['eventually', 'no rush', 'whenever'],
};

export class TaskExtractor {
  /**
   * Extract tasks from an email
   */
  extractTasks(email: Email): Task[] {
    const tasks: Task[] = [];
    const text = `${email.subject} ${email.body}`.toLowerCase();

    // Pattern 1: "Please [action]..."
    const pleasePattern = /please\s+([\w\s]+?)(?:\.|,|$)/gi;
    let match;

    while ((match = pleasePattern.exec(text)) !== null) {
      const action = match[1].trim();
      if (this.isValidAction(action)) {
        tasks.push(this.createTask(email, action));
      }
    }

    // Pattern 2: "Can you [action]..."
    const canYouPattern = /can you\s+([\w\s]+?)(?:\?|\.|,|$)/gi;
    while ((match = canYouPattern.exec(text)) !== null) {
      const action = match[1].trim();
      if (this.isValidAction(action)) {
        tasks.push(this.createTask(email, action));
      }
    }

    // Pattern 3: "Need to [action]..."
    const needToPattern = /(?:need to|needs? to)\s+([\w\s]+?)(?:\.|,|$)/gi;
    while ((match = needToPattern.exec(text)) !== null) {
      const action = match[1].trim();
      if (this.isValidAction(action)) {
        tasks.push(this.createTask(email, action));
      }
    }

    // Pattern 4: Bulleted lists with action items
    const bulletPattern = /^[\s]*[-*•]\s*(.+)$/gm;
    const bodyLines = email.body.split('\n');
    bodyLines.forEach(line => {
      const bulletMatch = bulletPattern.exec(line);
      if (bulletMatch && this.isValidAction(bulletMatch[1])) {
        tasks.push(this.createTask(email, bulletMatch[1].trim()));
      }
    });

    return tasks;
  }

  /**
   * Extract tasks from multiple emails
   */
  extractBatch(emails: Email[]): Task[] {
    return emails.flatMap(email => this.extractTasks(email));
  }

  /**
   * Create a task from extracted action
   */
  private createTask(email: Email, action: string): Task {
    return {
      id: `task-${email.id}-${Date.now()}`,
      title: this.cleanAction(action),
      description: `From email: ${email.subject}`,
      source: 'email',
      sourceId: email.id,
      owner: this.extractOwner(email, action),
      dueDate: this.extractDueDate(email.body),
      priority: this.determinePriority(email.subject + ' ' + email.body),
      estimatedMinutes: this.estimateEffort(action),
      status: 'pending',
      tags: this.extractTags(email),
      createdAt: new Date(),
    };
  }

  /**
   * Check if text contains a valid action
   */
  private isValidAction(text: string): boolean {
    const words = text.toLowerCase().split(/\s+/);
    return ACTION_VERBS.some(verb => words.includes(verb));
  }

  /**
   * Clean up action text
   */
  private cleanAction(action: string): string {
    // Remove common prefixes
    let cleaned = action
      .replace(/^(please|can you|could you|would you|need to|needs to)\s+/i, '')
      .trim();

    // Capitalize first letter
    cleaned = cleaned.charAt(0).toUpperCase() + cleaned.slice(1);

    // Limit length
    if (cleaned.length > 100) {
      cleaned = cleaned.substring(0, 97) + '...';
    }

    return cleaned;
  }

  /**
   * Extract owner/assignee from email
   */
  private extractOwner(email: Email, action: string): string | undefined {
    // Check for "you" or "your" - means it's for the recipient (user)
    if (/\byou\b|\byour\b/i.test(action)) {
      return 'me';
    }

    // Check for explicit names
    const namePattern = /\b([A-Z][a-z]+)\s+(should|will|can)\b/;
    const match = action.match(namePattern);
    if (match) {
      return match[1];
    }

    // Default to me if from someone else
    return 'me';
  }

  /**
   * Extract due date from email body
   */
  private extractDueDate(body: string): Date | undefined {
    const today = new Date();

    // Check for specific dates
    if (/by eod|by end of day|today/i.test(body)) {
      today.setHours(17, 0, 0, 0);
      return today;
    }

    if (/tomorrow/i.test(body)) {
      const tomorrow = new Date(today);
      tomorrow.setDate(tomorrow.getDate() + 1);
      tomorrow.setHours(17, 0, 0, 0);
      return tomorrow;
    }

    if (/this week|by friday/i.test(body)) {
      const friday = new Date(today);
      const daysUntilFriday = (5 - today.getDay() + 7) % 7 || 7;
      friday.setDate(friday.getDate() + daysUntilFriday);
      friday.setHours(17, 0, 0, 0);
      return friday;
    }

    if (/next week/i.test(body)) {
      const nextWeek = new Date(today);
      nextWeek.setDate(nextWeek.getDate() + 7);
      nextWeek.setHours(17, 0, 0, 0);
      return nextWeek;
    }

    return undefined;
  }

  /**
   * Determine priority based on urgency indicators
   */
  private determinePriority(text: string): Priority {
    const lower = text.toLowerCase();

    for (const [priority, indicators] of Object.entries(URGENCY_INDICATORS)) {
      if (indicators.some(indicator => lower.includes(indicator))) {
        return priority as Priority;
      }
    }

    return 'normal';
  }

  /**
   * Estimate effort in minutes
   */
  private estimateEffort(action: string): number {
    const lower = action.toLowerCase();

    if (/quick|brief|short/i.test(lower)) return 15;
    if (/review|read|check/i.test(lower)) return 30;
    if (/prepare|draft|create/i.test(lower)) return 60;
    if (/analyze|research|deep/i.test(lower)) return 120;

    return 30; // default
  }

  /**
   * Extract tags from email
   */
  private extractTags(email: Email): string[] {
    const tags: string[] = [];

    const lower = email.subject.toLowerCase();

    if (lower.includes('meeting')) tags.push('meeting');
    if (lower.includes('urgent')) tags.push('urgent');
    if (lower.includes('review')) tags.push('review');
    if (lower.includes('invoice') || lower.includes('payment')) tags.push('finance');
    if (lower.includes('customer') || lower.includes('client')) tags.push('customer');

    return tags;
  }
}

export const taskExtractor = new TaskExtractor();
