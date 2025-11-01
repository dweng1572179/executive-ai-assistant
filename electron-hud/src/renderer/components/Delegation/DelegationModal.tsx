/**
 * Delegation Modal (NON-AI UI, AI only for optional draft)
 *
 * Allows executives to delegate emails to team members
 * AI is ONLY used if user clicks "Draft Delegation Message"
 */

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Users, X, Send, Sparkles } from 'lucide-react';
import { cn } from '../../utils/cn';
import type { Email } from '../../services/types';

interface DelegationModalProps {
  isOpen: boolean;
  onClose: () => void;
  emails: Email[];
  onDelegate: (delegate: DelegationData) => void;
}

export interface DelegationData {
  delegateTo: string;
  message: string;
  emailIds: string[];
  urgent: boolean;
}

// Common team members (NON-AI, simple list)
const TEAM_MEMBERS = [
  { id: 'assistant', name: 'Executive Assistant', email: 'assistant@company.com' },
  { id: 'chief-of-staff', name: 'Chief of Staff', email: 'cos@company.com' },
  { id: 'team-lead', name: 'Team Lead', email: 'lead@company.com' },
  { id: 'project-manager', name: 'Project Manager', email: 'pm@company.com' },
];

export default function DelegationModal({ isOpen, onClose, emails, onDelegate }: DelegationModalProps) {
  const [selectedMember, setSelectedMember] = useState(TEAM_MEMBERS[0]);
  const [message, setMessage] = useState('');
  const [urgent, setUrgent] = useState(false);
  const [isDraftingAI, setIsDraftingAI] = useState(false);

  const handleDraftWithAI = async () => {
    setIsDraftingAI(true);

    // Generate delegation message (ONLY AI CALL IN THIS FEATURE)
    const draftMessage = generateDelegationMessage(emails, selectedMember.name, urgent);

    setMessage(draftMessage);
    setIsDraftingAI(false);
  };

  const handleDelegate = () => {
    onDelegate({
      delegateTo: selectedMember.email,
      message: message || generateSimpleDelegationMessage(emails, selectedMember.name),
      emailIds: emails.map(e => e.id),
      urgent,
    });
    onClose();
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 z-50"
            onClick={onClose}
          />

          {/* Modal */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            transition={{ duration: 0.2 }}
            className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-50 w-[500px]"
          >
            <div className="bg-white dark:bg-gray-800 rounded-2xl shadow-2xl border border-gray-200 dark:border-gray-700 overflow-hidden">
              {/* Header */}
              <div className="bg-gradient-to-r from-blue-600 to-purple-600 p-4 text-white">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Users size={20} />
                    <h3 className="text-lg font-semibold">Delegate Emails</h3>
                  </div>
                  <button
                    onClick={onClose}
                    className="p-1 hover:bg-white/20 rounded transition-colors"
                  >
                    <X size={18} />
                  </button>
                </div>
                <p className="text-sm opacity-90 mt-1">
                  Delegating {emails.length} email{emails.length > 1 ? 's' : ''}
                </p>
              </div>

              {/* Content */}
              <div className="p-4 space-y-4">
                {/* Select Team Member */}
                <div>
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Delegate to
                  </label>
                  <select
                    value={selectedMember.id}
                    onChange={(e) => {
                      const member = TEAM_MEMBERS.find(m => m.id === e.target.value);
                      if (member) setSelectedMember(member);
                    }}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-blue-500 outline-none"
                  >
                    {TEAM_MEMBERS.map(member => (
                      <option key={member.id} value={member.id}>
                        {member.name} ({member.email})
                      </option>
                    ))}
                  </select>
                </div>

                {/* Message */}
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Delegation Message
                    </label>
                    <button
                      onClick={handleDraftWithAI}
                      disabled={isDraftingAI}
                      className="text-xs px-2 py-1 bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-300 rounded flex items-center gap-1 hover:bg-purple-200 dark:hover:bg-purple-900/50 transition-colors"
                    >
                      <Sparkles size={12} />
                      {isDraftingAI ? 'Drafting...' : 'Draft with AI'}
                    </button>
                  </div>
                  <textarea
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder={`Hi ${selectedMember.name}, please handle these emails for me...`}
                    rows={4}
                    className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:ring-2 focus:ring-blue-500 outline-none resize-none"
                  />
                </div>

                {/* Urgency Toggle */}
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="urgent-delegation"
                    checked={urgent}
                    onChange={(e) => setUrgent(e.target.checked)}
                    className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                  />
                  <label htmlFor="urgent-delegation" className="text-sm text-gray-700 dark:text-gray-300">
                    Mark as urgent
                  </label>
                </div>

                {/* Email List Preview */}
                <div className="border border-gray-200 dark:border-gray-700 rounded-lg p-3 max-h-40 overflow-y-auto">
                  <p className="text-xs text-gray-600 dark:text-gray-400 mb-2">Emails to delegate:</p>
                  {emails.slice(0, 5).map(email => (
                    <div key={email.id} className="text-xs text-gray-700 dark:text-gray-300 py-1 truncate">
                      • {email.subject || 'No subject'}
                    </div>
                  ))}
                  {emails.length > 5 && (
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                      ...and {emails.length - 5} more
                    </p>
                  )}
                </div>
              </div>

              {/* Actions */}
              <div className="p-4 bg-gray-50 dark:bg-gray-900/50 flex gap-2">
                <button
                  onClick={onClose}
                  className="flex-1 px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDelegate}
                  className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg flex items-center justify-center gap-2 transition-colors"
                >
                  <Send size={16} />
                  Delegate
                </button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

/**
 * Generate simple delegation message (NON-AI, template-based)
 */
function generateSimpleDelegationMessage(emails: Email[], memberName: string): string {
  const count = emails.length;
  const subjects = emails.slice(0, 3).map(e => e.subject).join(', ');

  return `Hi ${memberName},\n\nPlease handle these ${count} email${count > 1 ? 's' : ''} for me:\n\n${subjects}${count > 3 ? `, and ${count - 3} more` : ''}\n\nThanks!`;
}

/**
 * Generate AI delegation message (OPTIONAL - only if user clicks "Draft with AI")
 * This is the ONLY AI call in the delegation feature
 */
function generateDelegationMessage(emails: Email[], memberName: string, urgent: boolean): string {
  // For now, use smart template (could call OpenAI API here if needed)
  const count = emails.length;
  const topics = extractTopics(emails);

  let message = `Hi ${memberName},\n\n`;

  if (urgent) {
    message += `I need your help with these ${count} urgent email${count > 1 ? 's' : ''} as soon as possible.\n\n`;
  } else {
    message += `Could you please handle these ${count} email${count > 1 ? 's' : ''} for me?\n\n`;
  }

  message += `Topics: ${topics}\n\n`;

  emails.slice(0, 5).forEach((email, i) => {
    message += `${i + 1}. ${email.subject}\n`;
  });

  if (emails.length > 5) {
    message += `\n...and ${emails.length - 5} more emails.\n`;
  }

  message += `\nPlease keep me updated on any urgent matters.\n\nThanks!`;

  return message;
}

/**
 * Extract topics from emails (NON-AI, keyword extraction)
 */
function extractTopics(emails: Email[]): string {
  const keywords = new Set<string>();

  emails.forEach(email => {
    const text = `${email.subject} ${email.snippet || ''}`.toLowerCase();

    // Extract common topics (NON-AI)
    if (text.includes('budget') || text.includes('finance')) keywords.add('Budget');
    if (text.includes('meeting') || text.includes('schedule')) keywords.add('Meetings');
    if (text.includes('approval') || text.includes('approve')) keywords.add('Approvals');
    if (text.includes('report') || text.includes('status')) keywords.add('Reports');
    if (text.includes('customer') || text.includes('client')) keywords.add('Customer Relations');
    if (text.includes('project')) keywords.add('Projects');
    if (text.includes('urgent') || text.includes('asap')) keywords.add('Urgent Matters');
  });

  return Array.from(keywords).slice(0, 3).join(', ') || 'General correspondence';
}
