/**
 * Executive AI Overlay - OPTIMIZED Complete Dashboard in Compact Form
 *
 * Collapsed: Small floating button with notification badge (60px)
 * Expanded: Full-featured slide-out panel with ALL dashboard capabilities:
 *   - Header: Theme toggle, Authority level, Stats
 *   - Urgency Sections: Urgent, Time-Sensitive, Approvals (with time estimates)
 *   - Strategic Suggestions: AI-powered action recommendations
 *   - AI Chat Console: Natural language commands
 *   - Email Actions: AI Reply, Done, Delete (one-click)
 *
 * Design: Non-blocking, professional, smooth animations, complete feature parity
 */

import React, { useState, useEffect, useCallback, useContext } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Mail,
  Reply,
  CheckCircle2,
  Trash2,
  Clock,
  X,
  Sparkles,
  Send,
  ChevronRight,
  ChevronLeft,
  Zap,
  AlertCircle,
  Calendar,
  MessageSquare,
  Check,
  CheckCircle,
  Timer,
  Moon,
  Sun,
  CheckSquare,
  Users,
  Bell,
  ExternalLink,
} from 'lucide-react';
import { cn } from '../utils/cn';
import type { Email } from '../services/types';
import { jwtAuth } from '../services/auth/JWTAuthService';
import ReplyModal from '../components/ReplyModal/ReplyModal';
import { useEmails } from '../contexts/EmailContext';
import { classifyByPriority, type PriorityEmail } from '../utils/emailPriority';
import { estimateHandlingTime, estimateBatchTime } from '../utils/timeEstimation';
import { calculateImpactScore } from '../utils/impactScoring';
import { generateStrategicSuggestions, type StrategicSuggestion } from '../utils/strategicSuggestions';
import { useTheme } from '../hooks/useTheme';
import { ToastContext } from '../App';
import type { AuthorityLevel } from '../components/Dashboard/Dashboard';

// Helper to get auth headers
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

