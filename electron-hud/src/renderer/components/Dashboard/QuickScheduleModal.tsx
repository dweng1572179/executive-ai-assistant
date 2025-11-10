/**
 * Quick Schedule Modal - Zero-prompt meeting scheduling (G6 requirement)
 *
 * Parses natural language scheduling requests and shows confirmation UI.
 *
 * Example inputs:
 * - "Set up with Ben tomorrow afternoon"
 * - "Meeting with Sarah next Tuesday at 2pm"
 * - "Coffee chat with John on Friday"
 *
 * Flow:
 * 1. Backend parses natural language
 * 2. Resolves attendees via entity resolution
 * 3. Shows this modal with parsed details
 * 4. User confirms or edits
 * 5. Creates calendar event
 */

import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Calendar,
  Clock,
  Users,
  MapPin,
  Video,
  X,
  CheckCircle2,
  Edit2,
  AlertCircle,
} from 'lucide-react';
import { cn } from '../../utils/cn';

interface QuickScheduleModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (scheduleDetails: ScheduleDetails) => void;
  originalText: string;
  parsedSchedule: {
    title?: string;
    start: string;
    end?: string;
    attendees: string[];
    duration_minutes?: number;
    confidence: number;
  };
}

interface ScheduleDetails {
  title: string;
  start: string;
  end: string;
  attendees: string[];
  description?: string;
  add_meet_link: boolean;
}

