import React, { useState, Fragment, useEffect } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { motion } from 'framer-motion';
import { X, Send, Loader2, Sparkles, Edit3, Link as LinkIcon, Copy, CheckCircle } from 'lucide-react';
import { cn } from '../../utils/cn';

interface EmailDraftModalProps {
  isOpen: boolean;
  onClose: () => void;
  recipient: string;
  subject: string;
  body: string;
  onSend: (finalBody: string, finalSubject: string, options?: {
    createCalendarInvite?: boolean;
    addMeetLink?: boolean;
    meetingTime?: string;
  }) => Promise<void>;
}

export default function EmailDraftModal({
  isOpen,
  onClose,
  recipient,
  subject: initialSubject,
  body: initialBody,
  onSend,
}: EmailDraftModalProps) {
  const [subject, setSubject] = useState(initialSubject);
  const [body, setBody] = useState(initialBody);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createCalendarInvite, setCreateCalendarInvite] = useState(false);
  const [addMeetLink, setAddMeetLink] = useState(false);
  const [meetingTime, setMeetingTime] = useState('');
  const [detectedMeetingLink, setDetectedMeetingLink] = useState<string | null>(null);
  const [linkCopied, setLinkCopied] = useState(false);

  // Extract meeting link from draft body on mount
  useEffect(() => {
    // Look for meeting link patterns in body
    const linkPatterns = [
      /Meeting link:\s*(https?:\/\/[^\s\n]+)/i,
      /Calendly:\s*(https?:\/\/[^\s\n]+)/i,
      /(https?:\/\/meet\.google\.com\/[^\s\n]+)/i,
      /(https?:\/\/calendly\.com\/[^\s\n]+)/i,
      /(https?:\/\/[^\s\n]*zoom\.us\/[^\s\n]+)/i,
    ];

    for (const pattern of linkPatterns) {
      const match = initialBody.match(pattern);
      if (match) {
        setDetectedMeetingLink(match[1]);
        console.log('🔗 Detected meeting link in draft:', match[1]);
        break;
      }
    }
  }, [initialBody]);

  const copyMeetingLink = () => {
    if (detectedMeetingLink) {
      navigator.clipboard.writeText(detectedMeetingLink);
      setLinkCopied(true);
      setTimeout(() => setLinkCopied(false), 2000);
    }
  };

  const handleSend = async () => {
    if (!body.trim()) {
      setError('Email body cannot be empty');
      return;
    }

    // Validate meeting time if calendar invite is requested
    if (createCalendarInvite && !meetingTime) {
      setError('Please specify a meeting time for the calendar invite');
      return;
    }

    setIsSending(true);
    setError(null);

    try {
      await onSend(body, subject, {
        createCalendarInvite,
        addMeetLink: createCalendarInvite && addMeetLink, // Only add Meet link if calendar invite is created
        meetingTime: createCalendarInvite ? meetingTime : undefined
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send email');
    } finally {
      setIsSending(false);
    }
  };

  const handleClose = () => {
    if (!isSending) {
      onClose();
    }
  };

  return (
    <Transition appear show={isOpen} as={Fragment}>
      <Dialog as="div" className="relative z-[9999]" onClose={handleClose}>
        {/* Backdrop */}
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-200"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-150"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm" />
        </Transition.Child>

        <div className="fixed inset-0 overflow-y-auto">
          <div className="flex min-h-full items-center justify-center p-4">
            <Transition.Child
              as={Fragment}
              enter="ease-out duration-200"
              enterFrom="opacity-0 scale-95"
              enterTo="opacity-100 scale-100"
              leave="ease-in duration-150"
              leaveFrom="opacity-100 scale-100"
              leaveTo="opacity-0 scale-95"
            >
              <Dialog.Panel className="w-full max-w-3xl transform overflow-hidden rounded-2xl bg-white dark:bg-gray-800 shadow-2xl transition-all">
                {/* Header */}
                <div className="bg-gradient-to-r from-primary-600 to-primary-700 px-6 py-4 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Sparkles className="text-white" size={20} />
                    <Dialog.Title className="text-lg font-semibold text-white">
                      Review & Send Email
                    </Dialog.Title>
                  </div>
                  <button
                    onClick={handleClose}
                    disabled={isSending}
                    className="text-white/80 hover:text-white transition-colors disabled:opacity-50"
                  >
                    <X size={20} />
                  </button>
                </div>

                {/* Email Details */}
                <div className="bg-gray-50 dark:bg-gray-900/50 px-6 py-4 border-b border-gray-200 dark:border-gray-700 space-y-3">
                  {/* To */}
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-medium text-gray-500 dark:text-gray-400 w-16">
                      To:
                    </span>
                    <span className="text-sm font-medium text-gray-900 dark:text-gray-100">
                      {recipient}
                    </span>
                  </div>

                  {/* Subject */}
                  <div className="flex items-start gap-2">
                    <span className="text-xs font-medium text-gray-500 dark:text-gray-400 w-16 pt-2">
                      Subject:
                    </span>
                    <input
                      type="text"
                      value={subject}
                      onChange={(e) => setSubject(e.target.value)}
                      disabled={isSending}
                      className="flex-1 px-3 py-1.5 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                      placeholder="Email subject..."
                    />
                  </div>
                </div>

                {/* Meeting Link Detection Banner */}
                {detectedMeetingLink && (
                  <motion.div
                    initial={{ opacity: 0, y: -10 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mx-6 mt-6 bg-gradient-to-r from-green-50 to-emerald-50 dark:from-green-900/20 dark:to-emerald-900/20 border-2 border-green-300 dark:border-green-700 rounded-xl p-4"
                  >
                    <div className="flex items-start gap-3">
                      <div className="flex-shrink-0 mt-0.5">
                        <LinkIcon className="text-green-600 dark:text-green-400" size={20} />
                      </div>
                      <div className="flex-1 min-w-0">
                        <h4 className="text-sm font-semibold text-green-900 dark:text-green-100 mb-1">
                          Meeting Link Auto-Generated
                        </h4>
                        <p className="text-xs text-green-700 dark:text-green-300 mb-2">
                          AI detected a meeting request and added a meeting link:
                        </p>
                        <div className="flex items-center gap-2 bg-white dark:bg-gray-800 rounded-lg p-2.5 border border-green-200 dark:border-green-700">
                          <code className="flex-1 text-xs text-gray-900 dark:text-gray-100 truncate font-mono">
                            {detectedMeetingLink}
                          </code>
                          <button
                            onClick={copyMeetingLink}
                            className="flex-shrink-0 p-1.5 hover:bg-green-100 dark:hover:bg-green-800 rounded transition-colors"
                            title="Copy link"
                          >
                            {linkCopied ? (
                              <CheckCircle className="text-green-600 dark:text-green-400" size={16} />
                            ) : (
                              <Copy className="text-gray-600 dark:text-gray-400" size={16} />
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                )}

                {/* Email Body */}
                <div className="p-6">
                  <div className="mb-2 flex items-center justify-between">
                    <label className="flex items-center gap-2 text-xs font-medium text-gray-700 dark:text-gray-300">
                      <Edit3 size={14} />
                      Message (AI-Generated - Edit as needed)
                    </label>
                    <span className="text-xs text-gray-500 dark:text-gray-400">
                      {body.length} characters
                    </span>
                  </div>
                  <textarea
                    value={body}
                    onChange={(e) => setBody(e.target.value)}
                    disabled={isSending}
                    rows={14}
                    placeholder="Email body..."
                    className="w-full px-4 py-3 bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50 resize-none font-sans leading-relaxed"
                  />
                </div>

                {/* Calendar Options */}
                <div className="px-6 pb-4 space-y-3 border-t border-gray-200 dark:border-gray-700 pt-4">
                  <h4 className="text-xs font-semibold text-gray-700 dark:text-gray-300 uppercase tracking-wide">
                    Meeting Options
                  </h4>

                  <div className="space-y-2">
                    {/* Create Calendar Invite */}
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={createCalendarInvite}
                        onChange={(e) => setCreateCalendarInvite(e.target.checked)}
                        disabled={isSending}
                        className="w-4 h-4 text-primary-600 bg-white dark:bg-gray-700 border-gray-300 dark:border-gray-600 rounded focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
                      />
                      <span className="text-sm text-gray-700 dark:text-gray-300">
                        Create Google Calendar invite
                      </span>
                    </label>

                    {/* Add Google Meet Link */}
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={addMeetLink}
                        onChange={(e) => setAddMeetLink(e.target.checked)}
                        disabled={isSending || !createCalendarInvite}
                        className="w-4 h-4 text-primary-600 bg-white dark:bg-gray-700 border-gray-300 dark:border-gray-600 rounded focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
                      />
                      <span className={cn(
                        "text-sm",
                        createCalendarInvite ? "text-gray-700 dark:text-gray-300" : "text-gray-400 dark:text-gray-500"
                      )}>
                        Add Google Meet link
                      </span>
                    </label>

                    {/* Meeting Time */}
                    {createCalendarInvite && (
                      <div className="flex items-center gap-2 mt-2">
                        <span className="text-xs font-medium text-gray-500 dark:text-gray-400 w-20">
                          Time:
                        </span>
                        <input
                          type="datetime-local"
                          value={meetingTime}
                          onChange={(e) => setMeetingTime(e.target.value)}
                          disabled={isSending}
                          className="flex-1 px-3 py-1.5 bg-white dark:bg-gray-700 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                          placeholder="Meeting time..."
                        />
                      </div>
                    )}
                  </div>
                </div>

                {/* Error Message */}
                {error && (
                  <div className="px-6 pb-4">
                    <motion.div
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-3 text-sm text-red-600 dark:text-red-400"
                    >
                      {error}
                    </motion.div>
                  </div>
                )}

                {/* Footer Actions */}
                <div className="bg-gray-50 dark:bg-gray-900/50 px-6 py-4 flex items-center justify-between border-t border-gray-200 dark:border-gray-700">
                  <div className="text-xs text-gray-500 dark:text-gray-400">
                    💡 Tip: Review carefully before sending
                  </div>

                  <div className="flex gap-2">
                    <button
                      onClick={handleClose}
                      disabled={isSending}
                      className="px-4 py-2 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-200 rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
                    >
                      Cancel
                    </button>
                    <motion.button
                      whileHover={isSending ? {} : { scale: 1.02 }}
                      whileTap={isSending ? {} : { scale: 0.98 }}
                      onClick={handleSend}
                      disabled={isSending || !body.trim()}
                      className={cn(
                        'px-5 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2',
                        'bg-primary-600 hover:bg-primary-700 hover:shadow-lg text-white',
                        'disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:bg-primary-600'
                      )}
                    >
                      {isSending ? (
                        <>
                          <Loader2 size={16} className="animate-spin" />
                          Sending...
                        </>
                      ) : (
                        <>
                          <Send size={16} />
                          Send Email
                        </>
                      )}
                    </motion.button>
                  </div>
                </div>
              </Dialog.Panel>
            </Transition.Child>
          </div>
        </div>
      </Dialog>
    </Transition>
  );
}
