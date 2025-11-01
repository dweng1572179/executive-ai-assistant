/**
 * Auto-Scheduler Service
 *
 * Automatically schedules tasks as calendar holds based on:
 * - Task priority and deadlines
 * - Available time slots
 * - Calendar constraints (working hours, buffers)
 * - Energy levels and preferences
 *
 * Part of Phase 5: Advanced Intelligence
 */

import type {
  Task,
  TaskSchedulingHold,
  TimeSlot,
  CalendarConstraints,
  CalendarEvent,
} from '../types';
import { googleCalendarAdapter } from '../calendar/GoogleCalendarAdapter';
import { featureFlagsService } from '../config/FeatureFlagsService';

class AutoScheduler {
  private defaultConstraints: CalendarConstraints = {
    workingHours: {
      start: '09:00',
      end: '17:00',
      days: [1, 2, 3, 4, 5], // Monday-Friday
    },
    bufferMinutes: 15,
    focusBlocks: [],
    doNotBook: [],
  };

  /**
   * Auto-schedule a task to calendar
   */
  async scheduleTask(
    task: Task,
    constraints?: CalendarConstraints
  ): Promise<TaskSchedulingHold | null> {
    if (!featureFlagsService.isEnabled('autoschedule_tasks_to_calendar')) {
      console.log('[AutoScheduler] Auto-scheduling disabled by feature flag');
      return null;
    }

    const effectiveConstraints = { ...this.defaultConstraints, ...constraints };

    // Find available time slot
    const timeSlot = await this.findAvailableSlot(task, effectiveConstraints);

    if (!timeSlot) {
      console.log('[AutoScheduler] No available slot found for task:', task.title);
      return null;
    }

    // Create calendar event
    try {
      const event = await googleCalendarAdapter.createEvent({
        title: `[Task] ${task.title}`,
        description: `Auto-scheduled task\n\nPriority: ${task.priority}\nEstimated: ${task.estimatedMinutes} min\n\n${task.description || ''}`,
        start: timeSlot.start,
        end: timeSlot.end,
      });

      const hold: TaskSchedulingHold = {
        taskId: task.id,
        calendarEventId: event.id,
        scheduledTime: timeSlot,
        includesBuffer: true,
        includesTravelTime: false,
      };

      console.log('[AutoScheduler] Task scheduled:', hold);
      return hold;
    } catch (error) {
      console.error('[AutoScheduler] Error creating calendar hold:', error);
      return null;
    }
  }

  /**
   * Find available time slot for a task
   */
  private async findAvailableSlot(
    task: Task,
    constraints: CalendarConstraints
  ): Promise<TimeSlot | null> {
    const duration = task.estimatedMinutes || 60;
    const deadline = task.dueDate || new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);

    // Search for available slots in the next 7 days
    const now = new Date();
    const searchEnd = new Date(Math.min(deadline.getTime(), now.getTime() + 7 * 24 * 60 * 60 * 1000));

    // Fetch existing events
    const events = await googleCalendarAdapter.fetchEvents({
      start: now,
      end: searchEnd,
    });

    // Find gaps
    for (let day = 0; day < 7; day++) {
      const candidates = this.findDaySlots(
        new Date(now.getTime() + day * 24 * 60 * 60 * 1000),
        duration,
        events,
        constraints
      );

      if (candidates.length > 0) {
        return this.selectBestSlot(candidates, task, constraints);
      }
    }

    return null;
  }

  /**
   * Find available slots in a single day
   */
  private findDaySlots(
    date: Date,
    duration: number,
    events: CalendarEvent[],
    constraints: CalendarConstraints
  ): TimeSlot[] {
    const slots: TimeSlot[] = [];
    const dayOfWeek = date.getDay();

    // Check if day is a working day
    if (!constraints.workingHours?.days.includes(dayOfWeek)) {
      return slots;
    }

    // Get working hours for this day
    const [startHour, startMin] = (constraints.workingHours?.start || '09:00')
      .split(':')
      .map(Number);
    const [endHour, endMin] = (constraints.workingHours?.end || '17:00')
      .split(':')
      .map(Number);

    const dayStart = new Date(date);
    dayStart.setHours(startHour, startMin, 0, 0);

    const dayEnd = new Date(date);
    dayEnd.setHours(endHour, endMin, 0, 0);

    // Filter events for this day
    const dayEvents = events.filter(
      (e) =>
        e.start >= dayStart &&
        e.start < dayEnd &&
        e.status !== 'cancelled'
    ).sort((a, b) => a.start.getTime() - b.start.getTime());

    // Find gaps
    let currentTime = dayStart;

    for (const event of dayEvents) {
      const gap = event.start.getTime() - currentTime.getTime();
      const gapMinutes = gap / (1000 * 60);

      if (gapMinutes >= duration + (constraints.bufferMinutes || 0)) {
        const slotStart = currentTime;
        const slotEnd = new Date(slotStart.getTime() + duration * 60 * 1000);

        slots.push({
          start: slotStart,
          end: slotEnd,
          durationMinutes: duration,
        });
      }

      currentTime = event.end;
    }

    // Check gap after last event
    const gap = dayEnd.getTime() - currentTime.getTime();
    const gapMinutes = gap / (1000 * 60);

    if (gapMinutes >= duration + (constraints.bufferMinutes || 0)) {
      const slotStart = currentTime;
      const slotEnd = new Date(slotStart.getTime() + duration * 60 * 1000);

      slots.push({
        start: slotStart,
        end: slotEnd,
        durationMinutes: duration,
      });
    }

    return slots;
  }

  /**
   * Select best slot based on task priority and preferences
   */
  private selectBestSlot(
    slots: TimeSlot[],
    task: Task,
    constraints: CalendarConstraints
  ): TimeSlot {
    // For high priority tasks, prefer morning slots
    if (task.priority === 'urgent' || task.priority === 'high') {
      return slots[0]; // Earliest available
    }

    // For normal/low priority, prefer afternoon
    return slots[slots.length - 1]; // Latest available
  }

  /**
   * Reschedule a task
   */
  async rescheduleTask(
    hold: TaskSchedulingHold,
    newTime: TimeSlot
  ): Promise<boolean> {
    try {
      await googleCalendarAdapter.updateEvent(hold.calendarEventId, {
        start: newTime.start,
        end: newTime.end,
      });

      hold.scheduledTime = newTime;
      console.log('[AutoScheduler] Task rescheduled');
      return true;
    } catch (error) {
      console.error('[AutoScheduler] Error rescheduling:', error);
      return false;
    }
  }

  /**
   * Cancel scheduled task hold
   */
  async cancelSchedule(hold: TaskSchedulingHold): Promise<boolean> {
    try {
      await googleCalendarAdapter.deleteEvent(hold.calendarEventId);
      console.log('[AutoScheduler] Schedule cancelled');
      return true;
    } catch (error) {
      console.error('[AutoScheduler] Error cancelling schedule:', error);
      return false;
    }
  }
}

export const autoScheduler = new AutoScheduler();
export { AutoScheduler };
