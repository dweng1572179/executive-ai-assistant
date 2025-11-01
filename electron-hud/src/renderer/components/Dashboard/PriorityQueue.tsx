/**
 * Priority Queue - Live priority feed with one-tap actions
 *
 * Urgency bands: Urgent → Time-Sensitive → Approvals Needed
 * Uses backend classifications + priority signals
 */

import React, { useState, useContext, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AlertCircle,
  Clock,
  CheckCircle,
  Reply,
  Archive,
  Trash2,
  MoreHorizontal,
  Zap,
  Mail,
  Sparkles,
  Check,
  Timer,
  CheckSquare,
  Users,
  ExternalLink,
} from 'lucide-react';
import { ToastContext } from '../../App';
import { useEmails } from '../../contexts/EmailContext';
import { cn } from '../../utils/cn';
import ReplyModal from '../ReplyModal/ReplyModal';
import type { Email } from '../../services/types';
import type { AuthorityLevel } from './Dashboard';
import { classifyByPriority, type PriorityEmail, type UrgencyBand } from '../../utils/emailPriority';
import { estimateHandlingTime, estimateBatchTime } from '../../utils/timeEstimation';
import { calculateImpactScore } from '../../utils/impactScoring';

interface PriorityQueueProps {
  emails: Email[];
  onSelectEmail: (email: Email) => void;
  onHoverEmail?: (email: Email | null) => void;
  authorityLevel: AuthorityLevel;
  selectedEmailId?: string | null;
  hoveredEmailId?: string | null;
}

export default function PriorityQueue({
  emails,
  onSelectEmail,
  onHoverEmail,
  authorityLevel,
  selectedEmailId,
  hoveredEmailId,
}: PriorityQueueProps) {
  const toast = useContext(ToastContext);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [replyEmail, setReplyEmail] = useState<any | null>(null);

  // Classify emails into urgency bands (limit to top 15)
  const priorityEmails = classifyByPriority(emails).slice(0, 15);

  const urgentEmails = priorityEmails.filter((e) => e.urgencyBand === 'urgent');
  const timeSensitiveEmails = priorityEmails.filter((e) => e.urgencyBand === 'time-sensitive');
  const approvalsEmails = priorityEmails.filter((e) => e.urgencyBand === 'approvals');

  const handleSelect = (email: PriorityEmail) => {
    setSelectedId(email.id);
    onSelectEmail(email);
  };

  // Calculate total time estimate
  const totalTimeEstimate = estimateBatchTime(priorityEmails);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
          <Zap className="w-5 h-5 text-primary-600 dark:text-primary-400" />
          Priority Queue
        </h2>
        <div className="flex items-center gap-3">
          {priorityEmails.length > 0 && (
            <div className="flex items-center gap-1.5 px-2 py-1 rounded-lg bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
              <Timer className="w-3.5 h-3.5" />
              <span className="text-xs font-semibold">{totalTimeEstimate.label}</span>
            </div>
          )}
          <span className="text-xs text-gray-500 dark:text-gray-400">
            {priorityEmails.length} items
          </span>
        </div>
      </div>

      {/* Urgent */}
      {urgentEmails.length > 0 && (
        <UrgencySection
          title="Urgent"
          icon={AlertCircle}
          color="red"
          emails={urgentEmails}
          selectedId={selectedId}
          onSelect={handleSelect}
          onHoverEmail={onHoverEmail}
          toast={toast}
          authorityLevel={authorityLevel}
          setReplyEmail={setReplyEmail}
        />
      )}

      {/* Time-Sensitive */}
      {timeSensitiveEmails.length > 0 && (
        <UrgencySection
          title="Time-Sensitive"
          icon={Clock}
          color="orange"
          emails={timeSensitiveEmails}
          selectedId={selectedId}
          onSelect={handleSelect}
          onHoverEmail={onHoverEmail}
          toast={toast}
          authorityLevel={authorityLevel}
          setReplyEmail={setReplyEmail}
        />
      )}

      {/* Approvals Needed */}
      {approvalsEmails.length > 0 && (
        <UrgencySection
          title="Approvals Needed"
          icon={CheckCircle}
          color="blue"
          emails={approvalsEmails}
          selectedId={selectedId}
          onSelect={handleSelect}
          onHoverEmail={onHoverEmail}
          toast={toast}
          authorityLevel={authorityLevel}
          setReplyEmail={setReplyEmail}
        />
      )}

      {priorityEmails.length === 0 && (
        <div className="text-center py-8 text-gray-500 dark:text-gray-400">
          <CheckCircle className="w-12 h-12 mx-auto mb-2 opacity-50" />
          <p className="text-sm">All caught up!</p>
        </div>
      )}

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
    </div>
  );
}

