/**
 * Schedule Meeting Modal - Manual meeting creation (G9 requirement)
 *
 * Full-featured meeting scheduler with attendee resolution.
 * Triggered by "Schedule Meeting" button in dashboard.
 *
 * Features:
 * - Date/time picker
 * - Duration selector
 * - Attendee input with entity resolution
 * - Google Meet link toggle
 * - Location field
 * - Description textarea
 * - Creates event via /api/calendar/event
 */

import React, { useState, useContext } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Calendar,
  Clock,
  Users,
  MapPin,
  Video,
  X,
  Plus,
  Send,
  AlertCircle,
  CheckCircle2,
  Trash2,
} from 'lucide-react';
import { cn } from '../../utils/cn';
import { ToastContext } from '../../App';
import { jwtAuth } from '../../services/auth/JWTAuthService';

interface ScheduleMeetingModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (eventId: string) => void;
  defaultDate?: Date;
  defaultAttendees?: string[];
}

export default function ScheduleMeetingModal({
  isOpen,
  onClose,
  onSuccess,
  defaultDate,
  defaultAttendees = [],
}: ScheduleMeetingModalProps) {
  const toast = useContext(ToastContext);

  // Form state
  const [title, setTitle] = useState('');
  const [startDate, setStartDate] = useState(
    defaultDate || getDefaultStartTime()
  );
  const [durationMinutes, setDurationMinutes] = useState(60);
  const [attendees, setAttendees] = useState<string[]>(defaultAttendees);
  const [newAttendee, setNewAttendee] = useState('');
  const [location, setLocation] = useState('');
  const [addMeetLink, setAddMeetLink] = useState(true);
  const [description, setDescription] = useState('');

  // UI state
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleAddAttendee = () => {
    const email = newAttendee.trim();
    if (!email) return;

    // Basic email validation
    if (!isValidEmail(email)) {
      toast?.error('Invalid Email', 'Please enter a valid email address');
      return;
    }

    // Check for duplicates
    if (attendees.includes(email)) {
      toast?.error('Duplicate Attendee', 'This attendee is already added');
      return;
    }

    setAttendees([...attendees, email]);
    setNewAttendee('');
  };

  const handleRemoveAttendee = (email: string) => {
    setAttendees(attendees.filter((a) => a !== email));
  };

  const handleSubmit = async () => {
    // Validation
    if (!title.trim()) {
      toast?.error('Missing Title', 'Please enter a meeting title');
      return;
    }

    if (!startDate) {
      toast?.error('Missing Date', 'Please select a date and time');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      const authHeader = jwtAuth.getAuthHeader();
      if (!authHeader) {
        throw new Error('Not authenticated');
      }

      // Calculate end time
      const start = new Date(startDate);
      const end = new Date(start.getTime() + durationMinutes * 60 * 1000);

      // Prepare request payload
      const payload = {
        title: title.trim(),
        start: start.toISOString(),
        end: end.toISOString(),
        attendees: attendees,
        description: description.trim() || undefined,
        add_meet_link: addMeetLink,
        location: location.trim() || undefined,
      };

      // Create calendar event
      const response = await fetch('http://localhost:5002/api/calendar/event', {
        method: 'POST',
        headers: {
          'Authorization': authHeader,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.error || 'Failed to create event');
      }

      const data = await response.json();

      // Show success
      toast?.success(
        'Meeting Scheduled!',
        `${title} has been added to your calendar`
      );

      // Call success callback with event ID
      if (onSuccess && data.event_id) {
        onSuccess(data.event_id);
      }

      // Close modal and reset form
      onClose();
      resetForm();
    } catch (err) {
      console.error('[ScheduleMeetingModal] Error creating event:', err);
      const errorMessage =
        err instanceof Error ? err.message : 'Could not create meeting';
      setError(errorMessage);
      toast?.error('Scheduling Failed', errorMessage);
    } finally {
      setIsSubmitting(false);
    }
  };

  const resetForm = () => {
    setTitle('');
    setStartDate(getDefaultStartTime());
    setDurationMinutes(60);
    setAttendees([]);
    setNewAttendee('');
    setLocation('');
    setAddMeetLink(true);
    setDescription('');
    setError(null);
  };

  const handleClose = () => {
    onClose();
    resetForm();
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
          onClick={handleClose}
        />

        {/* Modal */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          transition={{ type: 'spring', stiffness: 300, damping: 30 }}
          className="relative bg-white dark:bg-gray-900 rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-hidden border border-gray-200 dark:border-gray-700"
        >
          {/* Header */}
          <div className="sticky top-0 bg-gradient-to-r from-indigo-600 to-purple-600 p-6 text-white">
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-2">
                  <Calendar className="w-6 h-6" />
                  <h2 className="text-xl font-bold">Schedule Meeting</h2>
                </div>
                <p className="text-indigo-100 text-sm">
                  Create a new calendar event
                </p>
              </div>
              <button
                onClick={handleClose}
                disabled={isSubmitting}
                className="p-2 rounded-lg hover:bg-white/20 transition-colors disabled:opacity-50"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* Content */}
          <div className="p-6 overflow-y-auto max-h-[calc(90vh-200px)]">
            <div className="space-y-5">
              {/* Title */}
              <div className="space-y-2">
                <label className="text-sm font-semibold text-gray-700 dark:text-gray-300">
                  Meeting Title *
                </label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Team Standup, 1-on-1 with Sarah, etc."
                  className="w-full px-4 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all"
                  disabled={isSubmitting}
                  autoFocus
                />
              </div>

              {/* Date & Time */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                    <Calendar className="w-4 h-4" />
                    Date & Time *
                  </label>
                  <input
                    type="datetime-local"
                    value={formatDateTimeLocal(startDate)}
                    onChange={(e) => setStartDate(new Date(e.target.value))}
                    className="w-full px-3 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white text-sm focus:ring-2 focus:ring-indigo-500"
                    disabled={isSubmitting}
                  />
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
                    disabled={isSubmitting}
                  >
                    <option value={15}>15 minutes</option>
                    <option value={30}>30 minutes</option>
                    <option value={45}>45 minutes</option>
                    <option value={60}>1 hour</option>
                    <option value={90}>1.5 hours</option>
                    <option value={120}>2 hours</option>
                  </select>
                </div>
              </div>

              {/* Attendees */}
              <div className="space-y-2">
                <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                  <Users className="w-4 h-4" />
                  Attendees ({attendees.length})
                </label>

                {/* Attendee input */}
                <div className="flex gap-2">
                  <input
                    type="email"
                    value={newAttendee}
                    onChange={(e) => setNewAttendee(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        handleAddAttendee();
                      }
                    }}
                    placeholder="email@example.com"
                    className="flex-1 px-4 py-2 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 text-sm focus:ring-2 focus:ring-indigo-500"
                    disabled={isSubmitting}
                  />
                  <button
                    onClick={handleAddAttendee}
                    disabled={isSubmitting || !newAttendee.trim()}
                    className="px-4 py-2 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:bg-gray-300 dark:disabled:bg-gray-700 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
                  >
                    <Plus className="w-4 h-4" />
                    Add
                  </button>
                </div>

                {/* Attendee list */}
                {attendees.length > 0 && (
                  <div className="space-y-2 mt-3">
                    {attendees.map((email, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between p-3 rounded-xl bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700"
                      >
                        <span className="text-sm text-gray-900 dark:text-white">
                          {email}
                        </span>
                        <button
                          onClick={() => handleRemoveAttendee(email)}
                          disabled={isSubmitting}
                          className="text-red-600 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 disabled:opacity-50"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Location */}
              <div className="space-y-2">
                <label className="text-sm font-semibold text-gray-700 dark:text-gray-300 flex items-center gap-2">
                  <MapPin className="w-4 h-4" />
                  Location (optional)
                </label>
                <input
                  type="text"
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="Conference Room A, Zoom link, etc."
                  className="w-full px-4 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 text-sm focus:ring-2 focus:ring-indigo-500"
                  disabled={isSubmitting}
                />
              </div>

              {/* Google Meet Toggle */}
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
                    disabled={isSubmitting}
                    className="sr-only peer"
                  />
                  <div className="w-11 h-6 bg-gray-300 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 dark:peer-focus:ring-blue-800 rounded-full peer dark:bg-gray-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-gray-600 peer-checked:bg-blue-600"></div>
                </label>
              </div>

              {/* Description */}
              <div className="space-y-2">
                <label className="text-sm font-semibold text-gray-700 dark:text-gray-300">
                  Description (optional)
                </label>
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Add agenda, notes, or other details..."
                  rows={3}
                  className="w-full px-4 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 text-sm focus:ring-2 focus:ring-indigo-500 resize-none"
                  disabled={isSubmitting}
                />
              </div>

              {/* Error message */}
              {error && (
                <div className="flex items-center gap-2 p-4 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800">
                  <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0" />
                  <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
                </div>
              )}
            </div>
          </div>

          {/* Footer */}
          <div className="sticky bottom-0 bg-white dark:bg-gray-900 border-t border-gray-200 dark:border-gray-700 p-6 flex gap-3">
            <button
              onClick={handleClose}
              disabled={isSubmitting}
              className="flex-1 px-4 py-3 rounded-xl border-2 border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 font-semibold hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Cancel
            </button>
            <button
              onClick={handleSubmit}
              disabled={isSubmitting || !title.trim()}
              className={cn(
                'flex-1 px-4 py-3 rounded-xl font-semibold transition-all shadow-md hover:shadow-lg flex items-center justify-center gap-2',
                !isSubmitting && title.trim()
                  ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white hover:from-indigo-700 hover:to-purple-700'
                  : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'
              )}
            >
              {isSubmitting ? (
                <>
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                  >
                    <Clock className="w-5 h-5" />
                  </motion.div>
                  Creating...
                </>
              ) : (
                <>
                  <Send className="w-5 h-5" />
                  Schedule Meeting
                </>
              )}
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}

// Helper functions

function getDefaultStartTime(): Date {
  const now = new Date();
  // Round up to next hour
  now.setHours(now.getHours() + 1);
  now.setMinutes(0);
  now.setSeconds(0);
  now.setMilliseconds(0);
  return now;
}

function formatDateTimeLocal(date: Date): string {
  // Format: YYYY-MM-DDTHH:MM (required for datetime-local input)
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');
  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

function isValidEmail(email: string): boolean {
  const emailRegex = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
  return emailRegex.test(email);
}
