/**
 * Digest Generator
 * Creates morning briefs, end-of-day rollover, and weekly summaries
 * Part of M5: Planning intelligence
 */

import type {
  DailyPlan,
  Email,
  Task,
  CalendarEvent,
  Objective,
  SuggestedAction,
} from '../types';

import { priorityEngine } from './PriorityEngine';

export class DigestGenerator {
  /**
   * Generate morning brief (5-minute read)
   */
  async generateMorningBrief(context: {
    emails: Email[];
    tasks: Task[];
    events: CalendarEvent[];
  }): Promise<MorningBrief> {
    return {
      changesSinceYesterday: await this.getChangesSinceYesterday(context),
      todaysMustWins: await this.getTodaysMustWins(context),
      meetingBriefs: await this.getMeetingBriefs(context.events),
      timeboxPlans: await this.generateTimeboxPlans(context),
      urgentItems: await this.getUrgentItems(context),
    };
  }

  /**
   * Generate end-of-day rollover
   */
  async generateEODRollover(context: {
    completedTasks: Task[];
    incompleteTasks: Task[];
    draftEmails: Email[];
    tomorrowEvents: CalendarEvent[];
  }): Promise<EODRollover> {
    return {
      todaySummary: {
        tasksCompleted: context.completedTasks.length,
        emailsSent: 0, // Would track this
        meetingsAttended: 0,
        focusTime: 0,
      },
      incompleteItems: context.incompleteTasks.slice(0, 10),
      draftsFinalization: context.draftEmails.slice(0, 5),
      tomorrowPlan: await this.generateTomorrowPlan(
        context.incompleteTasks,
        context.tomorrowEvents
      ),
      suggestedCalendarHolds: await this.suggestTomorrowHolds(
        context.incompleteTasks
      ),
    };
  }

  /**
   * Get changes since yesterday
   */
  private async getChangesSinceYesterday(context: any): Promise<string[]> {
    const changes: string[] = [];

    // New urgent emails
    const urgentEmails = context.emails.filter((e: Email) =>
      e.subject.toLowerCase().includes('urgent') ||
      e.snippet.toLowerCase().includes('asap')
    );

    if (urgentEmails.length > 0) {
      changes.push(`${urgentEmails.length} new urgent emails`);
    }

    // Calendar changes
    const todayEvents = context.events.filter((e: CalendarEvent) => {
      const today = new Date();
      return e.start.toDateString() === today.toDateString();
    });

    if (todayEvents.length > 5) {
      changes.push(`Heavy meeting day: ${todayEvents.length} meetings`);
    }

    // Overdue tasks
    const overdueTasks = context.tasks.filter((t: Task) =>
      t.dueDate && t.dueDate < new Date() && t.status === 'pending'
    );

    if (overdueTasks.length > 0) {
      changes.push(`${overdueTasks.length} overdue tasks`);
    }

    if (changes.length === 0) {
      changes.push('No significant changes overnight');
    }

    return changes;
  }

  /**
   * Get today's must-win items
   */
  private async getTodaysMustWins(context: any): Promise<string[]> {
    const mustWins: string[] = [];

    // Score all tasks and emails
    const scoredTasks = context.tasks
      .map((task: Task) => ({
        item: task.title,
        score: priorityEngine.scoreTask(task).overall,
      }))
      .sort((a: any, b: any) => b.score - a.score);

    // Top 3 must-wins
    mustWins.push(...scoredTasks.slice(0, 3).map((s: any) => s.item));

    // Add critical meetings
    const criticalMeetings = context.events
      .filter((e: CalendarEvent) =>
        e.title.toLowerCase().includes('board') ||
        e.title.toLowerCase().includes('investor') ||
        e.title.toLowerCase().includes('review')
      );

    if (criticalMeetings.length > 0) {
      mustWins.push(`Prepare for: ${criticalMeetings[0].title}`);
    }

    return mustWins.slice(0, 3); // Max 3
  }

  /**
   * Get meeting briefs
   */
  private async getMeetingBriefs(events: CalendarEvent[]): Promise<MeetingBrief[]> {
    const today = new Date();

    return events
      .filter(e => e.start.toDateString() === today.toDateString())
      .map(event => ({
        title: event.title,
        time: event.start.toLocaleTimeString('en-US', {
          hour: 'numeric',
          minute: '2-digit',
        }),
        attendees: event.attendees?.length || 0,
        prepNotes: this.generatePrepNotes(event),
      }));
  }

  /**
   * Generate prep notes for a meeting
   */
  private generatePrepNotes(event: CalendarEvent): string[] {
    const notes: string[] = [];

    // Basic prep
    if (event.attendees && event.attendees.length > 5) {
      notes.push('Large meeting - review agenda');
    }

    if (event.description) {
      notes.push('Review meeting description');
    }

    if (event.title.toLowerCase().includes('review')) {
      notes.push('Prepare status update');
    }

    if (notes.length === 0) {
      notes.push('No special prep needed');
    }

    return notes;
  }

