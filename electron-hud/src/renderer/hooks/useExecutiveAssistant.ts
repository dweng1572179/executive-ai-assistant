/**
 * Executive Assistant Integration Hook
 * Unified interface for all M1-M5 services
 */

import { useState, useEffect, useCallback, useMemo } from 'react';
import type {
  Email,
  Task,
  EmailBundle,
  SchedulingRequest,
  ActiveMeeting,
  MorningBrief,
  KPI,
  BusinessDelta,
  CalendarEvent,
} from '../services/types';

// Services
import { schedulingDetector } from '../services/calendar/SchedulingDetector';
import { taskExtractor } from '../services/email/TaskExtractor';
import { emailBundler } from '../services/email/EmailBundler';
import { meetingDetector } from '../services/meeting/MeetingDetector';
import { digestGenerator } from '../services/priority/DigestGenerator';
import { adapterFactory } from '../services/business/BusinessAdapter';

interface ExecutiveAssistantState {
  // M1: Scheduling
  schedulingRequests: SchedulingRequest[];

  // M2: Inbox
  tasks: Task[];
  emailBundles: EmailBundle[];

  // M3: Meeting
  activeMeeting: ActiveMeeting | null;

  // M4: Business Data
  kpis: KPI[];
  deltas: BusinessDelta[];

  // M5: Planning
  morningBrief: MorningBrief | null;

  // General
  loading: boolean;
  lastUpdate: Date;
}

interface ExecutiveAssistantActions {
  // M1: Scheduling
  handleSchedulingAction: (requestId: string, action: 'accept' | 'propose' | 'decline') => Promise<void>;
  dismissSchedulingRequest: (requestId: string) => void;

  // M2: Tasks
  toggleTaskComplete: (taskId: string) => void;
  deleteTask: (taskId: string) => void;
  addTask: (task: Partial<Task>) => void;

  // M2: Bundles
  archiveBundle: (bundleId: string) => void;
  deleteBundle: (bundleId: string) => void;
  markBundleRead: (bundleId: string) => void;

  // M5: Planning
  generateMorningBrief: () => Promise<void>;
  dismissMorningBrief: () => void;

  // General
  refresh: () => Promise<void>;
}

