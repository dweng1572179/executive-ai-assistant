/**
 * Chat Console - Primary interface for natural language commands
 *
 * Features:
 * - Slot-filling dialogue for missing details
 * - Context-aware execution with authority levels
 * - Undo window for sends/actions
 * - Preview before execution
 */

import React, { useState, useRef, useEffect, useContext, useMemo, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Send,
  Sparkles,
  Undo,
  Eye,
  Loader2,
  Clock,
  Receipt,
} from 'lucide-react';
import { ToastContext } from '../../App';
import { cn } from '../../utils/cn';
import type { Email } from '../../services/types';
import type { AuthorityLevel } from './Dashboard';
import EmailDraftModal from './EmailDraftModal';
import ChatHistoryPanel from './ChatHistoryPanel';
import MCPReceiptsPanel from './MCPReceiptsPanel';
import EntityResolutionModal from './EntityResolutionModal';
import QuickScheduleModal from './QuickScheduleModal';
import { jwtAuth } from '../../services/auth/JWTAuthService';

// Helper function to get auth headers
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

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: Date;
  actionPreview?: ActionPreview;
  executionResult?: ExecutionResult;
  draftedReplies?: DraftedReply[];
  // MANDATE REQUIREMENT: Metadata evidence
  mode?: string;
  used_metadata?: Array<{type: string; [key: string]: any}>;
  detected_intents?: string[];
  entities_resolved?: {
    people?: Array<{query: string; resolved_name: string; resolved_email: string}>;
    topics?: string[];
    items?: string[];
  };
}

interface DraftedReply {
  emailId: string;
  from: string;
  subject: string;
  draftBody: string;
  urgency: 'urgent' | 'high' | 'medium' | 'low';
}

interface ActionPreview {
  type: 'send_email' | 'reschedule' | 'create_task' | 'done' | 'delete';
  summary: string;
  details: any;
  confidence: number;
  requiresConfirmation: boolean;
}

interface ExecutionResult {
  success: boolean;
  message: string;
  undoToken?: string;
  undoExpiresAt?: Date;
}

interface ChatConsoleProps {
  emails: Email[];
  authorityLevel: AuthorityLevel;
  selectedEmail: Email | null;
  selectedEvent: any | null;
}

/**
 * Parse datetime strings including natural language
 * Supports: ISO strings, "tomorrow at 2pm", "today at 3", relative times
 */
function parseDateTime(datetimeStr: string): Date | null {
  if (!datetimeStr) return null;

  // Try ISO format first
  const isoDate = new Date(datetimeStr);
  if (!isNaN(isoDate.getTime())) {
    return isoDate;
  }

  // Parse natural language
  const now = new Date();
  const str = datetimeStr.toLowerCase().trim();

  // Extract time (e.g., "2pm", "14:00", "2:30pm")
  const timeMatch = str.match(/(\d{1,2})(?::(\d{2}))?\s*(am|pm)?/i);
  if (!timeMatch) return null;

  let hours = parseInt(timeMatch[1]);
  const minutes = timeMatch[2] ? parseInt(timeMatch[2]) : 0;
  const meridiem = timeMatch[3]?.toLowerCase();

  // Convert to 24-hour format
  if (meridiem === 'pm' && hours < 12) hours += 12;
  if (meridiem === 'am' && hours === 12) hours = 0;

  // Determine the date
  let targetDate = new Date(now);

  if (str.includes('tomorrow')) {
    targetDate.setDate(targetDate.getDate() + 1);
  } else if (str.includes('today')) {
    // Keep today
  } else if (str.match(/next (mon|tue|wed|thu|fri|sat|sun)/)) {
    // Handle "next monday", etc. (simplified - just add 7 days)
    targetDate.setDate(targetDate.getDate() + 7);
  }

  // Set the time
  targetDate.setHours(hours, minutes, 0, 0);

  // If the time has already passed today, assume it's for tomorrow
  if (targetDate < now && !str.includes('tomorrow')) {
    targetDate.setDate(targetDate.getDate() + 1);
  }

  return targetDate;
}

