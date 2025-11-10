import { useState, useContext } from 'react';
import { motion } from 'framer-motion';
import { Sparkles, Clock, CheckCircle, Send, Users, Calendar, Bell, Zap } from 'lucide-react';
import type { Email } from '../../services/types';
import type { AuthorityLevel } from './Dashboard';
import { cn } from '../../utils/cn';
import ReplyModal from '../ReplyModal/ReplyModal';
import ScheduleMeetingModal from './ScheduleMeetingModal';
import { ToastContext } from '../../App';
import { generateStrategicSuggestions, type StrategicSuggestion } from '../../utils/strategicSuggestions';
import BundleActionButtons from './BundleActionButtons';
import { jwtAuth } from '../../services/auth/JWTAuthService';

interface SuggestionsPanelProps {
  emails: Email[];
  authorityLevel: AuthorityLevel;
  onSelectEmail: (email: Email) => void;
}

export default function SuggestionsPanel({ emails, onSelectEmail }: SuggestionsPanelProps) {
  const toast = useContext(ToastContext);
  const [replyEmail, setReplyEmail] = useState<any | null>(null);
  const [isScheduleModalOpen, setIsScheduleModalOpen] = useState(false);
  const [scheduleModalDefaults, setScheduleModalDefaults] = useState<{
    attendees?: string[];
    defaultDate?: Date;
  }>({});

  // Generate strategic suggestions (not just email replies!)
  const strategicSuggestions = generateStrategicSuggestions(emails);

  if (strategicSuggestions.length === 0) {
    return (
      <div className="flex flex-col h-full justify-center">
        <div className="text-center">
          <CheckCircle className="w-12 h-12 text-green-500 dark:text-green-400 mx-auto mb-3" />
          <p className="text-sm font-medium text-gray-900 dark:text-white mb-1">
            All Caught Up!
          </p>
          <p className="text-xs text-gray-600 dark:text-gray-400">
            No strategic actions needed
          </p>
        </div>
      </div>
    );
  }

  // Generate demo bundle actions from high-priority emails (G10)
  const bundleActions = emails.slice(0, 2).flatMap(email => {
    const actions: any[] = [];

    // Add RSVP actions for calendar invitations
    if (email.category === 'calendar_invitation') {
      actions.push({
        type: 'accept_rsvp',
        description: `Accept: ${email.subject}`,
        params: { email_id: email.id },
      });
    }

    // Add follow-up for urgent emails
    if (email.category === 'urgent') {
      actions.push({
        type: 'follow_up',
        description: `Follow up: ${email.subject}`,
        params: { email_id: email.id, days: 2 },
      });
    }

    return actions;
  });

  return (
    <div className="flex flex-col h-full overflow-y-auto space-y-4">
      {/* Bundle Action Buttons (G10) */}
      {bundleActions.length > 0 && (
        <div className="px-1">
          <BundleActionButtons
            actions={bundleActions}
            compact={true}
            onActionComplete={(actionType, result) => {
              console.log('[SuggestionsPanel] Action completed:', actionType, result);
            }}
          />
        </div>
      )}

      {/* Strategic Suggestions */}
      <div>
        <div className="flex items-center gap-2 mb-3 px-1">
          <Zap className="w-4 h-4 text-primary-600 dark:text-primary-400" />
          <h3 className="text-xs font-semibold text-gray-900 dark:text-white uppercase tracking-wide">
            Strategic Actions
          </h3>
          <span className="text-xs text-gray-500 dark:text-gray-400">
            ({strategicSuggestions.length})
          </span>
        </div>

        <div className="space-y-2 px-1">
          {strategicSuggestions.map((suggestion) => (
            <StrategicSuggestionCard
              key={suggestion.id}
              suggestion={suggestion}
              onSelectEmail={onSelectEmail}
              setReplyEmail={setReplyEmail}
              setIsScheduleModalOpen={setIsScheduleModalOpen}
              setScheduleModalDefaults={setScheduleModalDefaults}
              toast={toast}
            />
          ))}
        </div>
      </div>

      {/* Reply Modal */}
      {replyEmail && (
        <ReplyModal
          isOpen={!!replyEmail}
          onClose={() => setReplyEmail(null)}
          email={replyEmail}
          onSuccess={() => {
            toast?.success('Sent!', 'Your reply has been sent');
            setReplyEmail(null);
          }}
        />
      )}

      {/* Schedule Meeting Modal */}
      <ScheduleMeetingModal
        isOpen={isScheduleModalOpen}
        onClose={() => {
          setIsScheduleModalOpen(false);
          setScheduleModalDefaults({});
        }}
        onSuccess={(eventId) => {
          toast?.success('Meeting Scheduled!', 'Event has been added to your calendar');
          setIsScheduleModalOpen(false);
          setScheduleModalDefaults({});
        }}
        defaultDate={scheduleModalDefaults.defaultDate}
        defaultAttendees={scheduleModalDefaults.attendees}
      />
    </div>
  );
}