export function useExecutiveAssistant(emails: Email[] = [], events: CalendarEvent[] = []) {
  const [state, setState] = useState<ExecutiveAssistantState>({
    schedulingRequests: [],
    tasks: [],
    emailBundles: [],
    activeMeeting: null,
    kpis: [],
    deltas: [],
    morningBrief: null,
    loading: true,
    lastUpdate: new Date(),
  });

  // M1: Process emails for scheduling requests
  useEffect(() => {
    if (emails.length === 0) return;

    const requests = schedulingDetector.detectBatch(emails);
    setState(prev => ({ ...prev, schedulingRequests: requests }));
  }, [emails]);

  // M2: Extract tasks from emails
  useEffect(() => {
    if (emails.length === 0) return;

    const extractedTasks = taskExtractor.extractBatch(emails);
    setState(prev => ({
      ...prev,
      tasks: [...prev.tasks, ...extractedTasks].filter(
        (task, index, self) => index === self.findIndex(t => t.id === task.id)
      ),
    }));
  }, [emails]);

  // M2: Bundle emails
  useEffect(() => {
    if (emails.length === 0) return;

    const bundles = emailBundler.getAllBundles(emails);
    setState(prev => ({ ...prev, emailBundles: bundles }));
  }, [emails]);

  // M3: Monitor for active meetings
  useEffect(() => {
    const unsubscribe = meetingDetector.subscribe((meeting) => {
      setState(prev => ({ ...prev, activeMeeting: meeting }));
    });

    meetingDetector.startMonitoring();

    return () => {
      unsubscribe();
      meetingDetector.stopMonitoring();
    };
  }, []);

  // M4: Load business data
  const loadBusinessData = useCallback(async () => {
    const adapters = adapterFactory.getAll();

    const allKPIs: KPI[] = [];
    const allDeltas: BusinessDelta[] = [];

    for (const adapter of adapters) {
      if (adapter.isConnected()) {
        try {
          const kpis = await adapter.getKPIs();
          const deltas = await adapter.getDeltas();
          allKPIs.push(...kpis);
          allDeltas.push(...deltas);
        } catch (error) {
          console.error(`Error loading data from ${adapter.name}:`, error);
        }
      }
    }

    setState(prev => ({
      ...prev,
      kpis: allKPIs,
      deltas: allDeltas,
    }));
  }, []);

  useEffect(() => {
    loadBusinessData();
    // Refresh every 5 minutes
    const interval = setInterval(loadBusinessData, 5 * 60 * 1000);
    return () => clearInterval(interval);
  }, [loadBusinessData]);

  // Actions
  const actions: ExecutiveAssistantActions = {
    // M1: Scheduling
    handleSchedulingAction: async (requestId, action) => {
      const request = state.schedulingRequests.find(r => r.id === requestId);
      if (!request) return;

      // TODO: Implement actual calendar integration
      console.log(`Scheduling action: ${action} for request ${requestId}`);

      // Remove from list
      setState(prev => ({
        ...prev,
        schedulingRequests: prev.schedulingRequests.filter(r => r.id !== requestId),
      }));
    },

    dismissSchedulingRequest: (requestId) => {
      setState(prev => ({
        ...prev,
        schedulingRequests: prev.schedulingRequests.filter(r => r.id !== requestId),
      }));
    },

    // M2: Tasks
    toggleTaskComplete: (taskId) => {
      setState(prev => ({
        ...prev,
        tasks: prev.tasks.map(task =>
          task.id === taskId
            ? {
                ...task,
                status: task.status === 'completed' ? 'pending' : 'completed',
              }
            : task
        ),
      }));
    },

    deleteTask: (taskId) => {
      setState(prev => ({
        ...prev,
        tasks: prev.tasks.filter(t => t.id !== taskId),
      }));
    },

    addTask: (taskData) => {
      const newTask: Task = {
        id: `task-${Date.now()}`,
        title: taskData.title || 'New Task',
        source: 'manual',
        priority: taskData.priority || 'normal',
        status: 'pending',
        createdAt: new Date(),
        ...taskData,
      };

      setState(prev => ({
        ...prev,
        tasks: [newTask, ...prev.tasks],
      }));
    },

    // M2: Bundles
    archiveBundle: (bundleId) => {
      console.log(`Archive bundle: ${bundleId}`);
      // TODO: Implement archive logic
      setState(prev => ({
        ...prev,
        emailBundles: prev.emailBundles.filter(b => b.id !== bundleId),
      }));
    },

    deleteBundle: (bundleId) => {
      setState(prev => ({
        ...prev,
        emailBundles: prev.emailBundles.filter(b => b.id !== bundleId),
      }));
    },

    markBundleRead: (bundleId) => {
      console.log(`Mark bundle read: ${bundleId}`);
      // TODO: Implement mark read logic
    },

    // M5: Planning
    generateMorningBrief: async () => {
      setState(prev => ({ ...prev, loading: true }));

      try {
        const brief = await digestGenerator.generateMorningBrief({
          emails,
          tasks: state.tasks,
          events,
        });

        setState(prev => ({
          ...prev,
          morningBrief: brief,
          loading: false,
        }));
      } catch (error) {
        console.error('Error generating morning brief:', error);
        setState(prev => ({ ...prev, loading: false }));
      }
    },

    dismissMorningBrief: () => {
      setState(prev => ({ ...prev, morningBrief: null }));
    },

    // General
    refresh: async () => {
      setState(prev => ({ ...prev, loading: true }));
      await loadBusinessData();
      setState(prev => ({
        ...prev,
        loading: false,
        lastUpdate: new Date(),
      }));
    },
  };

  return {
    state,
    actions,
  };
}

export type { ExecutiveAssistantState, ExecutiveAssistantActions };
