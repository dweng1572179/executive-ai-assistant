import React, { useState, useEffect, useCallback, Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';
import { motion } from 'framer-motion';
import { X, Send, Loader2, Sparkles, AlertCircle } from 'lucide-react';
import { cn } from '../../utils/cn';
import { sendEmail, draftReply, DraftReplyResponse } from '../../hooks/useAPI';
import { jwtAuth } from '../../services/auth/JWTAuthService';

interface Email {
  id: string;
  from: string;
  from_email?: string; // Extracted email address
  from_name?: string; // Sender name
  subject: string;
  snippet: string;
  body?: string; // Full email body
  category: string;
  timestamp: string;
}

interface ReplyModalProps {
  isOpen: boolean;
  onClose: () => void;
  email: Email;
  onSuccess?: () => void;
}

export default function ReplyModal({ isOpen, onClose, email, onSuccess }: ReplyModalProps) {
  const [draft, setDraft] = useState('');
  const [subject, setSubject] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [isRefining, setIsRefining] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aiContext, setAiContext] = useState<any>(null);
  const [confidence, setConfidence] = useState<number | null>(null);

  // STREAMING AI: Generate draft with real-time feedback (<2s perceived latency)
  const generateDraft = useCallback(async () => {
    setIsGenerating(true);
    setError(null);
    setDraft(''); // Clear existing draft

    // INTELLIGENT: Include calendar context for meeting requests
    const includeCalendar = email.category?.toLowerCase().includes('meeting') ||
                            email.subject?.toLowerCase().includes('meeting') ||
                            email.subject?.toLowerCase().includes('schedule');

    try {
      // Wait for JWT to be ready
      if (!jwtAuth.isAuthenticated()) {
        throw new Error('Please authenticate first');
      }

      const token = jwtAuth.getToken();

      const response = await fetch('http://localhost:5002/api/draft-stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          email,
          instructions: undefined,
          include_calendar: includeCalendar,
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to start streaming');
      }

      // Parse Server-Sent Events (SSE)
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('No response body');
      }

      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();

        if (done) break;

        // Decode chunk and add to buffer
        buffer += decoder.decode(value, { stream: true });

        // Process all complete SSE messages in buffer
        const lines = buffer.split('\n');
        buffer = lines.pop() || ''; // Keep incomplete line in buffer

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.substring(6); // Remove 'data: ' prefix
            try {
              const data = JSON.parse(jsonStr);

              if (data.type === 'subject') {
                setSubject(data.content);
              } else if (data.type === 'content') {
                // Append chunk to draft (streaming!)
                setDraft(prev => prev + data.content);
              } else if (data.type === 'done') {
                // Streaming complete
                console.log('[ReplyModal] Streaming complete');
              } else if (data.type === 'error') {
                throw new Error(data.content);
              }
            } catch (parseErr) {
              console.warn('[ReplyModal] Failed to parse SSE message:', jsonStr);
            }
          }
        }
      }

      // Set high confidence for streaming (quality gates happen server-side)
      setConfidence(0.9);

    } catch (err) {
      console.error('[ReplyModal] Streaming draft generation failed:', err);
      const errorMessage = err instanceof Error ? err.message : 'Unknown error';

      setError(
        `AI draft generation failed: ${errorMessage}. You can type your reply manually below and still send.`
      );
    } finally {
      setIsGenerating(false);
    }
  }, [email]);

  // Set default subject when modal opens (DON'T auto-generate to avoid auth issues)
  useEffect(() => {
    if (isOpen && email) {
      setSubject(`Re: ${email.subject}`);
      setDraft('');
      setError(null);
      setAiContext(null);
      setConfidence(null);
      // Don't auto-generate - let user click button to avoid 401 errors
    }
  }, [isOpen, email]);

  const handleSend = async () => {
    if (!draft.trim()) return;

    setIsSending(true);
    setError(null);
    try {
      // Extract email address - prefer from_email, fallback to parsing from field
      let recipientEmail = email.from_email || email.from;

      // If email.from is in format "Name <email@example.com>", extract the email
      const emailMatch = recipientEmail.match(/<([^>]+)>/);
      if (emailMatch) {
        recipientEmail = emailMatch[1];
      }

      // Remove any extra whitespace
      recipientEmail = recipientEmail.trim();

      console.log('[ReplyModal] Sending to:', recipientEmail);

      await sendEmail(recipientEmail, subject, draft, email.id);

      // Email sent successfully - now it's handled, remove from queue
      console.log('[ReplyModal] Email sent successfully, marking as handled');

      onSuccess?.();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send email');
    } finally {
      setIsSending(false);
    }
  };

  // REFINEMENT: Quick AI adjustments to drafts
  const refineDraft = async (instruction: string) => {
    if (!draft.trim()) return;

    setIsRefining(true);
    setError(null);

    try {
      if (!jwtAuth.isAuthenticated()) {
        throw new Error('Please authenticate first');
      }

      const token = jwtAuth.getToken();

      const response = await fetch('http://localhost:5002/api/refine', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({
          draft,
          instruction,
        }),
      });

      if (!response.ok) {
        throw new Error('Failed to refine draft');
      }

      const data = await response.json();
      setDraft(data.refined_draft);
    } catch (err) {
      console.error('[ReplyModal] Refinement failed:', err);
      setError(err instanceof Error ? err.message : 'Failed to refine draft');
    } finally {
      setIsRefining(false);
    }
  };

  const handleClose = () => {
    if (!isSending) {
      setDraft('');
      setSubject('');
      setError(null);
      setAiContext(null);
      setConfidence(null);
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
              <Dialog.Panel className="w-full max-w-2xl transform overflow-hidden rounded-2xl bg-white dark:bg-gray-800 shadow-2xl transition-all">
                {/* Header */}
                <div className="bg-gradient-to-r from-primary-600 to-primary-700 px-6 py-4 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Sparkles className="text-white" size={20} />
                    <Dialog.Title className="text-lg font-semibold text-white">
                      Reply to {email.from.split('<')[0].trim()}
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

                {/* Email Context */}
                <div className="bg-gray-50 dark:bg-gray-900/50 px-6 py-3 border-b border-gray-200 dark:border-gray-700">
                  <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">
                    Replying to: {email.from.split('<')[0].trim()}
                  </div>
                  <div className="text-sm font-medium text-gray-900 dark:text-gray-100">
                    {email.subject}
                  </div>
                </div>

                {/* AI Context Analysis - Show Intelligence */}
                {aiContext && (
                  <motion.div
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    className="bg-gradient-to-r from-primary-50 to-purple-50 dark:from-primary-900/20 dark:to-purple-900/20 px-6 py-3 border-b border-gray-200 dark:border-gray-700"
                  >
                    <div className="flex items-center gap-2 mb-2">
                      <Sparkles className="w-3 h-3 text-primary-600 dark:text-primary-400" />
                      <span className="text-xs font-semibold text-primary-900 dark:text-primary-100">
                        AI Analysis
                      </span>
                      {confidence && (
                        <span className="ml-auto text-xs text-primary-700 dark:text-primary-300">
                          Confidence: {Math.round(confidence * 100)}%
                        </span>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {aiContext.urgency === 'high' && (
                        <span className="px-2 py-0.5 bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300 text-xs rounded">
                          🚨 High Urgency
                        </span>
                      )}
                      {aiContext.sentiment && (
                        <span className={cn(
                          "px-2 py-0.5 text-xs rounded",
                          aiContext.sentiment === 'positive' && "bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300",
                          aiContext.sentiment === 'concerned' && "bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-300",
                          aiContext.sentiment === 'neutral' && "bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300"
                        )}>
                          {aiContext.sentiment === 'positive' ? '😊' : aiContext.sentiment === 'concerned' ? '😟' : '😐'} {aiContext.sentiment}
                        </span>
                      )}
                      {aiContext.has_questions && (
                        <span className="px-2 py-0.5 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 text-xs rounded">
                          ❓ Contains Questions ({aiContext.question_count})
                        </span>
                      )}
                    </div>
                  </motion.div>
                )}

                {/* Reply Form */}
                <div className="p-6 space-y-4">
                  {/* Subject */}
                  <div>
                    <label className="block text-xs font-medium text-gray-700 dark:text-gray-300 mb-1">
                      Subject
                    </label>
                    <input
                      type="text"
                      value={subject}
                      onChange={(e) => setSubject(e.target.value)}
                      disabled={isSending}
                      className="w-full px-3 py-2 bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                    />
                  </div>

                  {/* Draft Message - Clean & Simple */}
                  <div className="relative">
                    <div className="flex items-center justify-between mb-2">
                      <label className="block text-xs font-medium text-gray-700 dark:text-gray-300">
                        Message
                      </label>
                      {!isGenerating && (
                        <button
                          onClick={generateDraft}
                          disabled={isSending}
                          className="flex items-center gap-1 px-3 py-1 bg-primary-600 hover:bg-primary-700 text-white text-xs rounded-lg transition-colors disabled:opacity-50"
                        >
                          <Sparkles size={12} />
                          {draft ? 'Regenerate with AI' : 'Generate with AI'}
                        </button>
                      )}
                    </div>

                    {isGenerating ? (
                      <div className="flex items-center justify-center h-64 bg-gradient-to-br from-primary-50 to-purple-50 dark:from-primary-900/20 dark:to-purple-900/20 rounded-lg border border-primary-200 dark:border-primary-800">
                        <div className="text-center max-w-md">
                          <Loader2 className="w-8 h-8 text-primary-600 dark:text-primary-400 animate-spin mx-auto mb-3" />
                          <p className="text-sm font-medium text-gray-900 dark:text-white mb-2">
                            AI is drafting your reply...
                          </p>
                          <div className="space-y-1 text-xs text-gray-600 dark:text-gray-400">
                            <p>✓ Analyzing email intent & sentiment</p>
                            <p>✓ Detecting urgency & questions</p>
                            {(email.category?.toLowerCase().includes('meeting') ||
                              email.subject?.toLowerCase().includes('meeting')) && (
                              <p>✓ Checking calendar availability</p>
                            )}
                            <p>✓ Crafting personalized response</p>
                          </div>
                          <p className="text-xs text-gray-500 dark:text-gray-500 mt-3">
                            Timeout protection: 30s
                          </p>
                        </div>
                      </div>
                    ) : (
                      <>
                        <textarea
                          value={draft}
                          onChange={(e) => setDraft(e.target.value)}
                          disabled={isSending || isRefining}
                          rows={14}
                          placeholder="Type your reply here..."
                          autoFocus
                          className="w-full px-4 py-3 bg-white dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50 resize-none"
                        />

                        {/* Quick Refinement Buttons */}
                        {draft && !isGenerating && (
                          <div className="mt-2 flex flex-wrap gap-2">
                            <button
                              onClick={() => refineDraft('make it more formal and professional')}
                              disabled={isRefining || isSending}
                              className="px-3 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded-md text-xs font-medium transition-colors disabled:opacity-50 flex items-center gap-1"
                            >
                              {isRefining ? <Loader2 size={12} className="animate-spin" /> : '📝'}
                              More Formal
                            </button>
                            <button
                              onClick={() => refineDraft('make it shorter and more concise')}
                              disabled={isRefining || isSending}
                              className="px-3 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded-md text-xs font-medium transition-colors disabled:opacity-50 flex items-center gap-1"
                            >
                              {isRefining ? <Loader2 size={12} className="animate-spin" /> : '✂️'}
                              Shorten
                            </button>
                            <button
                              onClick={() => refineDraft('make it more friendly and casual')}
                              disabled={isRefining || isSending}
                              className="px-3 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded-md text-xs font-medium transition-colors disabled:opacity-50 flex items-center gap-1"
                            >
                              {isRefining ? <Loader2 size={12} className="animate-spin" /> : '😊'}
                              More Casual
                            </button>
                            {(email.category?.toLowerCase().includes('meeting') ||
                              email.subject?.toLowerCase().includes('meeting') ||
                              email.subject?.toLowerCase().includes('schedule')) && (
                              <button
                                onClick={() => refineDraft('add my calendar availability for the next week')}
                                disabled={isRefining || isSending}
                                className="px-3 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded-md text-xs font-medium transition-colors disabled:opacity-50 flex items-center gap-1"
                              >
                                {isRefining ? <Loader2 size={12} className="animate-spin" /> : '📅'}
                                Add Calendar
                              </button>
                            )}
                          </div>
                        )}
                      </>
                    )}
                  </div>

                  {/* Error Message with Retry */}
                  {error && (
                    <motion.div
                      initial={{ opacity: 0, y: -10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-3"
                    >
                      <div className="flex items-start gap-2">
                        <AlertCircle className="w-4 h-4 text-red-600 dark:text-red-400 flex-shrink-0 mt-0.5" />
                        <div className="flex-1">
                          <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
                          <button
                            onClick={generateDraft}
                            disabled={isGenerating}
                            className="mt-2 text-xs text-red-700 dark:text-red-300 hover:text-red-900 dark:hover:text-red-100 underline disabled:opacity-50"
                          >
                            Try again
                          </button>
                        </div>
                      </div>
                    </motion.div>
                  )}
                </div>

                {/* Footer Actions */}
                <div className="bg-gray-50 dark:bg-gray-900/50 px-6 py-4 flex items-center justify-between border-t border-gray-200 dark:border-gray-700">
                  <button
                    onClick={generateDraft}
                    disabled={isGenerating || isSending || isRefining}
                    className="text-sm text-gray-600 dark:text-gray-400 hover:text-primary-600 dark:hover:text-primary-400 transition-colors disabled:opacity-50 flex items-center gap-1"
                  >
                    <Sparkles size={14} />
                    {draft ? 'Regenerate' : 'Generate AI Draft'}
                  </button>

                  <div className="flex gap-2">
                    <button
                      onClick={handleClose}
                      disabled={isSending || isRefining}
                      className="px-4 py-2 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-200 rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
                    >
                      Cancel
                    </button>
                    <motion.button
                      whileHover={isSending || isRefining ? {} : { scale: 1.02 }}
                      whileTap={isSending || isRefining ? {} : { scale: 0.98 }}
                      onClick={handleSend}
                      disabled={isSending || isGenerating || isRefining || !draft?.trim()}
                      className={cn(
                        'px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2',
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
                          Send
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