export default function NewOverlayPage() {
  const [isExpanded, setIsExpanded] = useState(false);
  const [replyEmail, setReplyEmail] = useState<any | null>(null);
  const [chatInput, setChatInput] = useState('');
  const [chatMessages, setChatMessages] = useState<Array<{ role: string; content: string }>>([]);
  const [isChatProcessing, setIsChatProcessing] = useState(false);
  const [authorityLevel, setAuthorityLevel] = useState<AuthorityLevel>('CONFIRM');
  const [selectedEmailId, setSelectedEmailId] = useState<string | null>(null);

  const { theme, toggleTheme } = useTheme();
  const toast = useContext(ToastContext);

  // Resize overlay window when expanding/collapsing
  const handleSetExpanded = useCallback((expanded: boolean) => {
    setIsExpanded(expanded);
    window.electronAPI?.resizeOverlay(expanded);
  }, []);

  // Use EmailContext for real-time email state
  const { emails, doneWithEmail, deleteEmail, markAsRead, refreshEmails } = useEmails();

  // Get priority emails and urgency bands
  const priorityEmails = classifyByPriority(emails).slice(0, 15);
  const urgentEmails = priorityEmails.filter(e => e.urgencyBand === 'urgent');
  const timeSensitiveEmails = priorityEmails.filter(e => e.urgencyBand === 'time-sensitive');
  const approvalsEmails = priorityEmails.filter(e => e.urgencyBand === 'approvals');
  const totalCount = priorityEmails.length;
  const urgentCount = urgentEmails.length;

  // Generate strategic suggestions
  const strategicSuggestions = generateStrategicSuggestions(emails).slice(0, 3);

  // Calculate total time estimate
  const totalTimeEstimate = estimateBatchTime(priorityEmails);

  // Auto-refresh emails
  useEffect(() => {
    refreshEmails();
    const interval = setInterval(refreshEmails, 30000);
    return () => clearInterval(interval);
  }, [refreshEmails]);

  const handleReply = (email: PriorityEmail) => {
    setReplyEmail({
      id: email.id,
      from: email.from,
      subject: email.subject,
      snippet: email.snippet || '',
      timestamp: email.timestamp || new Date().toISOString(),
      to: email.to || '',
      thread_id: email.threadId || null,
    });
  };

  const handleDone = async (email: PriorityEmail) => {
    const success = await doneWithEmail(email.id);
    if (success) {
      toast?.success('Done', `Handled email from ${email.from.split('<')[0].trim()}`);
    }
  };

  const handleDelete = async (email: PriorityEmail) => {
    const success = await deleteEmail(email.id);
    if (success) {
      toast?.success('Deleted', `Email from ${email.from.split('<')[0].trim()}`);
    }
  };

  const handleChatSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim() || isChatProcessing) return;

    const userMessage = chatInput.trim();
    setChatInput('');
    setChatMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsChatProcessing(true);

    try {
      const response = await fetch('http://localhost:5002/api/chat', {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          message: userMessage,
          context: {
            emails: priorityEmails.slice(0, 5).map(e => ({
              id: e.id,
              from: e.from,
              subject: e.subject,
              snippet: e.snippet,
            })),
            authority_level: authorityLevel,
          },
        }),
      });

      const data = await response.json();
      setChatMessages(prev => [...prev, { role: 'assistant', content: data.response || 'I understand.' }]);
    } catch (error) {
      console.error('[Overlay] Chat error:', error);
      setChatMessages(prev => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error.' }]);
    } finally {
      setIsChatProcessing(false);
    }
  };

  const handleSuggestionAction = (suggestion: StrategicSuggestion) => {
    if (suggestion.type === 'email-reply' && suggestion.relatedEmail) {
      handleReply(suggestion.relatedEmail as PriorityEmail);
    }
  };

  // Authority level descriptions
  const authorityDescriptions: Record<AuthorityLevel, string> = {
    AUTO: 'Act without asking',
    CONFIRM: '1-tap confirm (default)',
    SUGGEST: 'Only suggest',
  };

  return (
    <div className={cn('fixed inset-0 pointer-events-none', theme === 'dark' && 'dark')}>
      <div className="absolute top-5 right-5 bottom-5 flex flex-col pointer-events-auto">
        {/* Collapsed State - Floating Button */}
        <AnimatePresence>
          {!isExpanded && (
            <motion.button
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.8, opacity: 0 }}
              whileHover={{ scale: 1.1 }}
              whileTap={{ scale: 0.95 }}
              onClick={() => handleSetExpanded(true)}
              className="relative w-16 h-16 rounded-full bg-gradient-to-br from-primary-600 to-purple-600 shadow-2xl flex items-center justify-center group"
            >
              {/* Notification Badge */}
              {totalCount > 0 && (
                <motion.div
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  className="absolute -top-2 -right-2 w-7 h-7 rounded-full bg-red-500 text-white text-xs font-bold flex items-center justify-center border-2 border-white shadow-lg"
                >
                  {totalCount > 99 ? '99+' : totalCount}
                </motion.div>
              )}

              {/* Icon */}
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
              >
                <Sparkles className="w-7 h-7 text-white" />
              </motion.div>

              {/* Pulse Ring for urgent emails */}
              {urgentCount > 0 && (
                <span className="absolute inset-0 rounded-full bg-red-500 opacity-75 animate-ping" />
              )}
            </motion.button>
          )}
        </AnimatePresence>

        {/* Expanded State - Slide-out Panel */}
        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ x: 380, opacity: 0 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: 380, opacity: 0 }}
              transition={{ type: 'spring', damping: 25, stiffness: 200 }}
              className="w-[380px] flex-1 min-h-0 bg-white dark:bg-gray-900 backdrop-blur-xl rounded-2xl shadow-2xl border border-gray-200 dark:border-gray-700 flex flex-col overflow-hidden"
            >
              {/* OPTIMIZED Header - BIGGER with 2-row layout */}
              <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700 bg-gradient-to-r from-primary-600 to-purple-600">
                {/* Top row: Branding */}
                <div className="flex items-center gap-2.5 mb-2">
                  <Sparkles className="w-6 h-6 text-white" />
                  <h2 className="text-white font-bold text-lg">Executive AI</h2>
                </div>

                {/* Bottom row: Stats and Controls */}
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {totalCount > 0 && (
                      <div className="px-2 py-0.5 rounded-full bg-white/20 text-white text-xs font-bold">
                        {totalCount}
                      </div>
                    )}
                    {priorityEmails.length > 0 && (
                      <div className="flex items-center gap-1 px-2 py-0.5 rounded-full bg-white/20 text-white text-xs font-semibold">
                        <Timer className="w-3 h-3" />
                        {totalTimeEstimate.label}
                      </div>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                  {/* Authority Level Toggle */}
                  <div className="flex gap-1 bg-white/10 rounded-lg p-0.5">
                    {(['AUTO', 'CONFIRM', 'SUGGEST'] as AuthorityLevel[]).map((level) => (
                      <button
                        key={level}
                        onClick={() => setAuthorityLevel(level)}
                        className={cn(
                          'px-2 py-1 rounded text-xs font-medium transition-all',
                          authorityLevel === level
                            ? 'bg-white text-primary-600 shadow-sm'
                            : 'text-white/70 hover:text-white hover:bg-white/10'
                        )}
                        title={authorityDescriptions[level]}
                      >
                        {level}
                      </button>
                    ))}
                  </div>

                  {/* Theme Toggle */}
                  <button
                    onClick={toggleTheme}
                    className="p-1.5 hover:bg-white/20 rounded-lg transition-colors"
                    title="Toggle theme"
                  >
                    {theme === 'dark' ? (
                      <Sun className="w-4 h-4 text-white" />
                    ) : (
                      <Moon className="w-4 h-4 text-white" />
                    )}
                  </button>

                  {/* Collapse Button */}
                  <button
                    onClick={() => handleSetExpanded(false)}
                    className="p-1 hover:bg-white/20 rounded-lg transition-colors"
                  >
                    <ChevronRight className="w-5 h-5 text-white" />
                  </button>
                </div>
                </div>
              </div>

              {/* OPTIMIZED Content Area - Scrollable (emails only) */}
              <div className="flex-1 overflow-y-auto min-h-0">
                <div className="p-2 space-y-2">
                  {/* Priority Queue with Urgency Sections */}
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="text-xs font-semibold text-gray-600 dark:text-gray-400 uppercase tracking-wide flex items-center gap-1">
                        <Zap className="w-3.5 h-3.5" />
                        Priority Queue
                      </h3>
                    </div>

                    {priorityEmails.length === 0 ? (
                      <div className="text-center py-8">
                        <CheckCircle className="w-12 h-12 mx-auto mb-2 text-green-500" />
                        <p className="text-sm text-gray-600 dark:text-gray-400 font-medium">All Caught Up!</p>
                        <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">No priority emails</p>
                      </div>
                    ) : (
                      <div className="space-y-2.5">
                        {/* URGENT Section */}
                        {urgentEmails.length > 0 && (
                          <UrgencySection
                            title="Urgent"
                            icon={AlertCircle}
                            color="red"
                            emails={urgentEmails}
                            onReply={handleReply}
                            onDone={handleDone}
                            onDelete={handleDelete}
                            selectedEmailId={selectedEmailId}
                            setSelectedEmailId={setSelectedEmailId}
                          />
                        )}

                        {/* TIME-SENSITIVE Section */}
                        {timeSensitiveEmails.length > 0 && (
                          <UrgencySection
                            title="Time-Sensitive"
                            icon={Clock}
                            color="orange"
                            emails={timeSensitiveEmails}
                            onReply={handleReply}
                            onDone={handleDone}
                            onDelete={handleDelete}
                            selectedEmailId={selectedEmailId}
                            setSelectedEmailId={setSelectedEmailId}
                          />
                        )}

                        {/* APPROVALS Section */}
                        {approvalsEmails.length > 0 && (
                          <UrgencySection
                            title="Approvals Needed"
                            icon={CheckSquare}
                            color="blue"
                            emails={approvalsEmails}
                            onReply={handleReply}
                            onDone={handleDone}
                            onDelete={handleDelete}
                            selectedEmailId={selectedEmailId}
                            setSelectedEmailId={setSelectedEmailId}
                          />
                        )}
                      </div>
                    )}
                  </div>

                  {/* Strategic Suggestions Section */}
                  {strategicSuggestions.length > 0 && (
                    <div>
                      <div className="flex items-center gap-1.5 mb-2">
                        <Zap className="w-3.5 h-3.5 text-primary-600 dark:text-primary-400" />
                        <h3 className="text-xs font-semibold text-gray-900 dark:text-white uppercase tracking-wide">
                          Strategic Actions
                        </h3>
                        <span className="text-xs text-gray-500 dark:text-gray-400">
                          ({strategicSuggestions.length})
                        </span>
                      </div>
                      <div className="space-y-2">
                        {strategicSuggestions.map((suggestion) => (
                          <SuggestionCard
                            key={suggestion.id}
                            suggestion={suggestion}
                            onAction={() => handleSuggestionAction(suggestion)}
                          />
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* AI Chat Console - ALWAYS VISIBLE (Fixed Bottom Section) */}
              <div className="border-t-2 border-primary-500 dark:border-primary-600 bg-gray-50 dark:bg-gray-800 flex flex-col flex-shrink-0" style={{ height: '200px' }}>
                <div className="flex items-center gap-1.5 px-2 py-1.5 border-b border-gray-200 dark:border-gray-700 bg-gradient-to-r from-gray-100 to-gray-50 dark:from-gray-800 dark:to-gray-900">
                  <MessageSquare className="w-3.5 h-3.5 text-primary-600 dark:text-primary-400" />
                  <h3 className="text-[10px] font-bold text-gray-900 dark:text-white">AI Chat</h3>
                </div>

                {/* Chat Messages */}
                <div className="flex-1 overflow-y-auto px-2 py-1.5 space-y-1.5 text-[10px]">
                  {chatMessages.length === 0 && (
                    <p className="text-gray-500 dark:text-gray-400 text-center py-3 text-[10px]">
                      Ask me anything...
                    </p>
                  )}
                  {chatMessages.map((msg, idx) => (
                    <motion.div
                      key={idx}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className={cn(
                        'p-1.5 rounded-lg max-w-[75%] break-words',
                        msg.role === 'user'
                          ? 'bg-primary-600 text-white ml-auto'
                          : 'bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white'
                      )}
                    >
                      {msg.content}
                    </motion.div>
                  ))}
                  {isChatProcessing && (
                    <div className="flex gap-1 items-center bg-gray-200 dark:bg-gray-700 p-1.5 rounded-lg w-14">
                      <motion.div animate={{ scale: [1, 1.3, 1] }} transition={{ repeat: Infinity, duration: 0.8, delay: 0 }} className="w-1.5 h-1.5 rounded-full bg-primary-500" />
                      <motion.div animate={{ scale: [1, 1.3, 1] }} transition={{ repeat: Infinity, duration: 0.8, delay: 0.2 }} className="w-1.5 h-1.5 rounded-full bg-primary-500" />
                      <motion.div animate={{ scale: [1, 1.3, 1] }} transition={{ repeat: Infinity, duration: 0.8, delay: 0.4 }} className="w-1.5 h-1.5 rounded-full bg-primary-500" />
                    </div>
                  )}
                </div>

                {/* Chat Input */}
                <form onSubmit={handleChatSubmit} className="px-2 pb-2">
                  <div className="relative">
                    <input
                      type="text"
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Type..."
                      disabled={isChatProcessing}
                      className="w-full px-2 py-1.5 pr-9 rounded-lg border border-gray-600 bg-gray-900 text-white placeholder-gray-400 text-[10px] focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                      style={{ color: '#FFFFFF' }}
                    />
                    <button
                      type="submit"
                      disabled={!chatInput.trim() || isChatProcessing}
                      className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 rounded-lg bg-primary-600 text-white disabled:opacity-50 disabled:cursor-not-allowed hover:bg-primary-700 transition-colors"
                    >
                      <Send className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </form>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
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
    </div>
  );
}

// OPTIMIZED Urgency Section Component
interface UrgencySectionProps {
  title: string;
  icon: React.ComponentType<any>;
  color: 'red' | 'orange' | 'blue';
  emails: PriorityEmail[];
  onReply: (email: PriorityEmail) => void;
  onArchive: (email: PriorityEmail) => void;
  onDelete: (email: PriorityEmail) => void;
  selectedEmailId: string | null;
  setSelectedEmailId: (id: string | null) => void;
}

function UrgencySection({
  title,
  icon: Icon,
  color,
  emails,
  onReply,
  onArchive,
  onDelete,
  selectedEmailId,
  setSelectedEmailId,
}: UrgencySectionProps) {
  const colorClasses = {
    red: 'bg-red-100 dark:bg-red-900/20 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800',
    orange: 'bg-orange-100 dark:bg-orange-900/20 text-orange-700 dark:text-orange-300 border-orange-200 dark:border-orange-800',
    blue: 'bg-blue-100 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800',
  };

  return (
    <div>
      <div className={cn('flex items-center gap-2 px-2 py-1 rounded-lg mb-2 border', colorClasses[color])}>
        <Icon className="w-3.5 h-3.5" />
        <span className="text-xs font-semibold">{title}</span>
        <span className="text-xs opacity-70">({emails.length})</span>
      </div>
      <div className="space-y-2">
        {emails.map((email) => (
          <OptimizedEmailCard
            key={email.id}
            email={email}
            onReply={() => onReply(email)}
            onDone={() => onDone(email)}
            onDelete={() => onDelete(email)}
            isSelected={selectedEmailId === email.id}
            onSelect={() => setSelectedEmailId(email.id)}
            urgencyColor={color}
          />
        ))}
      </div>
    </div>
  );
}

// OPTIMIZED Email Card Component
interface OptimizedEmailCardProps {
  email: PriorityEmail;
  onReply: () => void;
  onDone: () => void;
  onDelete: () => void;
  isSelected: boolean;
  onSelect: () => void;
  urgencyColor: 'red' | 'orange' | 'blue';
}

function OptimizedEmailCard({
  email,
  onReply,
  onDone,
  onDelete,
  isSelected,
  onSelect,
  urgencyColor,
}: OptimizedEmailCardProps) {
  const [isHovered, setIsHovered] = useState(false);

  const urgencyBorderColor = {
    red: 'border-l-red-500',
    orange: 'border-l-orange-500',
    blue: 'border-l-blue-500',
  };

  const timeEstimate = estimateHandlingTime(email);
  const impactScore = calculateImpactScore(email);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: 1.01 }}
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      onClick={onSelect}
      className={cn(
        'bg-white dark:bg-gray-800 rounded-lg border-l-4 p-1.5 shadow-sm hover:shadow-md transition-all cursor-pointer',
        urgencyBorderColor[urgencyColor],
        isSelected && 'ring-2 ring-primary-500'
      )}
    >
      {/* Email Info */}
      <div className="flex items-start justify-between gap-1 mb-1">
        <div className="flex-1 min-w-0 overflow-hidden">
          <div className="flex items-center gap-1 mb-0.5">
            <Mail className="w-3 h-3 text-primary-600 dark:text-primary-400 flex-shrink-0" />
            <h4 className="font-semibold text-gray-900 dark:text-white text-[9px] truncate">
              {email.from?.split('<')[0].trim() || 'Unknown'}
            </h4>
          </div>
          <p className="text-[9px] text-gray-600 dark:text-gray-400 font-medium truncate ml-3.5">
            {email.subject}
          </p>
          <p className="text-[9px] text-gray-500 dark:text-gray-500 truncate ml-3.5 mt-0.5">
            {email.snippet}
          </p>
        </div>

        {/* Stats Badge */}
        <div className="flex flex-col items-end gap-0.5 flex-shrink-0">
          <div className="flex items-center gap-0.5 px-1 py-0.5 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
            <Timer className="w-2.5 h-2.5" />
            <span className="text-[9px] font-semibold">{timeEstimate.label}</span>
          </div>
          {impactScore >= 7 && (
            <div className="flex items-center gap-0.5 px-1 py-0.5 rounded bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300">
              <Zap className="w-2.5 h-2.5" />
              <span className="text-[9px] font-semibold">High</span>
            </div>
          )}
        </div>
      </div>

      {/* Quick Actions (show on hover) */}
      <AnimatePresence>
        {isHovered && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="flex gap-1 mt-2 overflow-hidden"
          >
            <button
              onClick={(e) => {
                e.stopPropagation();
                onReply();
              }}
              className="flex-1 flex items-center justify-center gap-0.5 px-1 py-1 rounded bg-primary-600 text-white text-[9px] font-medium hover:bg-primary-700 transition-colors"
            >
              <Sparkles className="w-2.5 h-2.5" />
              <span>Reply</span>
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                const threadId = email.thread_id || email.id;
                const url = `https://mail.google.com/mail/u/0/#inbox/${threadId}`;
                if (window.electronAPI?.openExternal) {
                  window.electronAPI.openExternal(url);
                } else {
                  window.open(url, '_blank');
                }
              }}
              className="p-1 rounded bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 hover:bg-blue-200 dark:hover:bg-blue-900/50 transition-colors"
              title="Open in Gmail"
            >
              <ExternalLink className="w-3 h-3" />
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDone();
              }}
              className="p-1.5 rounded bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400 hover:bg-green-200 dark:hover:bg-green-900/50 transition-colors"
              title="Done (mark as read & handled)"
            >
              <CheckCircle2 className="w-3 h-3" />
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDelete();
              }}
              className="p-1 rounded bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 hover:bg-red-200 dark:hover:bg-red-900/50 transition-colors"
              title="Delete (move to trash)"
            >
              <Trash2 className="w-3 h-3" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// OPTIMIZED Suggestion Card Component
