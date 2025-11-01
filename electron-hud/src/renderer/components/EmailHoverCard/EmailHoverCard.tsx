/**
 * Email Hover Card
 *
 * Shows full email details on hover - subject, sender, body, labels, classification
 * Optimized UX: appears instantly, stays visible while hovering
 */

import { motion, AnimatePresence } from 'framer-motion';
import { Mail, Tag, Clock, User } from 'lucide-react';
import { cn } from '../../utils/cn';
import type { Email } from '../../services/types';

interface EmailHoverCardProps {
  email: Email | null;
  isVisible: boolean;
  position?: { x: number; y: number };
  children: React.ReactNode;
}

export default function EmailHoverCard({
  email,
  isVisible,
  position,
  children
}: EmailHoverCardProps) {
  if (!email || !isVisible) {
    return <>{children}</>;
  }

  const formatTimestamp = (dateStr: string): string => {
    try {
      const date = new Date(dateStr);
      return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
        hour12: true,
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <div className="relative">
      {children}

      <AnimatePresence>
        {isVisible && (
          <motion.div
            className="fixed z-[100] pointer-events-none"
            style={{
              left: position ? `${position.x + 20}px` : '50%',
              top: position ? `${position.y}px` : '50%',
              transform: position ? undefined : 'translate(-50%, -50%)',
            }}
            initial={{ opacity: 0, scale: 0.95, y: -10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: -10 }}
            transition={{ duration: 0.15 }}
          >
            <div className="max-w-lg w-[500px] bg-white dark:bg-gray-800 rounded-xl shadow-2xl border border-gray-200 dark:border-gray-700 overflow-hidden">
              {/* Header */}
              <div className="bg-gradient-to-r from-blue-500 to-purple-600 p-4 text-white">
                <div className="flex items-start gap-3">
                  <Mail className="flex-shrink-0 mt-1" size={20} />
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-lg line-clamp-2 mb-2">
                      {email.subject || 'No Subject'}
                    </h3>
                    <div className="flex items-center gap-2 text-sm opacity-90">
                      <User size={14} />
                      <span className="truncate">{email.from}</span>
                    </div>
                    {email.date && (
                      <div className="flex items-center gap-2 text-xs opacity-75 mt-1">
                        <Clock size={12} />
                        <span>{formatTimestamp(email.date)}</span>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Body */}
              <div className="p-4 max-h-[400px] overflow-y-auto">
                <div className="prose dark:prose-invert prose-sm max-w-none">
                  <pre className="whitespace-pre-wrap font-sans text-sm text-gray-900 dark:text-gray-100">
                    {email.body || email.snippet || 'No content available'}
                  </pre>
                </div>
              </div>

              {/* Footer - Labels & Classification */}
              <div className="border-t border-gray-200 dark:border-gray-700 p-4 bg-gray-50 dark:bg-gray-900/50">
                {/* Labels */}
                {email.labels && email.labels.length > 0 && (
                  <div className="mb-3">
                    <div className="flex items-center gap-2 mb-2">
                      <Tag size={14} className="text-gray-500 dark:text-gray-400" />
                      <span className="text-xs font-medium text-gray-600 dark:text-gray-400">
                        Labels
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {email.labels.slice(0, 5).map((label, i) => (
                        <span
                          key={i}
                          className="px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 text-xs rounded-full"
                        >
                          {label}
                        </span>
                      ))}
                      {email.labels.length > 5 && (
                        <span className="px-2 py-1 bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-400 text-xs rounded-full">
                          +{email.labels.length - 5} more
                        </span>
                      )}
                    </div>
                  </div>
                )}

                {/* Classification */}
                {email.classification && (
                  <div>
                    <div className="flex items-center gap-2 mb-2">
                      <span className="text-xs font-medium text-gray-600 dark:text-gray-400">
                        Classification
                      </span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div>
                        <span className="text-gray-500 dark:text-gray-400">Category:</span>
                        <span className="ml-2 font-medium text-gray-900 dark:text-white capitalize">
                          {email.classification.category}
                        </span>
                      </div>
                      <div>
                        <span className="text-gray-500 dark:text-gray-400">Urgency:</span>
                        <span className={cn(
                          "ml-2 font-medium capitalize",
                          email.classification.urgency === 'high' || email.classification.urgency === 'urgent'
                            ? 'text-red-600 dark:text-red-400'
                            : 'text-gray-900 dark:text-white'
                        )}>
                          {email.classification.urgency}
                        </span>
                      </div>
                      <div className="col-span-2">
                        <span className="text-gray-500 dark:text-gray-400">Confidence:</span>
                        <span className="ml-2 font-medium text-gray-900 dark:text-white">
                          {Math.round((email.classification.confidence || 0) * 100)}%
                        </span>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