// Urgency Section Component
function UrgencySection({
  title,
  icon: Icon,
  color,
  emails,
  selectedId,
  onSelect,
  onHoverEmail,
  toast,
  authorityLevel,
  setReplyEmail,
}: {
  title: string;
  icon: any;
  color: 'red' | 'orange' | 'blue';
  emails: PriorityEmail[];
  selectedId: string | null;
  onSelect: (email: PriorityEmail) => void;
  onHoverEmail?: (email: Email | null) => void;
  toast: any;
  authorityLevel: AuthorityLevel;
  setReplyEmail: (email: any) => void;
}) {
  const { archiveEmail } = useEmails();
  const [showBatchMenu, setShowBatchMenu] = useState(false);

  const colorClasses = {
    red: {
      badge: 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300',
      border: 'border-l-red-500',
      icon: 'text-red-600 dark:text-red-400',
    },
    orange: {
      badge: 'bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300',
      border: 'border-l-orange-500',
      icon: 'text-orange-600 dark:text-orange-400',
    },
    blue: {
      badge: 'bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300',
      border: 'border-l-blue-500',
      icon: 'text-blue-600 dark:text-blue-400',
    },
  };

  const classes = colorClasses[color];

  const handleMarkAllDone = async () => {
    setShowBatchMenu(false);
    let successCount = 0;

    for (const email of emails) {
      const success = await archiveEmail(email.id);
      if (success) successCount++;
    }

    if (successCount === emails.length) {
      toast?.success('All Done!', `Archived ${successCount} emails`);
    } else {
      toast?.error('Partial Failure', `Archived ${successCount}/${emails.length} emails`);
    }
  };

  const handleDelegateAll = () => {
    setShowBatchMenu(false);
    toast?.info('Delegation', 'Opening delegation workflow... (Coming soon)');
  };

  return (
    <div className="space-y-2">
      <div className={cn('flex items-center justify-between gap-2 px-2 py-1 rounded', classes.badge)}>
        <div className="flex items-center gap-2">
          <Icon className={cn('w-4 h-4', classes.icon)} />
          <span className="text-xs font-medium">{title}</span>
          <span className="text-xs opacity-75">({emails.length})</span>
        </div>

        {/* Batch Actions - Executive Power Tools */}
        {emails.length > 1 && (
          <div className="relative">
            <button
              onClick={() => setShowBatchMenu(!showBatchMenu)}
              className="px-2 py-0.5 text-xs rounded hover:bg-white/20 transition-colors flex items-center gap-1"
              title="Batch actions"
            >
              <CheckSquare className="w-3 h-3" />
              Batch
            </button>

            <AnimatePresence>
              {showBatchMenu && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.95, y: -10 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.95, y: -10 }}
                  className="absolute right-0 top-full mt-1 w-40 bg-white dark:bg-gray-800 rounded-lg shadow-xl border border-gray-200 dark:border-gray-700 py-1 z-50"
                >
                  <button
                    onClick={handleMarkAllDone}
                    className="w-full px-3 py-2 text-left text-xs text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 flex items-center gap-2"
                  >
                    <CheckSquare className="w-3 h-3" />
                    Mark All Done ({emails.length})
                  </button>
                  <button
                    onClick={handleDelegateAll}
                    className="w-full px-3 py-2 text-left text-xs text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 flex items-center gap-2"
                  >
                    <Users className="w-3 h-3" />
                    Delegate All
                  </button>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}
      </div>

      <div className="space-y-2">
        {emails.map((email) => (
          <PriorityEmailCard
            key={email.id}
            email={email}
            isSelected={selectedId === email.id}
            onSelect={onSelect}
            onHoverEmail={onHoverEmail}
            borderColor={classes.border}
            toast={toast}
            authorityLevel={authorityLevel}
            setReplyEmail={setReplyEmail}
          />
        ))}
      </div>
    </div>
  );
}