function StrategicSuggestionCard({
  suggestion,
  onSelectEmail,
  setReplyEmail,
  setIsScheduleModalOpen,
  setScheduleModalDefaults,
  toast,
}: {
  suggestion: StrategicSuggestion;
  onSelectEmail: (email: Email) => void;
  setReplyEmail: (email: any) => void;
  setIsScheduleModalOpen: (isOpen: boolean) => void;
  setScheduleModalDefaults: (defaults: { attendees?: string[]; defaultDate?: Date }) => void;
  toast: any;
}) {
  const getIcon = () => {
    switch (suggestion.type) {
      case 'email-reply':
        return <Send className="w-4 h-4" />;
      case 'meeting-schedule':
        return <Calendar className="w-4 h-4" />;
      case 'task-bundle':
        return <Users className="w-4 h-4" />;
      case 'follow-up':
        return <Bell className="w-4 h-4" />;
      case 'calendar-block':
        return <Clock className="w-4 h-4" />;
      case 'strategic-action':
        return <Zap className="w-4 h-4" />;
      default:
        return <Sparkles className="w-4 h-4" />;
    }
  };

  const getColor = () => {
    switch (suggestion.urgency) {
      case 'urgent':
        return 'border-red-300 bg-red-50 dark:border-red-800 dark:bg-red-900/20 text-red-600 dark:text-red-400';
      case 'high':
        return 'border-orange-300 bg-orange-50 dark:border-orange-800 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400';
      case 'medium':
        return 'border-blue-300 bg-blue-50 dark:border-blue-800 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400';
      case 'low':
        return 'border-gray-300 bg-gray-50 dark:border-gray-700 dark:bg-gray-900/20 text-gray-600 dark:text-gray-400';
    }
  };

  const handleAction = async () => {
    // Handle different suggestion types
    if (suggestion.type === 'email-reply' && suggestion.relatedEmails?.[0]) {
      // ✓ Email reply - open ReplyModal
      const email = suggestion.relatedEmails[0];
      const formattedEmail = {
        id: email.id,
        from: email.from,
        subject: email.subject,
        snippet: email.snippet || '',
        timestamp: email.timestamp || new Date().toISOString(),
        to: email.to || '',
        thread_id: email.threadId || null,
      };
      setReplyEmail(formattedEmail);
      onSelectEmail(email);
    } else if (suggestion.type === 'meeting-schedule') {
      // ✓ Meeting schedule - open ScheduleMeetingModal with pre-filled attendees
      const attendees: string[] = [];

      // Extract attendees from related emails
      suggestion.relatedEmails?.forEach((email) => {
        // Extract email from "Name <email@domain.com>" format
        const match = email.from?.match(/<(.+?)>/);
        if (match) {
          attendees.push(match[1]);
        } else if (email.from && email.from.includes('@')) {
          attendees.push(email.from);
        }
      });

      setScheduleModalDefaults({
        attendees: attendees.length > 0 ? attendees : undefined,
        defaultDate: undefined, // Use modal's default (next hour)
      });
      setIsScheduleModalOpen(true);
    } else if (suggestion.type === 'follow-up' && suggestion.relatedEmails?.[0]) {
      // ✓ Follow-up - open ReplyModal with reminder template
      const email = suggestion.relatedEmails[0];
      const formattedEmail = {
        id: email.id,
        from: email.to || email.from, // Send to the original recipient
        subject: email.subject?.startsWith('Re:') ? email.subject : `Re: ${email.subject}`,
        snippet: email.snippet || '',
        timestamp: email.timestamp || new Date().toISOString(),
        to: email.to || '',
        thread_id: email.threadId || null,
      };
      setReplyEmail(formattedEmail);
      onSelectEmail(email);
      toast?.info('Follow-up', 'Draft a reminder for this conversation');
    } else if (suggestion.type === 'calendar-block') {
      // ✓ Calendar block - create focus time via API
      await createFocusTimeBlock();
    } else if (suggestion.type === 'task-bundle') {
      // ✓ Task bundle - show bundled emails for batch processing
      toast?.info('Task Bundle', `Opening ${suggestion.relatedEmails?.length} related items...`);
      // Select first email to show context
      if (suggestion.relatedEmails?.[0]) {
        onSelectEmail(suggestion.relatedEmails[0]);
      }
    } else {
      toast?.info('Action', `Executing: ${suggestion.actionLabel}`);
    }
  };

  const createFocusTimeBlock = async () => {
    try {
      const authHeader = jwtAuth.getAuthHeader();
      if (!authHeader) {
        throw new Error('Not authenticated');
      }

      // Create 2-hour focus block tomorrow at 9 AM
      const tomorrow = new Date();
      tomorrow.setDate(tomorrow.getDate() + 1);
      tomorrow.setHours(9, 0, 0, 0);

      const end = new Date(tomorrow);
      end.setHours(11, 0, 0, 0);

      const response = await fetch('http://localhost:5002/api/calendar/event', {
        method: 'POST',
        headers: {
          'Authorization': authHeader,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          title: 'Focus Time 🎯',
          start: tomorrow.toISOString(),
          end: end.toISOString(),
          description: 'Dedicated time for deep work - no meetings',
          attendees: [],
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to create focus block');
      }

      toast?.success('Focus Time Added!', '2-hour block scheduled for tomorrow at 9 AM');
    } catch (err) {
      console.error('[StrategicActions] Error creating focus block:', err);
      toast?.error('Failed', 'Could not create calendar block');
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 5 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn(
        'p-3 rounded-lg border transition-all hover:scale-[1.02] hover:shadow-lg cursor-pointer',
        getColor()
      )}
      onClick={handleAction}
    >
      <div className="flex items-start gap-2 mb-2">
        <div className="flex-shrink-0 mt-0.5">{getIcon()}</div>
        <div className="flex-1 min-w-0">
          <h4 className="text-xs font-semibold text-gray-900 dark:text-white line-clamp-1">
            {suggestion.title}
          </h4>
          <p className="text-xs text-gray-600 dark:text-gray-400 line-clamp-2 mt-0.5">
            {suggestion.description}
          </p>
        </div>
      </div>

      {/* Metadata */}
      <div className="flex items-center gap-2 mb-2 text-xs text-gray-500 dark:text-gray-400">
        {suggestion.estimatedTime && (
          <div className="flex items-center gap-1">
            <Clock className="w-3 h-3" />
            <span>{suggestion.estimatedTime}</span>
          </div>
        )}
        {suggestion.impact && (
          <div className="flex items-center gap-1">
            <Sparkles className="w-3 h-3" />
            <span className="truncate">{suggestion.impact}</span>
          </div>
        )}
      </div>

      {/* Action Button */}
      <button
        onClick={(e) => {
          e.stopPropagation();
          handleAction();
        }}
        className="w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-600 text-white text-xs font-medium hover:bg-primary-700 transition-all hover:scale-105"
      >
        {getIcon()}
        {suggestion.actionLabel}
      </button>
    </motion.div>
  );
}
