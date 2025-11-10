/**
 * Executive AI Dashboard - Chat-First Interface
 *
 * Three-column layout:
 * - Left: Calendar Widget (G8) + Priority Queue
 * - Center: Chat Console, Thread/Event Inspector
 * - Right: Suggestions
 */

import React, { useState, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Sparkles, Moon, Sun, Zap, CalendarPlus } from 'lucide-react';
import ChatConsole from './ChatConsole';
import PriorityQueue from './PriorityQueue';
import SuggestionsPanel from './SuggestionsPanel';
import CalendarWidget from './CalendarWidget';
import ScheduleMeetingModal from './ScheduleMeetingModal';
import { cn } from '../../utils/cn';
import { useHoverInspector } from '../../hooks/useHoverInspector';
import type { Email } from '../../services/types';

export type AuthorityLevel = 'AUTO' | 'CONFIRM' | 'SUGGEST';

interface DashboardProps {
  emails: Email[];
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
}

export default function Dashboard({ emails, theme, onToggleTheme }: DashboardProps) {
  const [authorityLevel, setAuthorityLevel] = useState<AuthorityLevel>('CONFIRM');
  const [selectedEmail, setSelectedEmail] = useState<Email | null>(null);
  const [hoveredEmail, setHoveredEmail] = useState<Email | null>(null);
  const [selectedEvent, setSelectedEvent] = useState<any | null>(null);
  const [inspectorMode, setInspectorMode] = useState<'hover' | 'selected'>('hover');
  const [showScheduleModal, setShowScheduleModal] = useState(false);

  // Auto-updating inspector on hover
  const { handleEmailHover } = useHoverInspector({
    onHoverEmail: (email) => {
      setHoveredEmail(email);
      setInspectorMode('hover');
    },
    hoverDelay: 200, // Ultra-responsive 200ms
    enabled: true,
  });

  // When user clicks, switch to selected mode
  const handleSelectEmail = useCallback((email: Email | null) => {
    setSelectedEmail(email);
    setInspectorMode('selected');
  }, []);

  // Authority level descriptions
  const authorityDescriptions: Record<AuthorityLevel, string> = {
    AUTO: 'Act without asking for low-risk/known cases',
    CONFIRM: 'Show safe preview with 1-tap confirm (default)',
    SUGGEST: 'Only suggest; no execution',
  };

  // Inspector now hover-only in email cards (removed from bottom)

  return (
    <div className={cn('h-screen flex flex-col', theme === 'dark' && 'dark')}>
      {/* Ultimate Header with smooth animations */}
      <motion.header
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        className="h-16 border-b border-gray-200 dark:border-gray-700 bg-gradient-to-r from-white to-gray-50 dark:from-gray-900 dark:to-gray-800 flex items-center justify-between px-6 relative overflow-hidden"
      >
        {/* Animated background gradient */}
        <div className="absolute inset-0 bg-gradient-to-r from-primary-500/5 to-purple-500/5 dark:from-primary-500/10 dark:to-purple-500/10" />

        <div className="relative flex items-center gap-3">
          <motion.div
            animate={{ rotate: [0, 360] }}
            transition={{ duration: 20, repeat: Infinity, ease: "linear" }}
          >
            <Sparkles className="w-6 h-6 text-primary-600 dark:text-primary-400" />
          </motion.div>
          <h1 className="text-lg font-bold bg-gradient-to-r from-primary-600 to-purple-600 dark:from-primary-400 dark:to-purple-400 bg-clip-text text-transparent">
            Executive AI Assistant
          </h1>
          {inspectorMode === 'hover' && hoveredEmail && (
            <motion.div
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="flex items-center gap-2 px-3 py-1 rounded-full bg-primary-100 dark:bg-primary-900/30 text-xs font-medium text-primary-700 dark:text-primary-300"
            >
              <Zap className="w-3 h-3" />
              Hover Mode
            </motion.div>
          )}
        </div>

        <div className="relative flex items-center gap-4">
          {/* Schedule Meeting Button (G9) */}
          <motion.button
            onClick={() => setShowScheduleModal(true)}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 text-white font-semibold shadow-md hover:shadow-lg transition-all flex items-center gap-2"
            title="Schedule a new meeting"
          >
            <CalendarPlus className="w-4 h-4" />
            <span className="text-sm">Schedule Meeting</span>
          </motion.button>

          {/* Authority Level Toggle */}
          <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/80 dark:bg-gray-800/80 backdrop-blur-sm border border-gray-200 dark:border-gray-700 shadow-sm">
            <span className="text-xs text-gray-600 dark:text-gray-400 font-medium">Authority:</span>
            <div className="flex gap-1">
              {(['AUTO', 'CONFIRM', 'SUGGEST'] as AuthorityLevel[]).map((level) => (
                <motion.button
                  key={level}
                  onClick={() => setAuthorityLevel(level)}
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  className={cn(
                    'px-3 py-1 rounded-lg text-xs font-medium transition-all',
                    authorityLevel === level
                      ? 'bg-gradient-to-r from-primary-600 to-primary-700 text-white shadow-md'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                  )}
                  title={authorityDescriptions[level]}
                >
                  {level}
                </motion.button>
              ))}
            </div>
          </div>

          {/* Theme Toggle */}
          <motion.button
            onClick={onToggleTheme}
            whileHover={{ scale: 1.1, rotate: 15 }}
            whileTap={{ scale: 0.9 }}
            className="p-2.5 rounded-xl bg-white/80 dark:bg-gray-800/80 backdrop-blur-sm border border-gray-200 dark:border-gray-700 shadow-sm hover:shadow-md transition-all"
            title="Toggle theme"
          >
            <AnimatePresence mode="wait">
              {theme === 'dark' ? (
                <motion.div
                  key="sun"
                  initial={{ rotate: -90, opacity: 0 }}
                  animate={{ rotate: 0, opacity: 1 }}
                  exit={{ rotate: 90, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                >
                  <Sun className="w-5 h-5 text-amber-500" />
                </motion.div>
              ) : (
                <motion.div
                  key="moon"
                  initial={{ rotate: 90, opacity: 0 }}
                  animate={{ rotate: 0, opacity: 1 }}
                  exit={{ rotate: -90, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                >
                  <Moon className="w-5 h-5 text-indigo-600" />
                </motion.div>
              )}
            </AnimatePresence>
          </motion.button>
        </div>
      </motion.header>

      {/* Three-Column Layout with smooth transitions */}
      <div className="flex-1 flex overflow-hidden bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-950 dark:to-gray-900">
        {/* Left Column: Priority Queue - Hidden in overlay mode (narrow windows) */}
        <motion.div
          initial={{ x: -20, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          transition={{ delay: 0.1 }}
          className="hidden lg:flex w-80 border-r border-gray-200 dark:border-gray-700 bg-white/80 dark:bg-gray-900/80 relative flex-col"
        >
          <div className="flex-1 overflow-y-auto scrollbar-thin scrollbar-thumb-gray-300 dark:scrollbar-thumb-gray-600">
            <div className="p-4 pl-6 space-y-6">
              {/* Calendar Widget (G8) */}
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2 mb-3">
                  <motion.div
                    animate={{ scale: [1, 1.1, 1] }}
                    transition={{ duration: 2, repeat: Infinity }}
                  >
                    📅
                  </motion.div>
                  Upcoming Events
                </h2>
                <CalendarWidget days={3} maxEvents={5} />
              </div>

              {/* Priority Queue */}
              <PriorityQueue
                emails={emails}
                onSelectEmail={handleSelectEmail}
                onHoverEmail={handleEmailHover}
                authorityLevel={authorityLevel}
                selectedEmailId={selectedEmail?.id}
                hoveredEmailId={hoveredEmail?.id}
              />
            </div>
          </div>
        </motion.div>

        {/* Center Column: Chat Console + Inspector */}
        <motion.div
          initial={{ y: 20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="flex-1 flex flex-col overflow-hidden"
        >
          <div className="flex-1 overflow-y-auto scrollbar-thin scrollbar-thumb-gray-300 dark:scrollbar-thumb-gray-600">
            <ChatConsole
              emails={emails}
              authorityLevel={authorityLevel}
              selectedEmail={selectedEmail}
              selectedEvent={selectedEvent}
            />
          </div>

          {/* Inspector removed from bottom - now hover-only in email cards */}
        </motion.div>

        {/* Right Column: AI Suggestions - Compact - Hidden in overlay mode (narrow windows) */}
        <motion.div
          initial={{ x: 20, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          transition={{ delay: 0.3 }}
          className="hidden xl:flex w-[320px] border-l border-gray-200 dark:border-gray-700 bg-white/80 dark:bg-gray-900/80 flex-col"
        >
          <div className="flex-1 overflow-hidden">
            <div className="p-3 h-full">
              <SuggestionsPanel
                emails={emails}
                authorityLevel={authorityLevel}
                onSelectEmail={handleSelectEmail}
                onHoverEmail={handleEmailHover}
              />
            </div>
          </div>
        </motion.div>
      </div>

      {/* Schedule Meeting Modal (G9) */}
      <ScheduleMeetingModal
        isOpen={showScheduleModal}
        onClose={() => setShowScheduleModal(false)}
        onSuccess={(eventId) => {
          console.log('[Dashboard] Meeting created:', eventId);
          setShowScheduleModal(false);
        }}
      />
    </div>
  );
}