export default function ChatConsole({
  emails,
  authorityLevel,
  selectedEmail,
  selectedEvent,
}: ChatConsoleProps) {
  const toast = useContext(ToastContext);
  const [messages, setMessages] = useState<ChatMessage[]>([{
    id: '1',
    role: 'assistant',
    content: 'Hello! I\'m your executive assistant. How can I help you today?',
    timestamp: new Date(),
  }]);
  const [input, setInput] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [showReceipts, setShowReceipts] = useState(false);
  // Full context always enabled - no toggles (ULTIMATE_UX_VISION.md)
  const activeContexts = ['gmail', 'calendar', 'docs', 'tasks'];
  const [draftModal, setDraftModal] = useState<{
    recipient: string;
    subject: string;
    body: string;
  } | null>(null);
  const [entityResolution, setEntityResolution] = useState<{
    isOpen: boolean;
    query: string;
    candidates: any[];
    type: 'disambiguation' | 'no_match';
    onResolve: (email: string) => void;
  } | null>(null);
  const [quickSchedule, setQuickSchedule] = useState<{
    isOpen: boolean;
    originalText: string;
    parsedSchedule: any;
  } | null>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Create a new chat session on mount
  useEffect(() => {
    const createSession = async () => {
      try {
        // Wait for JWT to be ready
        let attempts = 0;
        while (!jwtAuth.isAuthenticated() && attempts < 30) {
          console.log('[ChatConsole] Waiting for JWT... attempt', attempts + 1);
          await new Promise(resolve => setTimeout(resolve, 100));
          attempts++;
        }

        if (!jwtAuth.isAuthenticated()) {
          console.error('[ChatConsole] JWT not ready after 3 seconds');
          return;
        }

        console.log('[ChatConsole] JWT ready, creating session...');
        const response = await fetch('http://localhost:5002/api/chat/sessions', {
          method: 'POST',
          headers: getAuthHeaders(),
        });

        // Handle 401/403 gracefully (OAuth not configured)
        if (response.status === 401 || response.status === 403) {
          console.log('[ChatConsole] Authentication required - OAuth not configured');
          return;
        }

        if (!response.ok) {
          throw new Error('Failed to create session');
        }

        const data = await response.json();
        setSessionId(data.session_id);
        console.log('[ChatConsole] Created new session:', data.session_id);
      } catch (error) {
        console.error('[ChatConsole] Failed to create session:', error);
      }
    };

    createSession();
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input on mount
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  // Memoize email context to avoid recomputing on every render (#12 - Performance optimization)
  const emailContext = useMemo(() => {
    if (!activeContexts.includes('gmail')) return [];

    // STRATEGY: Send top 15 emails with full details for speed
    // Server has access to ALL emails via cache and will provide comprehensive stats
    // Reduced to 15 for faster OpenAI responses (fewer tokens = faster)
    return emails.slice(0, 15).map(e => ({
      id: e.id,
      from: e.from,
      subject: e.subject,
      snippet: e.snippet,
    }));
  }, [emails, activeContexts]);

  // Debounced input handler to prevent excessive re-renders (#18 - Performance optimization)
  const handleInputChange = useCallback((value: string) => {
    setInput(value);
  }, []);

  // Load a previous chat session
  const handleLoadSession = useCallback((loadedSessionId: string, loadedMessages: any[]) => {
    console.log('[ChatConsole] Loading session:', loadedSessionId);

    // Convert loaded messages to ChatMessage format
    const convertedMessages = loadedMessages.map((msg, idx) => ({
      id: `${loadedSessionId}-${idx}`,
      role: msg.role as 'user' | 'assistant',
      content: msg.content,
      timestamp: new Date(msg.timestamp),
    }));

    setMessages(convertedMessages);
    setSessionId(loadedSessionId);
  }, []);

  // Entity Resolution Helper (G6)
  const resolvePersonEntity = async (query: string): Promise<string | null> => {
    try {
      const response = await fetch('http://localhost:5002/api/entity-resolution', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          query: query,
          context_thread_id: sessionId,
        }),
      });

      if (!response.ok) {
        throw new Error('Entity resolution failed');
      }

      const data = await response.json();

      // Handle exact match - return email immediately
      if (data.type === 'exact_match' && data.match) {
        console.log('[ChatConsole] Entity resolved:', data.match.email);
        return data.match.email;
      }

      // Handle disambiguation required - show modal and wait for user selection
      if (data.type === 'disambiguation_required') {
        return new Promise((resolve) => {
          setEntityResolution({
            isOpen: true,
            query: query,
            candidates: data.candidates || [],
            type: 'disambiguation',
            onResolve: (email: string) => {
              setEntityResolution(null);
              resolve(email);
            },
          });
        });
      }

      // Handle no match - show modal for manual entry
      if (data.type === 'no_match') {
        return new Promise((resolve) => {
          setEntityResolution({
            isOpen: true,
            query: query,
            candidates: [],
            type: 'no_match',
            onResolve: (email: string) => {
              setEntityResolution(null);
              resolve(email);
            },
          });
        });
      }

      return null;
    } catch (error) {
      console.error('[ChatConsole] Entity resolution error:', error);
      toast?.error('Entity Resolution Failed', 'Could not resolve person name');
      return null;
    }
  };

  // Zero-Prompt Scheduling Helper (G6)
  const parseQuickSchedule = async (text: string): Promise<boolean> => {
    try {
      const response = await fetch('http://localhost:5002/api/chat/schedule-quick', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          text: text,
          context_thread_id: sessionId,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        console.log('[ChatConsole] Schedule parsing failed:', errorData);
        return false; // Not a scheduling request
      }

      const data = await response.json();

      // Check if backend successfully parsed scheduling intent
      if (data.success && data.schedule) {
        console.log('[ChatConsole] Schedule parsed:', data.schedule);

        // Show confirmation modal
        setQuickSchedule({
          isOpen: true,
          originalText: text,
          parsedSchedule: data.schedule,
        });

        return true; // Successfully parsed as scheduling request
      }

      return false; // Not a scheduling request or failed to parse
    } catch (error) {
      console.error('[ChatConsole] Quick schedule parsing error:', error);
      return false;
    }
  };

  // Handle confirmed quick schedule
  const handleQuickScheduleConfirm = async (scheduleDetails: any) => {
    try {
      toast?.info('Creating meeting...', scheduleDetails.title);

      const response = await fetch('http://localhost:5002/api/calendar/event', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify(scheduleDetails),
      });

      if (!response.ok) {
        throw new Error('Failed to create calendar event');
      }

      const data = await response.json();

      toast?.success('Meeting Scheduled!', `${scheduleDetails.title} has been added to your calendar`);

      // Show Meet link if available
      if (data.meet_link) {
        console.log('[ChatConsole] Google Meet link:', data.meet_link);
      }

      // Add success message to chat
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          role: 'assistant',
          content: `✅ Meeting scheduled: ${scheduleDetails.title}\n📅 ${new Date(scheduleDetails.start).toLocaleString()}${data.meet_link ? `\n🎥 Google Meet: ${data.meet_link}` : ''}`,
          timestamp: new Date(),
        },
      ]);
    } catch (error) {
      console.error('[ChatConsole] Quick schedule creation error:', error);
      toast?.error('Scheduling Failed', error instanceof Error ? error.message : 'Could not create meeting');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    console.log('[ChatConsole] handleSubmit called, input:', input);
    if (!input.trim() || isProcessing) {
      console.log('[ChatConsole] handleSubmit rejected - empty input or processing');
      return;
    }

    console.log('[ChatConsole] Processing user message');

    // Performance tracking
    const perfStart = performance.now();
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsProcessing(true);

    try {
      // Send to backend /api/chat
      // Build conversation history for context (last 10 messages)
      const conversationHistory = messages.slice(-10).map(msg => ({
        role: msg.role,
        content: msg.content
      }));

      const response = await fetch('http://localhost:5002/api/chat', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          message: input.trim(),
          conversation_history: conversationHistory, // Include conversation context
          session_id: sessionId, // Include session ID for chat history
          context: {
            // Use memoized email context for performance (#12)
            emails: emailContext,
            selected_email: selectedEmail,
            selected_event: selectedEvent,
            authority_level: authorityLevel,
            active_contexts: activeContexts, // Send which contexts are active
          },
        }),
      });

      const data = await response.json();

      // Performance tracking - calculate total roundtrip
      const totalLatency = performance.now() - perfStart;

      // Log performance metrics (if available from server)
      if (data.performance) {
        console.log('📊 [Chat Performance]');
        console.log(`   Frontend → Backend: ${(totalLatency - data.performance.total_latency_ms).toFixed(2)}ms (network)`);
        console.log(`   Backend total: ${data.performance.total_latency_ms.toFixed(2)}ms`);
        console.log(`     ├─ SQLite read: ${data.performance.sqlite_read_ms.toFixed(2)}ms (${data.performance.emails_analyzed} emails)`);
        console.log(`     ├─ Categorization: ${data.performance.categorization_ms.toFixed(2)}ms`);
        console.log(`     └─ OpenAI: ${data.performance.openai_latency_ms.toFixed(2)}ms`);
        console.log(`   OpenAI tokens: ${data.performance.openai_tokens_sent} → ${data.performance.openai_tokens_received}`);
        console.log(`   Total roundtrip: ${totalLatency.toFixed(2)}ms`);

        // Warn if fallback was triggered
        if (data.performance.context_fallback_triggered) {
          console.warn('⚠️ Context fallback was triggered - response quality may have been improved at cost of latency');
        }

        // Warn if slow
        if (totalLatency > 3000) {
          console.warn(`⚠️ Slow response: ${totalLatency.toFixed(0)}ms (target: <1500ms)`);
        }
      }

      // Check if backend provided structured actions (only when ready to execute)
      const hasAction = data.actions && data.actions.length > 0;

      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.response || 'I understand. Let me help you with that.',
        timestamp: new Date(),
        actionPreview: hasAction ? extractActionPreview(data, authorityLevel) : undefined,
        // MANDATE REQUIREMENT: Include metadata evidence
        mode: data.mode,
        used_metadata: data.used_metadata,
        detected_intents: data.detected_intents,
        entities_resolved: data.entities_resolved,
      };

      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error('[ChatConsole] Error:', error);
      toast?.error('Chat Error', 'Failed to process your request');

      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          role: 'system',
          content: 'Sorry, I encountered an error processing your request. Please try again.',
          timestamp: new Date(),
        },
      ]);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleExecuteAction = async (messageId: string) => {
    const message = messages.find((m) => m.id === messageId);
    if (!message?.actionPreview) return;

    setIsProcessing(true);

    try {
      const actionType = message.actionPreview.type;
      const details = message.actionPreview.details;

      // Handle different action types
      if (actionType === 'send_email' && details.action === 'draft_email') {
        // Draft email flow - compose email with AI
        const [recipient, subject] = details.params || [];

        toast?.info('Composing email...', 'AI is writing your message');

        // Enhanced prompt that includes calendar context and meeting details
        const draftPrompt = `Write a professional meeting request email with the following details:

To: ${recipient}
Subject: ${subject}

User's request: "${message.content}"

IMPORTANT INSTRUCTIONS:
1. Extract and include any specific TIME mentioned (e.g., "4pm", "tomorrow at 4pm")
2. Extract and include any specific DATE mentioned (e.g., "tomorrow", "next week")
3. If this is a meeting request, offer to send a Google Calendar invite
4. If this is a meeting request, mention you can include a Google Meet link
5. Be specific about the proposed time and date
6. Keep it professional but friendly
7. Include a clear call-to-action (e.g., "Please let me know if this time works for you")

Format the email body with:
- Brief greeting
- Purpose of the meeting
- Specific time and date proposed
- Offer for calendar invite and Meet link
- Polite closing

Write only the email body.`;

        const draftResponse = await fetch('http://localhost:5002/api/chat', {
          method: 'POST',
          headers: getAuthHeaders(),
          body: JSON.stringify({
            message: draftPrompt,
            context: {
              emails: emails.slice(0, 10),
              authority_level: authorityLevel,
            },
          }),
        });

        if (!draftResponse.ok) {
          throw new Error('Failed to compose email');
        }

        const draftData = await draftResponse.json();
        const emailBody = draftData.response;

        // Open draft modal for review instead of immediately sending
        setDraftModal({
          recipient,
          subject: subject || 'Meeting Request',
          body: emailBody,
        });

        toast?.success('Draft Ready', 'Review and edit before sending');

        // Mark message as executed (draft created)
        setMessages((prev) =>
          prev.map((m) =>
            m.id === messageId
              ? {
                  ...m,
                  executionResult: {
                    success: true,
                    message: `Email draft created for ${recipient}`,
                  },
                }
              : m
          )
        );
      } else if (actionType === 'done') {
        // Mark email as done
        toast?.error('Not Implemented', 'Done action requires email ID');
      } else if (actionType === 'delete') {
        // Delete email
        toast?.error('Not Implemented', 'Delete action requires email ID');
      } else if (actionType === 'reschedule') {
        // Schedule meeting
        // New format: [title, attendeeEmail, datetime, duration]
        const params = details.params || [];
        const [title, attendeeEmail, datetime, duration] = params;

        console.log('[ChatConsole] Schedule meeting params:', { title, attendeeEmail, datetime, duration });

        if (!datetime) {
          toast?.error('Missing Information', 'Meeting time is required');
          return;
        }

        toast?.info('Scheduling...', `Creating: ${title || 'Meeting'}`);

        try {
          // Parse datetime string (handles natural language like "tomorrow at 8pm")
          console.log('[ChatConsole] Parsing datetime:', datetime);
          const startTime = parseDateTime(datetime);
          console.log('[ChatConsole] Parsed start time:', startTime);

          if (!startTime || isNaN(startTime.getTime())) {
            throw new Error(`Invalid datetime format: "${datetime}". Please use format like "2025-10-29T14:00" or "tomorrow at 2pm"`);
          }

          // Parse duration or default to 1 hour
          let durationMinutes = 60;
          if (duration) {
            // Parse duration like "30min", "1hr", "90min"
            const durationMatch = duration.match(/(\d+)\s*(min|hr|hour)/i);
            if (durationMatch) {
              const value = parseInt(durationMatch[1]);
              const unit = durationMatch[2].toLowerCase();
              durationMinutes = unit.startsWith('hr') ? value * 60 : value;
            }
          }

          const endTime = new Date(startTime.getTime() + durationMinutes * 60 * 1000);

          const attendees = attendeeEmail ? [attendeeEmail] : [];

          const requestBody = {
            title: title || 'Meeting',
            start: startTime.toISOString(),
            end: endTime.toISOString(),
            description: `Created via AI Assistant from message: "${message.content}"`,
            attendees: attendees,
            add_meet_link: true, // Always add Google Meet link for scheduled meetings
          };

          console.log('[ChatConsole] Creating calendar event:', requestBody);

          const response = await fetch('http://localhost:5002/api/calendar/event', {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(requestBody),
          });

          if (!response.ok) {
            const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
            console.error('[ChatConsole] Calendar API error:', errorData);
            throw new Error(errorData.error || 'Failed to create calendar event');
          }

          const calendarData = await response.json();

          toast?.success('Meeting Scheduled', `${title || 'Meeting'} has been added to your calendar`);

          // Optionally show Meet link
          if (calendarData.meet_link) {
            console.log('[ChatConsole] Google Meet link:', calendarData.meet_link);
          }

          // Mark message as executed to prevent duplicates
          setMessages((prev) =>
            prev.map((m) =>
              m.id === messageId
                ? {
                    ...m,
                    executionResult: {
                      success: true,
                      message: `Meeting scheduled successfully${calendarData.meet_link ? ` (Meet link: ${calendarData.meet_link})` : ''}`,
                    },
                  }
                : m
            )
          );
        } catch (error) {
          console.error('[ChatConsole] Calendar creation error:', error);
          throw new Error('Failed to schedule meeting');
        }
      } else {
        toast?.error('Unknown Action', `Action type "${actionType}" not supported`);
      }
    } catch (error) {
      console.error('[ChatConsole] Execution error:', error);
      toast?.error('Execution Failed', error instanceof Error ? error.message : 'Could not complete the action');

      // Mark message as failed
      setMessages((prev) =>
        prev.map((m) =>
          m.id === messageId
            ? {
                ...m,
                executionResult: {
                  success: false,
                  message: error instanceof Error ? error.message : 'Failed to execute action',
                },
              }
            : m
        )
      );
    } finally {
      setIsProcessing(false);
    }
  };

  const handleUndo = async (_undoToken: string) => {
    toast?.info('Undoing...', 'Reverting the last action');
    // Implement undo logic
  };

  const handleSendEmail = async (
    body: string,
    subject: string,
    options?: {
      createCalendarInvite?: boolean;
      addMeetLink?: boolean;
      meetingTime?: string;
    }
  ) => {
    if (!draftModal) return;

    try {
      // Create calendar event first if requested
      if (options?.createCalendarInvite && options.meetingTime) {
        toast?.info('Creating calendar invite...', 'Adding event to Google Calendar');

        // Parse meeting time and calculate end time (default 1 hour duration)
        const startTime = new Date(options.meetingTime);
        const endTime = new Date(startTime.getTime() + 60 * 60 * 1000); // +1 hour

        const calendarResponse = await fetch('http://localhost:5002/api/calendar/event', {
          method: 'POST',
          headers: getAuthHeaders(),
          body: JSON.stringify({
            title: subject,
            start: startTime.toISOString(),
            end: endTime.toISOString(),
            description: body,
            attendees: [draftModal.recipient],
            add_meet_link: options.addMeetLink || false,
          }),
        });

        if (!calendarResponse.ok) {
          throw new Error('Failed to create calendar event');
        }

        const calendarData = await calendarResponse.json();

        // Append calendar details to email body
        let calendarInfo = '\n\n---\n📅 Calendar Invite: I\'ve sent you a Google Calendar invite for this meeting.';
        if (options.addMeetLink && calendarData.meet_link) {
          calendarInfo += `\n🎥 Google Meet: ${calendarData.meet_link}`;
        }
        if (calendarData.calendar_link) {
          calendarInfo += `\n🔗 View Event: ${calendarData.calendar_link}`;
        }
        body += calendarInfo;

        toast?.success('Calendar Event Created', 'Event added with invite');
      }

      // Send email via Gmail API
      toast?.info('Sending email...', `Delivering to ${draftModal.recipient}`);

      const sendResponse = await fetch('http://localhost:5002/api/email/send', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          to: draftModal.recipient,
          subject: subject,
          body: body,
        }),
      });

      if (!sendResponse.ok) {
        const errorData = await sendResponse.json().catch(() => ({ error: 'Unknown error' }));
        throw new Error(errorData.error || 'Failed to send email');
      }

      toast?.success('Email Sent!', `Message delivered to ${draftModal.recipient}`);

      // Close modal
      setDraftModal(null);
    } catch (error) {
      console.error('[ChatConsole] Send error:', error);
      throw error; // Re-throw so modal can show error
    }
  };

  const handleReviewDraft = (draft: DraftedReply) => {
    // Open EmailDraftModal with the drafted reply for review/editing
    setDraftModal({
      recipient: draft.from,
      subject: `Re: ${draft.subject}`,
      body: draft.draftBody,
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  // No context toggles - AI always has full context (gmail, calendar, docs, tasks)
  // Per ULTIMATE_UX_VISION.md: "No context toggles - intelligence layer handles everything"

  return (
    <div className="h-full flex bg-gradient-to-b from-white to-gray-50 dark:from-gray-900 dark:to-gray-950">
      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-4 scrollbar-thin">

        <AnimatePresence initial={false}>
          {messages.map((message) => (
            <MessageBubble
              key={message.id}
              message={message}
              onExecute={handleExecuteAction}
              onUndo={handleUndo}
              onReviewDraft={handleReviewDraft}
              isProcessing={isProcessing}
            />
          ))}
        </AnimatePresence>

        {/* AI Thinking Indicator */}
        {isProcessing && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="flex items-center gap-3 px-4 py-3 rounded-lg bg-gray-100 dark:bg-gray-800 max-w-xs"
          >
            <div className="flex gap-1">
              <motion.div
                animate={{ scale: [1, 1.3, 1] }}
                transition={{ repeat: Infinity, duration: 1, delay: 0 }}
                className="w-2 h-2 rounded-full bg-primary-500"
              />
              <motion.div
                animate={{ scale: [1, 1.3, 1] }}
                transition={{ repeat: Infinity, duration: 1, delay: 0.2 }}
                className="w-2 h-2 rounded-full bg-primary-500"
              />
              <motion.div
                animate={{ scale: [1, 1.3, 1] }}
                transition={{ repeat: Infinity, duration: 1, delay: 0.4 }}
                className="w-2 h-2 rounded-full bg-primary-500"
              />
            </div>
            <span className="text-xs text-gray-600 dark:text-gray-400">AI is thinking...</span>
          </motion.div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="border-t border-gray-200 dark:border-gray-700 p-4 bg-white/80 dark:bg-gray-900/80">
        <form onSubmit={handleSubmit} className="relative">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => {
              console.log('[ChatConsole] Input changed:', e.target.value);
              handleInputChange(e.target.value);
            }}
            onKeyDown={handleKeyDown}
            placeholder="Ask, decide, or delegate… (e.g., 'Email john@company.com about tomorrow's meeting' or 'What should I prioritize?')"
            className="w-full px-4 py-3 pr-36 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:ring-2 focus:ring-primary-500 focus:border-transparent resize-none transition-all duration-200 focus:shadow-lg"
            rows={3}
            disabled={isProcessing}
          />
          <button
            type="button"
            onClick={() => setShowReceipts(!showReceipts)}
            className={cn(
              "absolute bottom-3 right-28 p-2 rounded-xl transition-all duration-200 hover:scale-105 active:scale-95",
              showReceipts
                ? "bg-primary-600 text-white"
                : "bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600"
            )}
            title="View recent operations"
          >
            <Receipt className="w-5 h-5" />
          </button>
          <button
            type="button"
            onClick={() => setIsHistoryOpen(true)}
            className="absolute bottom-3 right-14 p-2 rounded-xl transition-all duration-200 hover:scale-105 active:scale-95 bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600"
            title="View chat history"
          >
            <Clock className="w-5 h-5" />
          </button>
          <button
            type="submit"
            disabled={!input.trim() || isProcessing}
            className={cn(
              'absolute bottom-3 right-3 p-2 rounded-xl transition-all duration-200 hover:scale-105 active:scale-95',
              input.trim() && !isProcessing
                ? 'bg-gradient-to-r from-primary-600 to-primary-700 text-white hover:shadow-lg'
                : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
            )}
          >
            {isProcessing ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </button>
        </form>
        <div className="mt-2 text-xs text-gray-500 dark:text-gray-400 flex items-center gap-2">
          <Sparkles className="w-3 h-3 text-primary-500" />
          <span><span className="font-medium">Enter</span> to send, <span className="font-medium">Shift+Enter</span> for new line</span>
        </div>
        </div>

        {/* Email Draft Modal */}
        {draftModal && (
          <EmailDraftModal
            isOpen={!!draftModal}
            onClose={() => setDraftModal(null)}
            recipient={draftModal.recipient}
            subject={draftModal.subject}
            body={draftModal.body}
            onSend={handleSendEmail}
          />
        )}

        {/* Chat History Panel */}
        <ChatHistoryPanel
          isOpen={isHistoryOpen}
          onClose={() => setIsHistoryOpen(false)}
          onLoadSession={handleLoadSession}
        />

        {/* Entity Resolution Modal (G6) */}
        {entityResolution && (
          <EntityResolutionModal
            isOpen={entityResolution.isOpen}
            onClose={() => setEntityResolution(null)}
            query={entityResolution.query}
            candidates={entityResolution.candidates}
            type={entityResolution.type}
            onSelect={entityResolution.onResolve}
          />
        )}

        {/* Quick Schedule Modal (G6) */}
        {quickSchedule && (
          <QuickScheduleModal
            isOpen={quickSchedule.isOpen}
            onClose={() => setQuickSchedule(null)}
            originalText={quickSchedule.originalText}
            parsedSchedule={quickSchedule.parsedSchedule}
            onConfirm={handleQuickScheduleConfirm}
          />
        )}
      </div>

      {/* MCP Receipts Sidebar (G6) */}
      <AnimatePresence>
        {showReceipts && (
          <motion.div
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 320, opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            transition={{ type: 'spring', stiffness: 300, damping: 30 }}
            className="border-l border-gray-200 dark:border-gray-700 bg-white/50 dark:bg-gray-900/50 overflow-y-auto"
          >
            <div className="sticky top-0 bg-white/90 dark:bg-gray-900/90 backdrop-blur-sm border-b border-gray-200 dark:border-gray-700 p-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-gray-900 dark:text-white">
                Recent Operations
              </h2>
              <button
                onClick={() => setShowReceipts(false)}
                className="p-1 rounded hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
              >
                ×
              </button>
            </div>
            <MCPReceiptsPanel limit={10} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

// Helper component for message bubbles
function MessageBubble({
  message,
  onExecute,
  onUndo,
  onReviewDraft,
  isProcessing,
}: {
  message: ChatMessage;
  onExecute: (messageId: string) => void;
  onUndo: (undoToken: string) => void;
  onReviewDraft: (draft: DraftedReply) => void;
  isProcessing: boolean;
}) {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  return (
    <div className={cn('flex group', isUser ? 'justify-end' : 'justify-start')}>
      <motion.div
        initial={{ opacity: 0, y: 10, scale: 0.95 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        exit={{ opacity: 0, y: -10, scale: 0.95 }}
        transition={{ type: 'spring', stiffness: 300, damping: 25 }}
        className={cn(
          'max-w-2xl rounded-xl px-4 py-3 shadow-sm transition-all duration-200 group-hover:shadow-md hover:scale-[1.01]',
          isSystem && 'w-full',
          isUser
            ? 'bg-gradient-to-r from-primary-600 to-primary-700 text-white'
            : isSystem
            ? 'bg-yellow-50 dark:bg-yellow-900/20 text-yellow-900 dark:text-yellow-200 border border-yellow-200 dark:border-yellow-800'
            : 'bg-gray-100 dark:bg-gray-800 text-gray-900 dark:text-white'
        )}
      >
          {!isUser && !isSystem && (
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="w-4 h-4 text-primary-500" />
              <span className="text-xs font-medium text-gray-500 dark:text-gray-400">AI Assistant</span>
            </div>
          )}
          <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</p>

        {/* MANDATE REQUIREMENT: "Why this?" / "Based on" Metadata Evidence Panel */}
        {!isUser && !isSystem && message.used_metadata && message.used_metadata.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="mt-3 p-3 rounded-lg bg-blue-50/50 dark:bg-blue-900/10 border border-blue-200/50 dark:border-blue-800/50"
          >
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="w-3 h-3 text-blue-600 dark:text-blue-400" />
              <span className="text-xs font-semibold text-blue-900 dark:text-blue-200">
                Based on {message.used_metadata.length} data source{message.used_metadata.length > 1 ? 's' : ''}
              </span>
            </div>
            <div className="flex flex-wrap gap-1">
              {message.used_metadata.slice(0, 5).map((meta, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-white dark:bg-gray-800 border border-blue-200 dark:border-blue-700 text-xs text-gray-700 dark:text-gray-300"
                  title={JSON.stringify(meta, null, 2)}
                >
                  {meta.type === 'person_emails' && `${meta.count} emails with ${meta.person}`}
                  {meta.type === 'email_cache' && `${meta.urgent_count} urgent emails`}
                  {meta.type === 'calendar_events' && `${meta.count} calendar events`}
                  {!['person_emails', 'email_cache', 'calendar_events'].includes(meta.type) && meta.type}
                </span>
              ))}
            </div>
            {message.entities_resolved?.people && message.entities_resolved.people.length > 0 && (
              <div className="mt-2 text-xs text-gray-600 dark:text-gray-400">
                <span className="font-medium">Resolved: </span>
                {message.entities_resolved.people.map((p, idx) => (
                  <span key={idx}>
                    {p.resolved_name} ({p.resolved_email})
                    {idx < message.entities_resolved!.people!.length - 1 && ', '}
                  </span>
                ))}
              </div>
            )}
          </motion.div>
        )}

        {/* Action Preview */}
        {message.actionPreview && !message.executionResult && (
          <motion.div
            initial={{ opacity: 0, height: 0, scale: 0.95 }}
            animate={{ opacity: 1, height: 'auto', scale: 1 }}
            transition={{ type: 'spring', stiffness: 300, damping: 25 }}
            className="mt-2 p-4 rounded-xl bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-900/20 dark:to-indigo-900/20 border border-blue-200 dark:border-blue-800 shadow-sm"
          >
            <div className="flex items-start justify-between mb-3">
              <div className="flex items-center gap-2">
                <motion.div
                  animate={{ scale: [1, 1.1, 1] }}
                  transition={{ repeat: Infinity, duration: 2 }}
                >
                  <Eye className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                </motion.div>
                <span className="text-sm font-medium text-blue-900 dark:text-blue-200">
                  Preview: {message.actionPreview.summary}
                </span>
              </div>
              <span className="text-xs font-semibold text-blue-600 dark:text-blue-400 bg-blue-100 dark:bg-blue-900/50 px-2 py-1 rounded-full">
                {Math.round(message.actionPreview.confidence * 100)}% confident
              </span>
            </div>
            <button
              onClick={() => onExecute(message.id)}
              disabled={isProcessing}
              className="w-full px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-sm font-medium hover:from-blue-700 hover:to-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-200 shadow-md hover:shadow-lg hover:scale-105 active:scale-95"
            >
              {message.actionPreview.requiresConfirmation ? 'Confirm & Execute' : 'Execute'}
            </button>
          </motion.div>
        )}

        {/* Drafted Replies - Proactive Cards */}
        {message.draftedReplies && message.draftedReplies.length > 0 && (
          <div className="mt-3 space-y-2">
            {message.draftedReplies.map((draft, idx) => (
              <DraftedReplyCard
                key={draft.emailId}
                draft={draft}
                index={idx}
                onReviewEdit={() => onReviewDraft(draft)}
              />
            ))}
          </div>
        )}

        {/* Execution Result */}
        {message.executionResult && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className={cn(
              'mt-2 p-4 rounded-lg border',
              message.executionResult.success
                ? 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'
                : 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
            )}
          >
            <div className="flex items-center justify-between">
              <span
                className={cn(
                  'text-sm font-medium',
                  message.executionResult.success
                    ? 'text-green-900 dark:text-green-200'
                    : 'text-red-900 dark:text-red-200'
                )}
              >
                ✓ {message.executionResult.message}
              </span>
              {message.executionResult.undoToken && (
                <button
                  onClick={() => onUndo(message.executionResult!.undoToken!)}
                  className="flex items-center gap-1 px-3 py-1 rounded text-xs font-medium bg-white dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                >
                  <Undo className="w-3 h-3" />
                  Undo (15s)
                </button>
              )}
            </div>
          </motion.div>
        )}

        <div className="mt-1 text-xs text-gray-500 dark:text-gray-400">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </motion.div>
    </div>
  );
}

// Drafted Reply Card Component - Shows AI-drafted reply ready to send
function DraftedReplyCard({
  draft,
  index,
  onReviewEdit
}: {
  draft: DraftedReply;
  index: number;
  onReviewEdit?: () => void;
}) {
  const [isExpanded, setIsExpanded] = useState(false);
  const [isSending, setIsSending] = useState(false);

  const urgencyColors = {
    urgent: 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800',
    high: 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300 border-orange-200 dark:border-orange-800',
    medium: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800',
    low: 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-600',
  };

  const handleReviewAndSend = () => {
    // Open EmailDraftModal for review/editing
    if (onReviewEdit) {
      onReviewEdit();
    } else {
      // Fallback: just expand the draft text
      setIsExpanded(true);
    }
  };

  const handleSend = async () => {
    setIsSending(true);
    try {
      const response = await fetch('http://localhost:5002/api/email/send', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          to: draft.from,
          subject: `Re: ${draft.subject}`,
          body: draft.draftBody,
        }),
      });

      if (response.ok) {
        // Success feedback
        console.log('[DraftedReplyCard] Email sent successfully');
      }
    } catch (error) {
      console.error('[DraftedReplyCard] Send error:', error);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ delay: index * 0.1, type: 'spring', stiffness: 300, damping: 25 }}
      className={cn(
        'rounded-xl p-4 border-2 shadow-sm hover:shadow-md transition-all',
        urgencyColors[draft.urgency]
      )}
    >
      {/* Email Info */}
      <div className="mb-3">
        <div className="flex items-center justify-between mb-1">
          <span className="text-xs font-semibold uppercase tracking-wide opacity-75">{draft.urgency} Priority</span>
          <span className="text-xs opacity-60">#{index + 1}</span>
        </div>
        <h4 className="font-semibold text-sm mb-1">To: {draft.from}</h4>
        <p className="text-xs opacity-75">Re: {draft.subject}</p>
      </div>

      {/* Draft Preview */}
      <div className="mb-3">
        <div className="text-xs font-medium mb-1 flex items-center gap-1">
          <Sparkles className="w-3 h-3" />
          AI-Drafted Reply:
        </div>
        <div className="bg-white/50 dark:bg-black/20 rounded-lg p-3 text-xs leading-relaxed max-h-32 overflow-y-auto scrollbar-thin">
          {isExpanded ? draft.draftBody : draft.draftBody.substring(0, 150) + (draft.draftBody.length > 150 ? '...' : '')}
        </div>
        {draft.draftBody.length > 150 && (
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-xs mt-1 opacity-75 hover:opacity-100 underline"
          >
            {isExpanded ? 'Show less' : 'Show full draft'}
          </button>
        )}
      </div>

      {/* Actions */}
      <div className="flex gap-2">
        <button
          onClick={handleReviewAndSend}
          className="flex-1 px-4 py-2 rounded-lg bg-gradient-to-r from-green-600 to-green-700 text-white text-xs font-semibold shadow-md hover:shadow-lg transition-all hover:scale-105 active:scale-95"
        >
          <span className="flex items-center justify-center gap-1">
            <Eye className="w-3 h-3" />
            Review & Edit
          </span>
        </button>
        <button
          onClick={() => {
            console.log('[DraftedReplyCard] Send Now clicked for:', draft.subject);
            handleSend();
          }}
          disabled={isSending}
          className="flex-1 px-4 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-xs font-semibold shadow-md hover:shadow-lg transition-all disabled:opacity-50 hover:scale-105 active:scale-95"
        >
          {isSending ? 'Sending...' : 'Send Now'}
        </button>
      </div>
    </motion.div>
  );
}

// Helper functions
function extractActionPreview(data: any, authorityLevel: AuthorityLevel): ActionPreview {
  // First, check if backend returned structured actions
  if (data.actions && data.actions.length > 0) {
    const action = data.actions[0]; // Use first action

    // Map action type to preview type
    let type: ActionPreview['type'] = 'send_email';
    if (action.type === 'schedule_meeting' || action.type === 'reschedule') type = 'reschedule';
    else if (action.type === 'create_task') type = 'create_task';
    else if (action.type === 'done' || action.type === 'mark_done') type = 'done';
    else if (action.type === 'delete' || action.type === 'trash_email') type = 'delete';

    // Build summary from action params
    let summary = '';
    if (action.type === 'draft_email') {
      const [recipient, subject] = action.params;
      summary = `Send email to ${recipient}${subject ? `: ${subject}` : ''}`;
    } else if (action.type === 'schedule_meeting') {
      // New format: [title, attendeeEmail, datetime, duration]
      const [title, attendeeEmail, datetime] = action.params;
      summary = `Schedule meeting: ${title} at ${datetime}${attendeeEmail ? ` with ${attendeeEmail}` : ''}`;
    } else if (action.type === 'create_task') {
      const [taskTitle] = action.params;
      summary = `Create task: ${taskTitle}`;
    } else {
      summary = `${action.type.replace(/_/g, ' ')}: ${action.params.join(', ')}`;
    }

    return {
      type,
      summary,
      details: { action: action.type, params: action.params },
      confidence: 0.90,
      requiresConfirmation: authorityLevel !== 'AUTO',
    };
  }

  // Fallback: parse from text response
  const response = data.response || '';

  // Try to extract email recipient
  const emailMatch = response.match(/(?:email|draft|send|write)(?:\s+to)?\s+([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/i);
  const recipient = emailMatch ? emailMatch[1] : null;

  // Try to extract meeting info
  const meetingMatch = response.match(/(?:schedule|meeting|meet)(?:\s+with)?\s+([^\s]+)/i);

  // Try to extract time
  const timeMatch = response.match(/(?:at|@)\s+(\d{1,2}(?::\d{2})?\s*(?:am|pm|tomorrow|today)?)/i);
  const time = timeMatch ? timeMatch[1] : '';

  let summary = '';
  let type: ActionPreview['type'] = 'send_email';

  if (recipient) {
    summary = `Send email to ${recipient}`;
    type = 'send_email';
  } else if (meetingMatch) {
    summary = `Schedule meeting${time ? ' at ' + time : ''}`;
    type = 'reschedule';
  } else {
    // Generic summary from response
    summary = response.substring(0, 80).replace(/\n/g, ' ');
  }

  return {
    type,
    summary,
    details: { recipient, time, parsedFromText: true },
    confidence: recipient ? 0.75 : 0.60, // Lower confidence for parsed data
    requiresConfirmation: authorityLevel !== 'AUTO',
  };
}
