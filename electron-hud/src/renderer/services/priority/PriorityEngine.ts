/**
 * Priority Engine
 * Blends signals to score and rank emails, tasks, and meetings
 * Part of M5: Priority & Planning Intelligence
 */

import type {
  Email,
  Task,
  CalendarEvent,
  PrioritySignal,
  PriorityScore,
  Priority,
} from '../types';

export class PriorityEngine {
  // Signal weights (configurable per user)
  private readonly weights = {
    sender_importance: 0.25,
    dollar_value: 0.20,
    deadline: 0.25,
    time_to_impact: 0.15,
    calendar_fragmentation: 0.10,
    user_goal: 0.05,
  };

  /**
   * Score an email
   */
  scoreEmail(email: Email, context?: {
    upcomingEvents?: CalendarEvent[];
    recentInteractions?: Map<string, number>;
  }): PriorityScore {
    const signals: PrioritySignal[] = [];

    // Signal 1: Sender importance
    const senderImportance = this.calculateSenderImportance(
      email.from,
      context?.recentInteractions
    );
    signals.push({
      type: 'sender_importance',
      value: senderImportance,
      weight: this.weights.sender_importance,
      rationale: `Sender has ${senderImportance > 0.7 ? 'high' : 'normal'} importance`,
    });

    // Signal 2: Dollar value
    const dollarValue = this.extractDollarValue(email.body);
    signals.push({
      type: 'dollar_value',
      value: dollarValue,
      weight: this.weights.dollar_value,
      rationale: dollarValue > 0 ? `Mentions $${dollarValue}` : 'No financial value',
    });

    // Signal 3: Deadline urgency
    const deadlineScore = this.calculateDeadlineUrgency(email.body);
    signals.push({
      type: 'deadline',
      value: deadlineScore,
      weight: this.weights.deadline,
      rationale: deadlineScore > 0.7 ? 'Urgent deadline' : 'No immediate deadline',
    });

    // Signal 4: Time to impact
    const timeToImpact = this.calculateTimeToImpact(email.body);
    signals.push({
      type: 'time_to_impact',
      value: timeToImpact,
      weight: this.weights.time_to_impact,
      rationale: 'Impact timeline assessed',
    });

    // Calculate weighted score
    const overall = signals.reduce((sum, signal) => {
      return sum + (signal.value * signal.weight);
    }, 0) * 100; // Scale to 0-100

    return {
      overall,
      signals,
      recommendation: this.getRecommendation(overall),
      reasoning: this.generateReasoning(signals, overall),
    };
  }

  /**
   * Score a task
   */
  scoreTask(task: Task): PriorityScore {
    const signals: PrioritySignal[] = [];

    // Signal 1: Explicit priority
    const priorityMap: Record<Priority, number> = {
      urgent: 1.0,
      high: 0.75,
      normal: 0.5,
      low: 0.25,
    };

    signals.push({
      type: 'deadline',
      value: priorityMap[task.priority],
      weight: 0.3,
      rationale: `Task priority: ${task.priority}`,
    });

    // Signal 2: Due date proximity
    if (task.dueDate) {
      const daysUntilDue = this.daysUntil(task.dueDate);
      const urgency = daysUntilDue < 1 ? 1.0 :
                      daysUntilDue < 3 ? 0.8 :
                      daysUntilDue < 7 ? 0.5 : 0.3;

      signals.push({
        type: 'deadline',
        value: urgency,
        weight: 0.4,
        rationale: `Due in ${daysUntilDue} days`,
      });
    }

    // Signal 3: Source importance
    if (task.source === 'email') {
      signals.push({
        type: 'sender_importance',
        value: 0.6,
        weight: 0.3,
        rationale: 'Extracted from email',
      });
    }

    const overall = signals.reduce((sum, signal) => {
      return sum + (signal.value * signal.weight);
    }, 0) * 100;

    return {
      overall,
      signals,
      recommendation: this.getRecommendation(overall),
      reasoning: this.generateReasoning(signals, overall),
    };
  }

  /**
   * Calculate sender importance
   */
  private calculateSenderImportance(
    sender: string,
    recentInteractions?: Map<string, number>
  ): number {
    // Check recent interaction frequency
    const interactions = recentInteractions?.get(sender) || 0;

    // VIP domains
    const vipDomains = ['ceo', 'board', 'investor', 'customer', 'client'];
    const domain = sender.split('@')[1]?.toLowerCase() || '';
    const isVIP = vipDomains.some(vip => domain.includes(vip));

    if (isVIP) return 0.9;
    if (interactions > 10) return 0.8;
    if (interactions > 5) return 0.6;
    return 0.4;
  }

  /**
   * Extract dollar values from text
   */
  private extractDollarValue(text: string): number {
    const matches = text.match(/\$\s*([\d,]+(?:\.\d{2})?)/g);
    if (!matches) return 0;

    const values = matches.map(match => {
      const num = parseFloat(match.replace(/[$,]/g, ''));
      return num;
    });

    const max = Math.max(...values);

    // Normalize: $10k+ = high value
    if (max >= 10000) return 1.0;
    if (max >= 5000) return 0.8;
    if (max >= 1000) return 0.6;
    if (max >= 100) return 0.4;
    return 0.2;
  }