export default function QuickScheduleModal({
  isOpen,
  onClose,
  onConfirm,
  originalText,
  parsedSchedule,
}: QuickScheduleModalProps) {
  const [title, setTitle] = useState(parsedSchedule.title || 'Meeting');
  const [startTime, setStartTime] = useState(parsedSchedule.start);
  const [durationMinutes, setDurationMinutes] = useState(
    parsedSchedule.duration_minutes || 60
  );
  const [attendees, setAttendees] = useState<string[]>(parsedSchedule.attendees || []);
  const [addMeetLink, setAddMeetLink] = useState(true);
  const [isEditing, setIsEditing] = useState(false);

  const handleConfirm = () => {
    // Calculate end time
    const start = new Date(startTime);
    const end = new Date(start.getTime() + durationMinutes * 60 * 1000);

    const details: ScheduleDetails = {
      title,
      start: start.toISOString(),
      end: end.toISOString(),
      attendees,
      description: `Created from: "${originalText}"`,
      add_meet_link: addMeetLink,
    };

    onConfirm(details);
    onClose();
  };

  const formatDateTime = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
        hour12: true,
      });
    } catch {
      return isoString;
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 0.9) return 'text-green-600 dark:text-green-400';
    if (confidence >= 0.7) return 'text-blue-600 dark:text-blue-400';
    return 'text-amber-600 dark:text-amber-400';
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
          className="relative bg-white dark:bg-gray-900 rounded-2xl shadow-2xl max-w-lg w-full max-h-[85vh] overflow-hidden border border-gray-200 dark:border-gray-700"
        >
          {/* Header */}
          <div className="sticky top-0 bg-gradient-to-r from-indigo-600 to-purple-600 p-6 text-white">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <Calendar className="w-6 h-6" />
                  <h2 className="text-xl font-bold">Quick Schedule</h2>
                </div>
                <p className="text-indigo-100 text-sm">
                  Parsed from: <span className="italic">"{originalText}"</span>
                </p>
                <div className="mt-2 flex items-center gap-2">
                  <span className={cn('text-xs font-semibold px-2 py-1 rounded-full bg-white/20', getConfidenceColor(parsedSchedule.confidence))}>
                    {Math.round(parsedSchedule.confidence * 100)}% confidence
                  </span>
                  {parsedSchedule.confidence < 0.8 && (
                    <span className="text-xs text-amber-200 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" />
                      Please verify details
                    </span>
                  )}
                </div>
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
          <div className="p-6 overflow-y-auto max-h-[calc(85vh-180px)]">
            <div className="space-y-4">
              {/* Title */}
              <div className="space-y-2">
                <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                  <Edit2 className="w-4 h-4" />
                  Meeting Title
                </label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all"
                  placeholder="Meeting title..."
                />
              </div>

              {/* Date & Time */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                    <Calendar className="w-4 h-4" />
                    When
                  </label>
                  {isEditing ? (
                    <input
                      type="datetime-local"
                      value={startTime.slice(0, 16)}
                      onChange={(e) => setStartTime(new Date(e.target.value).toISOString())}
                      className="w-full px-3 py-2 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm focus:ring-2 focus:ring-indigo-500"
                    />
                  ) : (
                    <div className="p-3 rounded-xl bg-indigo-50 dark:bg-indigo-900/20 border border-indigo-200 dark:border-indigo-800">
                      <p className="text-sm font-medium text-indigo-900 dark:text-indigo-200">
                        {formatDateTime(startTime)}
                      </p>
                    </div>
                  )}
                </div>

                <div className="space-y-2">
                  <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                    <Clock className="w-4 h-4" />
                    Duration
                  </label>
                  <select
                    value={durationMinutes}
                    onChange={(e) => setDurationMinutes(Number(e.target.value))}
                    className="w-full px-3 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-indigo-500 text-sm"
                  >
                    <option value={15}>15 min</option>
                    <option value={30}>30 min</option>
                    <option value={45}>45 min</option>
                    <option value={60}>1 hour</option>
                    <option value={90}>1.5 hours</option>
                    <option value={120}>2 hours</option>
                  </select>
                </div>
              </div>

              {/* Attendees */}
              {attendees.length > 0 && (
                <div className="space-y-2">
                  <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                    <Users className="w-4 h-4" />
                    Attendees ({attendees.length})
                  </label>
                  <div className="space-y-2">
                    {attendees.map((email, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between p-3 rounded-xl bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700"
                      >
                        <span className="text-sm text-gray-900 dark:text-white">{email}</span>
                        <button
                          onClick={() => setAttendees(attendees.filter((_, i) => i !== idx))}
                          className="text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 text-xs font-medium"
                        >
                          Remove
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Google Meet Link */}
              <div className="flex items-center justify-between p-4 rounded-xl bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-900/40">
                    <Video className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-blue-900 dark:text-blue-200">
                      Add Google Meet link
                    </p>
                    <p className="text-xs text-blue-700 dark:text-blue-300">
                      Automatically create video conference
                    </p>
                  </div>
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    checked={addMeetLink}
                    onChange={(e) => setAddMeetLink(e.target.checked)}
                    className="sr-only peer"
                  />
                  <div className="w-11 h-6 bg-gray-300 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
                </label>
              </div>

              {/* Edit Mode Toggle */}
              {!isEditing && (
                <button
                  onClick={() => setIsEditing(true)}
                  className="w-full px-4 py-2 rounded-xl border-2 border-dashed border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 hover:border-indigo-500 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors text-sm font-medium flex items-center justify-center gap-2"
                >
                  <Edit2 className="w-4 h-4" />
                  Edit date & time
                </button>
              )}
            </div>
          </div>

          {/* Footer */}
          <div className="sticky bottom-0 bg-white dark:bg-gray-900 border-t border-gray-200 dark:border-gray-700 p-6 flex gap-3">
            <button
              onClick={onClose}
              className="flex-1 px-4 py-3 rounded-xl border-2 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 font-semibold hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleConfirm}
              disabled={!title || !startTime}
              className={cn(
                'flex-1 px-4 py-3 rounded-xl font-semibold transition-all shadow-md hover:shadow-lg flex items-center justify-center gap-2',
                title && startTime
                  ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white hover:from-indigo-700 hover:to-purple-700'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
              )}
            >
              <CheckCircle2 className="w-5 h-5" />
              Create Meeting
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
