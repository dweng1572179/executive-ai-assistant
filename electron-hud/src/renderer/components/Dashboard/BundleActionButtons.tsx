/**
 * Bundle Action Buttons - Actionable buttons for email draft bundles (G10 requirement)
 *
 * Displays executable actions extracted from email drafts.
 * Actions include: schedule_meeting, accept/decline/tentative RSVP, follow_up, delegate.
 *
 * Features:
 * - Displays action buttons from EmailDraftBundle
 * - Executes actions via /api/actions/confirm
 * - Shows MCP receipts for operations
 * - Color-coded by action type
 * - Loading states during execution
 * - Error handling with toast notifications
 *
 * Example usage:
 *   <BundleActionButtons
 *     actions={bundle.actions}
 *     meetingProposals={bundle.meeting_proposals}
 *     rsvp={bundle.rsvp}
 *     onActionComplete={() => refreshData()}
 *   />
 */

import React, { useState, useContext } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Calendar,
  Check,
  X,
  Clock,
  Users,
  Send,
  AlertCircle,
  CheckCircle2,
  Sparkles,
} from 'lucide-react';
import { cn } from '../../utils/cn';
import { ToastContext } from '../../App';
import { jwtAuth } from '../../services/auth/JWTAuthService';

interface Action {
  type: 'schedule_meeting' | 'accept_rsvp' | 'decline_rsvp' | 'tentative_rsvp' | 'follow_up' | 'delegate';
  description: string;
  params: Record<string, any>;
}

interface MeetingProposal {
  time_slot: string;
  duration_minutes: number;
  attendees: string[];
  meet_link?: string;
  event_id?: string;
}

interface RSVPDetails {
  status: 'accept' | 'decline' | 'tentative';
  event_title: string;
  event_id: string;
  event_time?: string;
  location?: string;
  video_link?: string;
}

interface BundleActionButtonsProps {
  actions: Action[];
  meetingProposals?: MeetingProposal[];
  rsvp?: RSVPDetails;
  onActionComplete?: (actionType: string, result: any) => void;
  compact?: boolean;
}

export default function BundleActionButtons({
  actions,
  meetingProposals,
  rsvp,
  onActionComplete,
  compact = false,
}: BundleActionButtonsProps) {
  const toast = useContext(ToastContext);
  const [executingAction, setExecutingAction] = useState<string | null>(null);

  const executeAction = async (action: Action) => {
    setExecutingAction(action.type);

    try {
      const authHeader = jwtAuth.getAuthHeader();
      if (!authHeader) {
        throw new Error('Not authenticated');
      }

      let payload: any = {};

      // Prepare payload based on action type
      switch (action.type) {
        case 'schedule_meeting':
          // Use first meeting proposal if available
          if (meetingProposals && meetingProposals.length > 0) {
            const proposal = meetingProposals[0];
            payload = {
              time_slot: proposal.time_slot,
              duration_minutes: proposal.duration_minutes,
              attendees: proposal.attendees,
              ...action.params,
            };
          } else {
            payload = action.params;
          }
          break;

        case 'accept_rsvp':
        case 'decline_rsvp':
        case 'tentative_rsvp':
          if (rsvp) {
            payload = {
              event_id: rsvp.event_id,
              response: action.type.replace('_rsvp', ''), // 'accept_rsvp' → 'accept'
            };
          } else {
            payload = action.params;
          }
          break;

        case 'follow_up':
        case 'delegate':
          payload = action.params;
          break;

        default:
          payload = action.params;
      }

      // Execute action via backend
      const response = await fetch('http://localhost:5002/api/actions/confirm', {
        method: 'POST',
        headers: {
          'Authorization': authHeader,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          action_type: action.type.includes('rsvp') ? 'rsvp' : action.type,
          payload: payload,
        }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.error || `Failed to execute ${action.type}`);
      }

      const result = await response.json();

      // Show success notification
      const successMessages = {
        schedule_meeting: '📅 Meeting scheduled successfully',
        accept_rsvp: '✅ RSVP: Accepted',
        decline_rsvp: '❌ RSVP: Declined',
        tentative_rsvp: '⏸️  RSVP: Tentative',
        follow_up: '⏰ Follow-up reminder set',
        delegate: '👥 Delegated successfully',
      };

      toast?.success(
        'Action Complete',
        successMessages[action.type] || `${action.description} completed`
      );

      // Call completion callback
      if (onActionComplete) {
        onActionComplete(action.type, result);
      }
    } catch (err) {
      console.error('[BundleActionButtons] Action execution error:', err);
      const errorMessage = err instanceof Error ? err.message : 'Action failed';
      toast?.error('Action Failed', errorMessage);
    } finally {
      setExecutingAction(null);
    }
  };

  if (!actions || actions.length === 0) {
    return null;
  }

  return (
    <div className={cn('space-y-2', compact && 'space-y-1')}>
      {!compact && (
        <div className="flex items-center gap-2 mb-3">
          <Sparkles className="w-4 h-4 text-primary-600 dark:text-primary-400" />
          <h4 className="text-sm font-semibold text-gray-900 dark:text-white">
            Quick Actions ({actions.length})
          </h4>
        </div>
      )}

      <div className={cn('grid gap-2', compact ? 'grid-cols-1' : 'grid-cols-2')}>
        {actions.map((action, idx) => (
          <ActionButton
            key={idx}
            action={action}
            isExecuting={executingAction === action.type}
            onExecute={() => executeAction(action)}
            compact={compact}
          />
        ))}
      </div>
    </div>
  );
}