interface SuggestionCardProps {
  suggestion: StrategicSuggestion;
  onAction: () => void;
}

function SuggestionCard({ suggestion, onAction }: SuggestionCardProps) {
  const getIcon = () => {
    switch (suggestion.type) {
      case 'email-reply':
        return <Send className="w-3.5 h-3.5" />;
      case 'meeting-schedule':
        return <Calendar className="w-3.5 h-3.5" />;
      case 'task-bundle':
        return <Users className="w-3.5 h-3.5" />;
      case 'follow-up':
        return <Bell className="w-3.5 h-3.5" />;
      default:
        return <Sparkles className="w-3.5 h-3.5" />;
    }
  };

  const getColor = () => {
    switch (suggestion.priority) {
      case 'high':
        return 'bg-red-100 dark:bg-red-900/20 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800';
      case 'medium':
        return 'bg-orange-100 dark:bg-orange-900/20 text-orange-700 dark:text-orange-300 border-orange-200 dark:border-orange-800';
      default:
        return 'bg-blue-100 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800';
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: 1.01 }}
      className={cn(
        'p-2 rounded-lg border cursor-pointer hover:shadow-sm transition-all',
        getColor()
      )}
      onClick={onAction}
    >
      <div className="flex items-start gap-1.5">
        <div className="flex-shrink-0 mt-0.5">{getIcon()}</div>
        <div className="flex-1 min-w-0">
          <p className="text-[10px] font-semibold mb-0.5">{suggestion.title}</p>
          <p className="text-[10px] opacity-80 line-clamp-2">{suggestion.description}</p>
          {suggestion.estimatedTime && (
            <div className="flex items-center gap-0.5 mt-1">
              <Timer className="w-2.5 h-2.5" />
              <span className="text-[9px] font-medium">{suggestion.estimatedTime}</span>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
}
