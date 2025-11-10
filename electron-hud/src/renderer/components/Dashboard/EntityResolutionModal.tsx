/**
 * Entity Resolution Modal - Handles person name disambiguation (G6 requirement)
 *
 * Shows when AI needs help resolving a person name to an email address.
 * Handles three scenarios:
 * 1. Multiple matches found (disambiguation required)
 * 2. No match found (suggest manual email entry)
 * 3. Single exact match (auto-select, no modal needed)
 *
 * Example flow:
 * User: "Email John about the meeting"
 * System: Finds 3 Johns in contacts
 * Modal: Shows 3 options to choose from
 * User: Selects "John Smith <john.smith@company.com>"
 * System: Continues with selected email
 */

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  User,
  Mail,
  Clock,
  X,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react';
import { cn } from '../../utils/cn';

interface PersonCandidate {
  email: string;
  display_name?: string;
  source: string;
  confidence: number;
  last_contact?: string;
  match_reason?: string;
}

interface EntityResolutionModalProps {
  isOpen: boolean;
  onClose: () => void;
  query: string;
  candidates?: PersonCandidate[];
  onSelect: (email: string) => void;
  onManualEntry?: () => void;
  type?: 'disambiguation' | 'no_match';
}

export default function EntityResolutionModal({
  isOpen,
  onClose,
  query,
  candidates = [],
  onSelect,
  onManualEntry,
  type = 'disambiguation',
}: EntityResolutionModalProps) {
  const [manualEmail, setManualEmail] = useState('');
  const [showManualEntry, setShowManualEntry] = useState(type === 'no_match');

  const handleSelectCandidate = (email: string) => {
    onSelect(email);
    onClose();
  };

  const handleManualSubmit = () => {
    if (manualEmail && isValidEmail(manualEmail)) {
      onSelect(manualEmail);
      onClose();
    }
  };

  if (!isOpen) return null;

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="absolute inset-0 bg-black/50 backdrop-blur-sm"
          onClick={onClose}
        />

        {/* Modal */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          transition={{ type: 'spring', stiffness: 300, damping: 30 }}
          className="relative bg-white dark:bg-gray-900 rounded-2xl shadow-2xl max-w-lg w-full max-h-[80vh] overflow-hidden border border-gray-200 dark:border-gray-700"
        >
          {/* Header */}
          <div className="sticky top-0 bg-gradient-to-r from-blue-600 to-indigo-600 p-6 text-white">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <h2 className="text-xl font-bold mb-1">
                  {type === 'disambiguation' ? 'Multiple people found' : 'Person not found'}
                </h2>
                <p className="text-blue-100 text-sm">
                  {type === 'disambiguation'
                    ? `Who did you mean by "${query}"?`
                    : `Couldn't find "${query}" in your contacts`
                  }
                </p>
              </div>
              <button
                onClick={onClose}
                className="p-2 rounded-lg hover:bg-white/20 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Content */}
          <div className="p-6 overflow-y-auto max-h-[60vh]">
            {type === 'disambiguation' && candidates.length > 0 && !showManualEntry && (
              <div className="space-y-3">
                <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
                  Select the person you want to contact:
                </p>
                {candidates.map((candidate, idx) => (
                  <PersonCard
                    key={candidate.email}
                    candidate={candidate}
                    index={idx}
                    onSelect={() => handleSelectCandidate(candidate.email)}
                  />
                ))}

                <button
                  onClick={() => setShowManualEntry(true)}
                  className="w-full mt-4 px-4 py-3 rounded-xl border-2 border-dashed border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 hover:border-blue-500 hover:text-blue-600 dark:hover:text-blue-400 transition-colors text-sm font-medium"
                >
                  None of these? Enter email manually
                </button>
              </div>
            )}

            {(type === 'no_match' || showManualEntry) && (
              <div className="space-y-4">
                <div className="flex items-start gap-3 p-4 rounded-xl bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800">
                  <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-amber-900 dark:text-amber-200 mb-1">
                      No matches in your contacts or recent emails
                    </p>
                    <p className="text-xs text-amber-700 dark:text-amber-300">
                      Try searching by email address or enter it manually below.
                    </p>
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    Email Address
                  </label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                    <input
                      type="email"
                      value={manualEmail}
                      onChange={(e) => setManualEmail(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          handleManualSubmit();
                        }
                      }}
                      placeholder="john.smith@company.com"
                      className="w-full pl-11 pr-4 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                      autoFocus
                    />
                  </div>
                  {manualEmail && !isValidEmail(manualEmail) && (
                    <p className="text-xs text-red-600 dark:text-red-400">
                      Please enter a valid email address
                    </p>
                  )}
                </div>

                <button
                  onClick={handleManualSubmit}
                  disabled={!manualEmail || !isValidEmail(manualEmail)}
                  className={cn(
                    'w-full px-4 py-3 rounded-xl font-semibold transition-all shadow-md hover:shadow-lg',
                    manualEmail && isValidEmail(manualEmail)
                      ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white hover:from-blue-700 hover:to-indigo-700'
                      : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
                  )}
                >
                  Use this email
                </button>

                {type === 'disambiguation' && showManualEntry && (
                  <button
                    onClick={() => setShowManualEntry(false)}
                    className="w-full px-4 py-2 rounded-xl text-sm text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                  >
                    ← Back to suggestions
                  </button>
                )}
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}

function PersonCard({
  candidate,
  index,
  onSelect,
}: {
  candidate: PersonCandidate;
  index: number;
  onSelect: () => void;
}) {
  const confidenceColor =
    candidate.confidence >= 0.9
      ? 'text-green-600 dark:text-green-400'
      : candidate.confidence >= 0.7
      ? 'text-blue-600 dark:text-blue-400'
      : 'text-gray-600 dark:text-gray-400';

  const sourceLabel = {
    gmail: 'Gmail',
    contacts: 'Contacts',
    calendar: 'Calendar',
    recent: 'Recent',
  }[candidate.source] || candidate.source;

  return (
    <motion.button
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.05 }}
      onClick={onSelect}
      className="w-full p-4 rounded-xl border-2 border-gray-200 dark:border-gray-700 hover:border-blue-500 dark:hover:border-blue-500 bg-white dark:bg-gray-800 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-all text-left group"
    >
      <div className="flex items-start gap-3">
        {/* Avatar */}
        <div className="w-12 h-12 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center text-white font-bold text-lg flex-shrink-0">
          {getInitials(candidate.display_name || candidate.email)}
        </div>

        {/* Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2 mb-1">
            <h3 className="font-semibold text-gray-900 dark:text-white truncate">
              {candidate.display_name || candidate.email}
            </h3>
            <span className={cn('text-xs font-medium px-2 py-1 rounded-full bg-gray-100 dark:bg-gray-700', confidenceColor)}>
              {Math.round(candidate.confidence * 100)}% match
            </span>
          </div>

          <p className="text-sm text-gray-600 dark:text-gray-400 truncate mb-2">
            <Mail className="w-3 h-3 inline mr-1" />
            {candidate.email}
          </p>

          <div className="flex items-center gap-3 text-xs text-gray-500 dark:text-gray-400">
            <span className="flex items-center gap-1">
              <User className="w-3 h-3" />
              {sourceLabel}
            </span>
            {candidate.last_contact && (
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3" />
                {formatRelativeTime(candidate.last_contact)}
              </span>
            )}
          </div>

          {candidate.match_reason && (
            <p className="text-xs text-blue-600 dark:text-blue-400 mt-2 italic">
              {candidate.match_reason}
            </p>
          )}
        </div>

        {/* Select indicator */}
        <div className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity">
          <CheckCircle2 className="w-5 h-5 text-blue-600 dark:text-blue-400" />
        </div>
      </div>
    </motion.button>
  );
}

// Helper functions
function getInitials(name: string): string {
  if (!name) return '?';

  // If it's an email, use first letter
  if (name.includes('@')) {
    return name.charAt(0).toUpperCase();
  }

  // Otherwise, use initials from name
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
  }
  return parts[0].charAt(0).toUpperCase();
}

function isValidEmail(email: string): boolean {
  const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
  return emailRegex.test(email);
}

function formatRelativeTime(timestamp: string): string {
  try {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays}d ago`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)}w ago`;
    if (diffDays < 365) return `${Math.floor(diffDays / 30)}mo ago`;
    return `${Math.floor(diffDays / 365)}y ago`;
  } catch {
    return '';
  }
}