function ActionButton({
  action,
  isExecuting,
  onExecute,
  compact,
}: {
  action: Action;
  isExecuting: boolean;
  onExecute: () => void;
  compact: boolean;
}) {
  const actionConfig = {
    schedule_meeting: {
      icon: Calendar,
      label: 'Schedule Meeting',
      color: 'from-indigo-600 to-purple-600',
      hoverColor: 'hover:from-indigo-700 hover:to-purple-700',
    },
    accept_rsvp: {
      icon: CheckCircle2,
      label: 'Accept Invite',
      color: 'from-green-600 to-emerald-600',
      hoverColor: 'hover:from-green-700 hover:to-emerald-700',
    },
    decline_rsvp: {
      icon: X,
      label: 'Decline Invite',
      color: 'from-red-600 to-rose-600',
      hoverColor: 'hover:from-red-700 hover:to-rose-700',
    },
    tentative_rsvp: {
      icon: AlertCircle,
      label: 'Maybe',
      color: 'from-yellow-600 to-amber-600',
      hoverColor: 'hover:from-yellow-700 hover:to-amber-700',
    },
    follow_up: {
      icon: Clock,
      label: 'Set Follow-up',
      color: 'from-blue-600 to-cyan-600',
      hoverColor: 'hover:from-blue-700 hover:to-cyan-700',
    },
    delegate: {
      icon: Users,
      label: 'Delegate',
      color: 'from-purple-600 to-pink-600',
      hoverColor: 'hover:from-purple-700 hover:to-pink-700',
    },
  };

  const config = actionConfig[action.type] || {
    icon: Send,
    label: action.description,
    color: 'from-gray-600 to-gray-700',
    hoverColor: 'hover:from-gray-700 hover:to-gray-800',
  };

  const Icon = config.icon;

  return (
    <motion.button
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      whileHover={{ scale: isExecuting ? 1 : 1.02 }}
      whileTap={{ scale: isExecuting ? 1 : 0.98 }}
      onClick={onExecute}
      disabled={isExecuting}
      className={cn(
        'relative p-3 rounded-xl font-semibold text-white shadow-md transition-all flex items-center gap-2',
        'bg-gradient-to-r',
        config.color,
        !isExecuting && config.hoverColor,
        'disabled:opacity-50 disabled:cursor-not-allowed',
        compact && 'p-2 text-sm'
      )}
      title={action.description}
    >
      {isExecuting ? (
        <>
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
          >
            <Clock className={cn('w-4 h-4', compact && 'w-3 h-3')} />
          </motion.div>
          <span className={cn('text-sm', compact && 'text-xs')}>Executing...</span>
        </>
      ) : (
        <>
          <Icon className={cn('w-4 h-4', compact && 'w-3 h-3')} />
          <span className={cn('text-sm', compact && 'text-xs truncate')}>
            {config.label}
          </span>
        </>
      )}
    </motion.button>
  );
}

// MCP Receipt Display (shows after action execution)
export function ActionReceipt({
  actionType,
  result,
  timestamp,
}: {
  actionType: string;
  result: any;
  timestamp: Date;
}) {
  const receiptLabels = {
    schedule_meeting: '📅 Meeting Scheduled',
    accept_rsvp: '✅ RSVP Accepted',
    decline_rsvp: '❌ RSVP Declined',
    tentative_rsvp: '⏸️  RSVP Tentative',
    follow_up: '⏰ Follow-up Set',
    delegate: '👥 Delegated',
  };

  const label = receiptLabels[actionType as keyof typeof receiptLabels] || 'Action Complete';

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="p-3 rounded-xl bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800"
    >
      <div className="flex items-start gap-2">
        <CheckCircle2 className="w-5 h-5 text-green-600 dark:text-green-400 flex-shrink-0 mt-0.5" />
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-green-900 dark:text-green-200">
            {label}
          </p>
          <p className="text-xs text-green-700 dark:text-green-300 mt-1">
            {timestamp.toLocaleTimeString()}
          </p>
          {result.event_id && (
            <p className="text-xs text-green-600 dark:text-green-400 mt-1 font-mono">
              ID: {result.event_id.slice(0, 12)}...
            </p>
          )}
        </div>
      </div>
    </motion.div>
  );
}