  /**
   * Generate 3 timebox plan options
   */
  private async generateTimeboxPlans(context: any): Promise<TimeboxPlan[]> {
    const plans: TimeboxPlan[] = [];

    // Plan A: Front-load important work
    plans.push({
      name: 'Deep Work First',
      description: 'Tackle hardest tasks in morning',
      blocks: [
        { time: '9:00-11:00', activity: 'Deep work on top priority', type: 'focus' },
        { time: '11:00-12:00', activity: 'Email & quick tasks', type: 'admin' },
        { time: '12:00-1:00', activity: 'Lunch break', type: 'break' },
        { time: '1:00-3:00', activity: 'Meetings', type: 'meetings' },
        { time: '3:00-4:00', activity: 'Follow-ups & planning', type: 'admin' },
      ],
    });

    // Plan B: Meeting-heavy
    plans.push({
      name: 'Meeting Focus',
      description: 'Optimize around meetings',
      blocks: [
        { time: '9:00-10:00', activity: 'Meeting prep', type: 'prep' },
        { time: '10:00-12:00', activity: 'Morning meetings', type: 'meetings' },
        { time: '12:00-1:00', activity: 'Lunch & email', type: 'break' },
        { time: '1:00-3:00', activity: 'Afternoon meetings', type: 'meetings' },
        { time: '3:00-5:00', activity: 'Follow-ups & deep work', type: 'focus' },
      ],
    });

    // Plan C: Balanced
    plans.push({
      name: 'Balanced',
      description: 'Mix of focus, meetings, admin',
      blocks: [
        { time: '9:00-10:00', activity: 'Email triage', type: 'admin' },
        { time: '10:00-12:00', activity: 'Focus work', type: 'focus' },
        { time: '12:00-1:00', activity: 'Lunch', type: 'break' },
        { time: '1:00-3:00', activity: 'Meetings & calls', type: 'meetings' },
        { time: '3:00-5:00', activity: 'Tasks & wrap-up', type: 'admin' },
      ],
    });

    return plans;
  }

  /**
   * Get urgent items needing attention
   */
  private async getUrgentItems(context: any): Promise<SuggestedAction[]> {
    const urgent: SuggestedAction[] = [];

    // Urgent emails
    const urgentEmails = context.emails
      .filter((e: Email) => e.subject.toLowerCase().includes('urgent'))
      .slice(0, 3);

    urgentEmails.forEach((email: Email) => {
      urgent.push({
        id: `urgent-email-${email.id}`,
        type: 'email',
        title: `Reply to: ${email.from}`,
        description: email.subject,
        priority: 'urgent',
        estimatedMinutes: 15,
        rationale: 'Marked as urgent',
        actions: [],
      });
    });

    // Overdue tasks
    const overdue = context.tasks
      .filter((t: Task) =>
        t.dueDate && t.dueDate < new Date() && t.status === 'pending'
      )
      .slice(0, 2);

    overdue.forEach((task: Task) => {
      urgent.push({
        id: `overdue-task-${task.id}`,
        type: 'task',
        title: task.title,
        description: `Due: ${task.dueDate?.toLocaleDateString()}`,
        priority: 'urgent',
        estimatedMinutes: task.estimatedMinutes || 30,
        rationale: 'Overdue',
        actions: [],
      });
    });

    return urgent;
  }

  /**
   * Generate tomorrow's plan
   */
  private async generateTomorrowPlan(
    tasks: Task[],
    events: CalendarEvent[]
  ): Promise<string[]> {
    const plan: string[] = [];

    // Count meetings
    if (events.length > 0) {
      plan.push(`${events.length} meetings scheduled`);
    }

    // High priority tasks
    const highPriority = tasks.filter(t => t.priority === 'urgent' || t.priority === 'high');
    if (highPriority.length > 0) {
      plan.push(`${highPriority.length} priority tasks to complete`);
    }

    // Time estimate
    const totalMinutes = tasks.reduce((sum, t) => sum + (t.estimatedMinutes || 30), 0);
    const hours = Math.ceil(totalMinutes / 60);
    plan.push(`Estimated ${hours} hours of focused work needed`);

    return plan;
  }

  /**
   * Suggest calendar holds for tomorrow
   */
  private async suggestTomorrowHolds(tasks: Task[]): Promise<CalendarHoldSuggestion[]> {
    const suggestions: CalendarHoldSuggestion[] = [];

    // Suggest holds for top 3 tasks
    const topTasks = tasks
      .sort((a, b) => {
        const aPriority = { urgent: 4, high: 3, normal: 2, low: 1 }[a.priority];
        const bPriority = { urgent: 4, high: 3, normal: 2, low: 1 }[b.priority];
        return bPriority - aPriority;
      })
      .slice(0, 3);

    topTasks.forEach((task, idx) => {
      const startHour = 9 + (idx * 2); // 9am, 11am, 1pm
      suggestions.push({
        taskId: task.id,
        title: task.title,
        suggestedTime: `${startHour}:00 AM`,
        duration: task.estimatedMinutes || 30,
        rationale: `Priority: ${task.priority}`,
      });
    });

    return suggestions;
  }
}

// Types
export interface MorningBrief {
  changesSinceYesterday: string[];
  todaysMustWins: string[];
  meetingBriefs: MeetingBrief[];
  timeboxPlans: TimeboxPlan[];
  urgentItems: SuggestedAction[];
}

export interface MeetingBrief {
  title: string;
  time: string;
  attendees: number;
  prepNotes: string[];
}

export interface TimeboxPlan {
  name: string;
  description: string;
  blocks: TimeBlock[];
}

export interface TimeBlock {
  time: string;
  activity: string;
  type: 'focus' | 'meetings' | 'admin' | 'break' | 'prep';
}

export interface EODRollover {
  todaySummary: {
    tasksCompleted: number;
    emailsSent: number;
    meetingsAttended: number;
    focusTime: number;
  };
  incompleteItems: Task[];
  draftsFinalization: Email[];
  tomorrowPlan: string[];
  suggestedCalendarHolds: CalendarHoldSuggestion[];
}

export interface CalendarHoldSuggestion {
  taskId: string;
  title: string;
  suggestedTime: string;
  duration: number;
  rationale: string;
}

export const digestGenerator = new DigestGenerator();