  /**
   * Calculate deadline urgency
   */
  private calculateDeadlineUrgency(text: string): number {
    const lower = text.toLowerCase();

    if (/asap|urgent|immediately|right away|eod today/i.test(lower)) return 1.0;
    if (/by (?:end of|eod) (?:this )?week|by friday/i.test(lower)) return 0.7;
    if (/this week|soon|priority/i.test(lower)) return 0.5;
    if (/next week/i.test(lower)) return 0.3;

    return 0.2;
  }

  /**
   * Calculate time to impact
   */
  private calculateTimeToImpact(text: string): number {
    const lower = text.toLowerCase();

    // Immediate impact
    if (/blocking|blocker|critical|emergency/i.test(lower)) return 1.0;

    // Near-term impact
    if (/this week|near|short.?term/i.test(lower)) return 0.6;

    // Long-term
    if (/next (?:month|quarter)|long.?term/i.test(lower)) return 0.3;

    return 0.4;
  }

  /**
   * Get recommendation based on score
   */
  private getRecommendation(score: number): PriorityScore['recommendation'] {
    if (score >= 80) return 'act_now';
    if (score >= 60) return 'schedule_today';
    if (score >= 40) return 'schedule_this_week';
    if (score >= 20) return 'backlog';
    return 'delegate';
  }

  /**
   * Generate reasoning text
   */
  private generateReasoning(signals: PrioritySignal[], score: number): string {
    const topSignals = signals
      .sort((a, b) => (b.value * b.weight) - (a.value * a.weight))
      .slice(0, 3);

    const reasons = topSignals
      .filter(s => s.value > 0.5)
      .map(s => s.rationale);

    if (reasons.length === 0) {
      return 'Low priority - no urgent signals detected';
    }

    return reasons.join('; ');
  }

  /**
   * Calculate days until date
   */
  private daysUntil(date: Date): number {
    const now = new Date();
    const diffMs = date.getTime() - now.getTime();
    return Math.ceil(diffMs / (1000 * 60 * 60 * 24));
  }
}

export const priorityEngine = new PriorityEngine();


/**
 * Auto-Scheduler
 * Automatically schedules tasks into calendar based on priority and constraints
 */

import type { TaskSchedulingHold, CalendarConstraints } from '../types';

export class AutoScheduler {
  /**
   * Schedule tasks into calendar holds
   */
  async scheduleTask(
    task: Task,
    calendar: CalendarEvent[],
    constraints: CalendarConstraints
  ): Promise<TaskSchedulingHold | null> {
    // Find next available time slot
    const slot = this.findNextAvailableSlot(
      task.estimatedMinutes || 30,
      calendar,
      constraints
    );

    if (!slot) {
      return null; // No availability
    }

    // Create calendar hold
    const hold: TaskSchedulingHold = {
      taskId: task.id,
      calendarEventId: `task-hold-${task.id}`,
      scheduledTime: slot,
      includesBuffer: true,
      includesTravelTime: false,
    };

    return hold;
  }

  /**
   * Find next available slot that fits duration
   */
  private findNextAvailableSlot(
    durationMinutes: number,
    calendar: CalendarEvent[],
    constraints: CalendarConstraints
  ): { start: Date; end: Date; durationMinutes: number } | null {
    const now = new Date();
    const endOfWeek = new Date(now);
    endOfWeek.setDate(endOfWeek.getDate() + 7);

    // Check each day
    for (let day = new Date(now); day < endOfWeek; day.setDate(day.getDate() + 1)) {
      const daySlots = this.getDaySlots(day, constraints);

      for (const slot of daySlots) {
        if (this.isSlotAvailable(slot, calendar, durationMinutes)) {
          return {
            start: slot.start,
            end: new Date(slot.start.getTime() + durationMinutes * 60000),
            durationMinutes,
          };
        }
      }
    }

    return null;
  }

  /**
   * Get available slots for a day
   */
  private getDaySlots(day: Date, constraints: CalendarConstraints): { start: Date; end: Date }[] {
    const slots: { start: Date; end: Date }[] = [];

    // Default working hours if not specified
    const startHour = constraints.workingHours?.start || '09:00';
    const endHour = constraints.workingHours?.end || '17:00';

    const [startH, startM] = startHour.split(':').map(Number);
    const [endH, endM] = endHour.split(':').map(Number);

    const start = new Date(day);
    start.setHours(startH, startM, 0, 0);

    const end = new Date(day);
    end.setHours(endH, endM, 0, 0);

    // Create 30-min slots
    for (let time = new Date(start); time < end; time.setMinutes(time.getMinutes() + 30)) {
      const slotEnd = new Date(time);
      slotEnd.setMinutes(slotEnd.getMinutes() + 30);

      slots.push({
        start: new Date(time),
        end: slotEnd,
      });
    }

    return slots;
  }

  /**
   * Check if slot is available
   */
  private isSlotAvailable(
    slot: { start: Date; end: Date },
    calendar: CalendarEvent[],
    durationMinutes: number
  ): boolean {
    const slotEnd = new Date(slot.start.getTime() + durationMinutes * 60000);

    // Check for conflicts
    return !calendar.some(event => {
      const eventStart = event.start;
      const eventEnd = event.end;

      return (
        (slot.start >= eventStart && slot.start < eventEnd) ||
        (slotEnd > eventStart && slotEnd <= eventEnd) ||
        (slot.start <= eventStart && slotEnd >= eventEnd)
      );
    });
  }
}

export const autoScheduler = new AutoScheduler();