// Priority Email Card with Hover Preview
function PriorityEmailCard({
  email,
  isSelected,
  onSelect,
  onHoverEmail,
  borderColor,
  toast,
  authorityLevel,
  setReplyEmail,
}: {
  email: PriorityEmail;
  isSelected: boolean;
  onSelect: (email: PriorityEmail) => void;
  onHoverEmail?: (email: Email | null) => void;
  borderColor: string;
  toast: any;
  authorityLevel: AuthorityLevel;
  setReplyEmail: (email: any) => void;
}) {
  const [showHoverCard, setShowHoverCard] = useState(false);
  const [showMoreMenu, setShowMoreMenu] = useState(false);
  const [cardPosition, setCardPosition] = useState({ top: 0, left: 0 });
  const cardRef = useRef<HTMLDivElement>(null);

  // Calculate hover card position when it should appear
  useEffect(() => {
    if (showHoverCard && cardRef.current) {
      const rect = cardRef.current.getBoundingClientRect();
      setCardPosition({
        top: rect.top,
        left: rect.right + 16, // 16px gap (ml-4)
      });
    }
  }, [showHoverCard]);

  const handleReplyWithDraft = (e: React.MouseEvent, email: PriorityEmail) => {
    e.stopPropagation();
    // Format email for ReplyModal
    const formattedEmail = {
      id: email.id,
      from: email.from,
      subject: email.subject,
      snippet: email.snippet || '',
      category: email.urgencyBand,
      timestamp: email.timestamp || new Date().toISOString(),
      to: email.to || '',
      thread_id: email.threadId || null,
    };
    setReplyEmail(formattedEmail);
  };

  const { archiveEmail, deleteEmail } = useEmails();

  const handleDone = async (e: React.MouseEvent) => {
    e.stopPropagation();

    const success = await archiveEmail(email.id);
    if (success) {
      toast?.success('Done!', 'Moved to archive');
    } else {
      console.error('[PriorityQueue] Archive error');
      toast?.error('Error', 'Could not complete action');
    }
  };

  const handleArchive = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setShowMoreMenu(false);

    const success = await archiveEmail(email.id);
    if (success) {
      toast?.success('Archived', 'Email moved to archive');
    } else {
      toast?.error('Archive Failed', 'Could not archive email');
    }
  };

  const handleDelete = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setShowMoreMenu(false);

    const success = await deleteEmail(email.id);
    if (success) {
      toast?.success('Deleted', 'Email moved to trash');
    } else {
      toast?.error('Delete Failed', 'Could not delete email');
    }
  };

  return (
    <div
      ref={cardRef}
      className="relative"
      onMouseEnter={() => {
        setShowHoverCard(true);
        onHoverEmail?.(email);
      }}
      onMouseLeave={() => {
        setShowHoverCard(false);
        setShowMoreMenu(false);
        onHoverEmail?.(null);
      }}
    >
      {/* Main Card */}
      <motion.div
        initial={{ opacity: 0, x: -10 }}
        animate={{ opacity: 1, x: 0 }}
        className={cn(
          'relative p-3 rounded-lg border-l-4 cursor-pointer transition-all',
          borderColor,
          isSelected
            ? 'bg-primary-50 dark:bg-primary-900/20 border border-primary-200 dark:border-primary-800'
            : 'bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 hover:shadow-lg hover:scale-[1.02]'
        )}
        onClick={() => onSelect(email)}
      >
        {/* Header */}
        <div className="flex items-start justify-between mb-2">
          <div className="flex-1 min-w-0">
            <h4 className="text-sm font-semibold text-gray-900 dark:text-white truncate">
              {extractName(email.from)}
            </h4>
            <p className="text-xs text-gray-600 dark:text-gray-400 truncate">{email.subject}</p>
          </div>
          <div className="ml-2 flex flex-col gap-1 items-end flex-shrink-0">
            {/* Time Estimate - PROMINENT */}
            <div className="flex items-center gap-1 px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 font-semibold">
              <Timer className="w-3 h-3" />
              <span className="text-xs">{estimateHandlingTime(email).label}</span>
            </div>
            {/* Deadline Countdown - URGENT */}
            {email.deadline && (() => {
              const deadlineDisplay = formatDeadline(email.deadline);
              return (
                <div className={cn(
                  'px-2 py-0.5 rounded text-xs flex items-center gap-1',
                  deadlineDisplay.colorClass
                )}>
                  <Clock className="w-3 h-3" />
                  <span>{deadlineDisplay.label}</span>
                </div>
              );
            })()}
          </div>
        </div>

        {/* Snippet */}
        <p className="text-xs text-gray-500 dark:text-gray-400 line-clamp-2 mb-2">{email.snippet}</p>

        {/* Impact Score - EXECUTIVE DECISION INTEL */}
        {(() => {
          const impact = calculateImpactScore(email);
          if (impact.level === 'critical' || impact.level === 'high') {
            return (
              <div className={cn(
                'mb-2 px-2 py-1 rounded-lg flex items-center gap-2',
                impact.color
              )}>
                <div className="flex items-center gap-1">
                  <span className="text-xs font-bold">{impact.label}</span>
                </div>
                {impact.reasons.length > 0 && (
                  <span className="text-xs opacity-90">• {impact.reasons[0]}</span>
                )}
              </div>
            );
          }
          return null;
        })()}

        {/* AI Action Suggestion */}
        {email.actionSuggestion && (
          <div className="flex items-center gap-1 text-xs text-primary-600 dark:text-primary-400 mb-3">
            <Sparkles className="w-3 h-3" />
            <span className="font-medium">{email.actionSuggestion}</span>
          </div>
        )}

        {/* Simplified Actions - Max 2 Buttons */}
        <div className="flex items-center gap-2">
          <button
            onClick={(e) => handleReplyWithDraft(e, email)}
            className="flex-1 flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-600 text-white text-xs font-medium hover:bg-primary-700 transition-all hover:scale-105"
          >
            <Sparkles className="w-3 h-3" />
            Reply with AI
          </button>
          <button
            onClick={handleDone}
            className="flex items-center justify-center gap-1 px-3 py-1.5 rounded-lg bg-green-600 text-white text-xs font-medium hover:bg-green-700 transition-all hover:scale-105"
          >
            <Check className="w-3 h-3" />
            Done
          </button>
          <div className="relative">
            <button
              onClick={(e) => {
                e.stopPropagation();
                setShowMoreMenu(!showMoreMenu);
              }}
              className="p-1.5 rounded-lg bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-300 dark:hover:bg-gray-600 transition-colors"
              title="More actions"
            >
              <MoreHorizontal className="w-3 h-3" />
            </button>

            {/* More Menu */}
            <AnimatePresence>
              {showMoreMenu && (
                <motion.div
                  initial={{ opacity: 0, scale: 0.95, y: -10 }}
                  animate={{ opacity: 1, scale: 1, y: 0 }}
                  exit={{ opacity: 0, scale: 0.95, y: -10 }}
                  className="absolute right-0 top-full mt-1 w-32 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 py-1 z-50"
                >
                  <button
                    onClick={() => {
                      const threadId = email.thread_id || email.id;
                      const url = `https://mail.google.com/mail/u/0/#inbox/${threadId}`;
                      if (window.electronAPI?.openExternal) {
                        window.electronAPI.openExternal(url);
                      } else {
                        window.open(url, '_blank');
                      }
                    }}
                    className="w-full px-3 py-2 text-left text-xs text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-900/20 flex items-center gap-2"
                  >
                    <ExternalLink className="w-3 h-3" />
                    Open in Gmail
                  </button>
                  <button
                    onClick={handleArchive}
                    className="w-full px-3 py-2 text-left text-xs text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 flex items-center gap-2"
                  >
                    <Archive className="w-3 h-3" />
                    Archive
                  </button>
                  <button
                    onClick={handleDelete}
                    className="w-full px-3 py-2 text-left text-xs text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 flex items-center gap-2"
                  >
                    <Trash2 className="w-3 h-3" />
                    Delete
                  </button>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>
      </motion.div>

      {/* Hover Card - Full Email Preview (rendered via Portal) */}
      {showHoverCard && createPortal(
        <AnimatePresence>
          <motion.div
            initial={{ opacity: 0, x: 20, scale: 0.95 }}
            animate={{ opacity: 1, x: 0, scale: 1 }}
            exit={{ opacity: 0, x: 20, scale: 0.95 }}
            transition={{ duration: 0.2 }}
            style={{
              position: 'fixed',
              top: `${cardPosition.top}px`,
              left: `${cardPosition.left}px`,
            }}
            className="w-96 max-h-[500px] bg-white dark:bg-gray-800 rounded-xl shadow-2xl border border-gray-200 dark:border-gray-700 overflow-hidden z-[9999] pointer-events-none"
          >
            {/* Hover Card Header */}
            <div className="bg-gradient-to-r from-primary-500 to-purple-600 p-4 text-white">
              <div className="flex items-start gap-2">
                <Mail className="w-5 h-5 flex-shrink-0 mt-0.5" />
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-sm line-clamp-2 mb-1">
                    {email.subject || 'No Subject'}
                  </h3>
                  <p className="text-xs opacity-90">{email.from}</p>
                  {email.timestamp && (
                    <p className="text-xs opacity-75 mt-1">
                      {new Date(email.timestamp).toLocaleString()}
                    </p>
                  )}
                </div>
              </div>
            </div>

            {/* Hover Card Body */}
            <div className="p-4 max-h-80 overflow-y-auto">
              <div className="prose dark:prose-invert prose-sm max-w-none">
                <pre className="whitespace-pre-wrap font-sans text-xs text-gray-900 dark:text-gray-100">
                  {email.body || email.snippet || 'No content available'}
                </pre>
              </div>
            </div>

            {/* Hover Card Footer - AI Insights */}
            {email.classification && (
              <div className="border-t border-gray-200 dark:border-gray-700 p-3 bg-gray-50 dark:bg-gray-900/50">
                <div className="flex items-center gap-2 mb-2">
                  <Sparkles className="w-4 h-4 text-primary-600 dark:text-primary-400" />
                  <span className="text-xs font-semibold text-gray-900 dark:text-white">AI Analysis</span>
                </div>
                <div className="space-y-1 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Category:</span>
                    <span className="font-medium text-gray-900 dark:text-white capitalize">
                      {email.classification.category}
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-gray-600 dark:text-gray-400">Urgency:</span>
                    <span className={cn(
                      "font-medium capitalize",
                      email.classification.urgency === 'high' || email.classification.urgency === 'urgent'
                        ? 'text-red-600 dark:text-red-400'
                        : 'text-gray-900 dark:text-white'
                    )}>
                      {email.classification.urgency}
                    </span>
                  </div>
                  {email.classification.rationale && (
                    <p className="text-gray-600 dark:text-gray-400 mt-2 italic">
                      "{email.classification.rationale}"
                    </p>
                  )}
                </div>
              </div>
            )}
          </motion.div>
        </AnimatePresence>,
        document.body
      )}
    </div>
  );
}

// Helper functions

interface DeadlineDisplay {
  label: string;
  colorClass: string;
  isUrgent: boolean;
}

function formatDeadline(deadline: Date): DeadlineDisplay {
  const diff = deadline.getTime() - Date.now();
  const hours = Math.floor(diff / (1000 * 60 * 60));
  const days = Math.floor(hours / 24);

  // Overdue
  if (diff < 0) {
    return {
      label: 'OVERDUE',
      colorClass: 'bg-red-600 text-white animate-pulse',
      isUrgent: true,
    };
  }

  // Less than 3 hours - CRITICAL
  if (hours < 3) {
    const minutes = Math.floor(diff / (1000 * 60));
    return {
      label: `${minutes}min left`,
      colorClass: 'bg-red-500 text-white font-bold',
      isUrgent: true,
    };
  }

  // Less than 24 hours - URGENT
  if (hours < 24) {
    return {
      label: `${hours}h left`,
      colorClass: 'bg-orange-500 text-white font-semibold',
      isUrgent: true,
    };
  }

  // 1-3 days - MODERATE
  if (days <= 3) {
    return {
      label: `${days}d left`,
      colorClass: 'bg-yellow-500 text-white',
      isUrgent: false,
    };
  }

  // More than 3 days - LOW
  return {
    label: `${days}d`,
    colorClass: 'bg-gray-400 text-white',
    isUrgent: false,
  };
}

function extractName(email: string | undefined): string {
  if (!email) return 'Unknown Sender';

  const match = email.match(/^(.+?)\s*</);
  if (match) return match[1];

  if (!email.includes('@')) return email;

  const username = email.split('@')[0];
  return username
    .split(/[._-]/)
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(' ');
}
