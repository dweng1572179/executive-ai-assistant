/**
 * Email Thread Modal
 *
 * Displays full email conversation thread with all messages
 * Shows complete email bodies and conversation history
 */

import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X, Mail, ArrowLeft, ArrowRight, Clock, User } from 'lucide-react';
import { backendAPI, BackendEmail } from '../../services/api/BackendAPI';
import { cn } from '../../utils/cn';

interface EmailThreadModalProps {
  isOpen: boolean;
  onClose: () => void;
  threadId: string;
  initialEmailId?: string; // Optional: highlight a specific email
}

export default function EmailThreadModal({
  isOpen,
  onClose,
  threadId,
  initialEmailId,
}: EmailThreadModalProps) {
  const [emails, setEmails] = useState<BackendEmail[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedEmailIndex, setSelectedEmailIndex] = useState(0);

  useEffect(() => {
    if (isOpen && threadId) {
      fetchThread();
    }
  }, [isOpen, threadId]);

  const fetchThread = async () => {
    setLoading(true);
    setError(null);

    try {
      const threadEmails = await backendAPI.getEmailThread(threadId);

      if (threadEmails.length === 0) {
        setError('No emails found in this thread');
        setEmails([]);
      } else {
        setEmails(threadEmails);

        // If initialEmailId provided, select that email
        if (initialEmailId) {
          const index = threadEmails.findIndex(e => e.id === initialEmailId);
          if (index !== -1) {
            setSelectedEmailIndex(index);
          }
        }
      }
    } catch (err) {
      console.error('[EmailThreadModal] Error fetching thread:', err);
      setError('Failed to load thread');
      setEmails([]);
    } finally {
      setLoading(false);
    }
  };

  const selectedEmail = emails[selectedEmailIndex];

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

  const handlePrevious = () => {
    if (selectedEmailIndex > 0) {
      setSelectedEmailIndex(selectedEmailIndex - 1);
    }
  };

  const handleNext = () => {
    if (selectedEmailIndex < emails.length - 1) {
      setSelectedEmailIndex(selectedEmailIndex + 1);
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            className="fixed inset-0 bg-black/50 z-40"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />

          {/* Modal */}
          <motion.div
            className="fixed inset-0 z-[9999] flex items-center justify-center p-4 pointer-events-none"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <motion.div
              className="w-full max-w-4xl max-h-[90vh] bg-white dark:bg-gray-800 rounded-2xl shadow-2xl overflow-hidden pointer-events-auto flex flex-col"
              initial={{ scale: 0.9, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.9, y: 20 }}
              transition={{ type: 'spring', damping: 20 }}
            >
              {/* Header */}
              <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700">
                <div className="flex items-center gap-3">
                  <Mail className="text-blue-500" size={24} />
                  <div>
                    <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
                      Email Thread
                    </h2>
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {emails.length} {emails.length === 1 ? 'message' : 'messages'}
                    </p>
                  </div>
                </div>
                <button
                  onClick={onClose}
                  className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
                >
                  <X size={20} className="text-gray-500 dark:text-gray-400" />
                </button>
              </div>

              {/* Loading State */}
              {loading && (
                <div className="flex-1 flex items-center justify-center p-8">
                  <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4" />
                    <p className="text-gray-500 dark:text-gray-400">Loading thread...</p>
                  </div>
                </div>
              )}

              {/* Error State */}
              {error && !loading && (
                <div className="flex-1 flex items-center justify-center p-8">
                  <div className="text-center">
                    <p className="text-red-500 dark:text-red-400">{error}</p>
                    <button
                      onClick={fetchThread}
                      className="mt-4 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors"
                    >
                      Retry
                    </button>
                  </div>
                </div>
              )}

              {/* Thread Content */}
              {!loading && !error && emails.length > 0 && (
                <>
                  {/* Thread Timeline (Left Sidebar) */}
                  <div className="flex-1 flex overflow-hidden">
                    <div className="w-64 border-r border-gray-200 dark:border-gray-700 overflow-y-auto bg-gray-50 dark:bg-gray-900/50">
                      <div className="p-4 space-y-2">
                        {emails.map((email, index) => (
                          <button
                            key={email.id}
                            onClick={() => setSelectedEmailIndex(index)}
                            className={cn(
                              'w-full text-left p-3 rounded-lg transition-colors',
                              selectedEmailIndex === index
                                ? 'bg-blue-500 text-white'
                                : 'hover:bg-gray-200 dark:hover:bg-gray-700 text-gray-900 dark:text-white'
                            )}
                          >
                            <div className="flex items-center gap-2 mb-1">
                              <User size={14} />
                              <span className="text-xs font-medium truncate">
                                {email.from_email || 'Unknown'}
                              </span>
                            </div>
                            <div className="flex items-center gap-2 text-xs opacity-70">
                              <Clock size={12} />
                              <span>{formatTimestamp(email.received_at)}</span>
                            </div>
                            <p className="text-xs mt-2 line-clamp-2 opacity-80">
                              {email.snippet || 'No preview'}
                            </p>
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* Email Content */}
                    <div className="flex-1 flex flex-col overflow-hidden">
                      {/* Email Header */}
                      <div className="p-6 border-b border-gray-200 dark:border-gray-700">
                        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-3">
                          {selectedEmail.subject || 'No Subject'}
                        </h3>
                        <div className="space-y-2 text-sm">
                          <div className="flex items-start gap-2">
                            <span className="text-gray-500 dark:text-gray-400 font-medium min-w-[60px]">
                              From:
                            </span>
                            <span className="text-gray-900 dark:text-white">
                              {selectedEmail.from_email || 'Unknown'}
                            </span>
                          </div>
                          <div className="flex items-start gap-2">
                            <span className="text-gray-500 dark:text-gray-400 font-medium min-w-[60px]">
                              To:
                            </span>
                            <span className="text-gray-900 dark:text-white">
                              {selectedEmail.to_email || 'Unknown'}
                            </span>
                          </div>
                          <div className="flex items-start gap-2">
                            <span className="text-gray-500 dark:text-gray-400 font-medium min-w-[60px]">
                              Date:
                            </span>
                            <span className="text-gray-900 dark:text-white">
                              {formatTimestamp(selectedEmail.received_at)}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Email Body */}
                      <div className="flex-1 overflow-y-auto p-6">
                        <div className="prose dark:prose-invert max-w-none">
                          <pre className="whitespace-pre-wrap font-sans text-gray-900 dark:text-white">
                            {selectedEmail.body || selectedEmail.snippet || 'No content'}
                          </pre>
                        </div>
                      </div>

                      {/* Navigation Footer */}
                      <div className="p-4 border-t border-gray-200 dark:border-gray-700 flex items-center justify-between">
                        <button
                          onClick={handlePrevious}
                          disabled={selectedEmailIndex === 0}
                          className={cn(
                            'px-4 py-2 rounded-lg flex items-center gap-2 transition-colors',
                            selectedEmailIndex === 0
                              ? 'opacity-50 cursor-not-allowed'
                              : 'hover:bg-gray-100 dark:hover:bg-gray-700'
                          )}
                        >
                          <ArrowLeft size={16} />
                          Previous
                        </button>

                        <span className="text-sm text-gray-500 dark:text-gray-400">
                          {selectedEmailIndex + 1} of {emails.length}
                        </span>

                        <button
                          onClick={handleNext}
                          disabled={selectedEmailIndex === emails.length - 1}
                          className={cn(
                            'px-4 py-2 rounded-lg flex items-center gap-2 transition-colors',
                            selectedEmailIndex === emails.length - 1
                              ? 'opacity-50 cursor-not-allowed'
                              : 'hover:bg-gray-100 dark:hover:bg-gray-700'
                          )}
                        >
                          Next
                          <ArrowRight size={16} />
                        </button>
                      </div>
                    </div>
                  </div>
                </>
              )}
            </motion.div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
