/**
 * Rollover Service
 *
 * End-of-day planning assistant that:
 * - Reviews incomplete tasks
 * - Suggests what to rollover to tomorrow
 * - Proposes time blocks for tomorrow
 * - Highlights achievements of the day
 *
 * Part of Phase 5: Advanced Intelligence
 */

import type { Task, CalendarEvent, DailyPlan, Objective } from '../types';
import { googleCalendarAdapter } from '../calendar/GoogleCalendarAdapter';
import { autoScheduler } from './AutoScheduler';

/**
 * Day summary for rollover
 */
export interface DaySummary {
  date: Date;
  completedTasks: Task[];
  incompleteTasks: Task[];
  meetingsAttended: number;
  focusTimeUsed: number; // minutes
  achievements: string[];
}

/**
 * Rollover recommendations
 */
export interface RolloverPlan {
  summary: DaySummary;
  tomorrowPlan: DailyPlan;
  suggestions: RolloverSuggestion[];
}

/**
 * Rollover suggestion
 */
export interface RolloverSuggestion {
  type: 'reschedule' | 'delegate' | 'drop' | 'split';
  task: Task;
  rationale: string;
  action?: () => Promise<void>;
}

class RolloverService {
  /**
   * Generate end-of-day rollover plan
   */
  async generateRollover(tasks: Task[]): Promise<RolloverPlan> {
    console.log('[RolloverService] Generating rollover plan');

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);

    // Summarize today
    const summary = await this.summarizeDay(tasks, today);

    // Plan tomorrow
    const tomorrowPlan = await this.planTomorrow(summary.incompleteTasks, tomorrow);

    // Generate suggestions
    const suggestions = this.generateSuggestions(summary.incompleteTasks);

    return {
      summary,
      tomorrowPlan,
      suggestions,
    };
  }

  /**
   * Summarize today's work
   */
  private async summarizeDay(tasks: Task[], date: Date): Promise<DaySummary> {
    const completed = tasks.filter(
      (t) =>
        t.status === 'completed' &&
        t.completedAt &&
        t.completedAt >= date
    );

    const incomplete = tasks.filter(
      (t) =>
        t.status !== 'completed' &&
        t.status !== 'cancelled' &&
        t.dueDate &&
        t.dueDate <= date
    );

    // Get today's calendar events
    const endOfDay = new Date(date);
    endOfDay.setHours(23, 59, 59, 999);

    const events = await googleCalendarAdapter.fetchEvents({
      start: date,
      end: endOfDay,
    });

    const meetingsAttended = events.filter((e) => e.attendees && e.attendees.length > 0).length;

    // Calculate focus time
    const focusTimeUsed = this.calculateFocusTime(events);

    // Generate achievements
    const achievements = this.generateAchievements(completed, meetingsAttended);

    return {
      date,
      completedTasks: completed,
      incompleteTasks: incomplete,
      meetingsAttended,
      focusTimeUsed,
      achievements,
    };
  }

  /**
   * Calculate focus time used today
   */
  private calculateFocusTime(events: CalendarEvent[]): number {
    const workStart = new Date();
    workStart.setHours(9, 0, 0, 0);

    const workEnd = new Date();
    workEnd.setHours(17, 0, 0, 0);

    let totalFocusTime = (workEnd.getTime() - workStart.getTime()) / (1000 * 60);

    // Subtract meeting time
    for (const event of events) {
      const duration = (event.end.getTime() - event.start.getTime()) / (1000 * 60);
      totalFocusTime -= duration;
    }

    return Math.max(0, totalFocusTime);
  }

  /**
   * Generate achievement highlights
   */
  private generateAchievements(completed: Task[], meetings: number): string[] {
    const achievements: string[] = [];

    if (completed.length > 0) {
      achievements.push(`Completed ${completed.length} task(s)`);
    }

    if (meetings > 0) {
      achievements.push(`Attended ${meetings} meeting(s)`);
    }

    const highPriorityCompleted = completed.filter(
      (t) => t.priority === 'urgent' || t.priority === 'high'
    );

    if (highPriorityCompleted.length > 0) {
      achievements.push(`Finished ${highPriorityCompleted.length} high-priority item(s)`);
    }

    if (achievements.length === 0) {
      achievements.push('Made progress on ongoing work');
    }

    return achievements;
  }

  /**
   * Plan tomorrow
   */
  private async planTomorrow(
    incompleteTasks: Task[],
    date: Date
  ): Promise<DailyPlan> {
    // Sort by priority
    const sorted = [...incompleteTasks].sort((a, b) => {
      const priorityOrder = { urgent: 0, high: 1, normal: 2, low: 3 };
      return priorityOrder[a.priority] - priorityOrder[b.priority];
    });

    // Get tomorrow's meetings
    const endOfDay = new Date(date);
    endOfDay.setHours(23, 59, 59, 999);

    const meetings = await googleCalendarAdapter.fetchEvents({
      start: date,
      end: endOfDay,
    });

    // Create objectives
    const objectives: Objective[] = [
      {
        id: 'rollover-tasks',
        title: 'Complete Rolled Over Tasks',
        priority: 'high',
        progress: 0,
        tasks: sorted.slice(0, 5).map((t) => t.id),
      },
    ];

    return {
      date,
      objectives,
      timeboxedTasks: [],
      meetings,
      bufferTime: [],
      focusBlocks: [],
      suggestedActions: [],
    };
  }

  /**
   * Generate rollover suggestions
   */
  private generateSuggestions(incomplete: Task[]): RolloverSuggestion[] {
    const suggestions: RolloverSuggestion[] = [];

    for (const task of incomplete) {
      // Tasks overdue by >7 days should be reconsidered
      if (task.dueDate && task.dueDate < new Date(Date.now() - 7 * 24 * 60 * 60 * 1000)) {
        suggestions.push({
          type: 'drop',
          task,
          rationale: 'Task overdue by >7 days - consider dropping or delegating',
        });
        continue;
      }

      // Large tasks should be split
      if (task.estimatedMinutes && task.estimatedMinutes > 120) {
        suggestions.push({
          type: 'split',
          task,
          rationale: 'Large task - consider breaking into smaller subtasks',
        });
        continue;
      }

      // Default: reschedule to tomorrow
      suggestions.push({
        type: 'reschedule',
        task,
        rationale: 'Rollover to tomorrow',
        action: async () => {
          await autoScheduler.scheduleTask(task);
        },
      });
    }

    return suggestions;
  }

  /**
   * Accept rollover suggestions (auto-schedule tasks)
   */
  async executeRollover(plan: RolloverPlan): Promise<void> {
    console.log('[RolloverService] Executing rollover');

    for (const suggestion of plan.suggestions) {
      if (suggestion.type === 'reschedule' && suggestion.action) {
        try {
          await suggestion.action();
        } catch (error) {
          console.error('[RolloverService] Error executing suggestion:', error);
        }
      }
    }
  }
}

export const rolloverService = new RolloverService();
export { RolloverService };
