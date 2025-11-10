/**
 * Calendar Widget - Displays upcoming events with RSVP pills (G8 requirement)
 *
 * Shows next N calendar events with interactive RSVP status indicators.
 * Users can Accept/Decline/Tentative directly from the widget.
 *
 * Features:
 * - Fetches events from /api/calendar/events
 * - Shows RSVP status pills (color-coded)
 * - One-tap RSVP actions (Accept/Decline/Tentative)
 * - Real-time status updates
 * - Countdown to meeting start
 * - Google Meet/Calendar links
 */

import React, { useState, useEffect, useContext } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Calendar,
  Clock,
  MapPin,
  Video,
  Users,
  Check,
  X,
  AlertCircle,
  ExternalLink,
} from 'lucide-react';
import { cn } from '../../utils/cn';
import { ToastContext } from '../../App';
import { jwtAuth } from '../../services/auth/JWTAuthService';

interface CalendarEvent {
  id: string;
  title: string;
  start: string;
  end: string;
  location?: string;
  meet_link?: string;
  attendees?: string[];
  user_response_status?: 'accepted' | 'declined' | 'tentative' | 'needsAction';
  organizer?: string;
  description?: string;
}

interface CalendarWidgetProps {
  days?: number; // How many days ahead to fetch
  maxEvents?: number; // Max events to display
  autoRefresh?: boolean; // Auto-refresh interval
  refreshInterval?: number; // Refresh interval in ms (default: 60s)
}

export default function CalendarWidget({
  days = 3,
  maxEvents = 5,
  autoRefresh = true,
  refreshInterval = 60000, // 1 minute
}: CalendarWidgetProps) {
  const toast = useContext(ToastContext);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingRsvp, setUpdatingRsvp] = useState<string | null>(null);

  const fetchEvents = async () => {
    try {
      const authHeader = jwtAuth.getAuthHeader();
      if (!authHeader) {
        setError('Not authenticated');
        setIsLoading(false);
        return;
      }

      const response = await fetch(`http://localhost:5002/api/calendar/events?days=${days}`, {
        headers: {
          'Authorization': authHeader,
        },
      });

      if (!response.ok) {
        throw new Error('Failed to fetch calendar events');
      }

      const data = await response.json();
      const fetchedEvents = (data.events || []).slice(0, maxEvents);
      setEvents(fetchedEvents);
      setError(null);
    } catch (err) {
      console.error('[CalendarWidget] Error fetching events:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsLoading(false);
    }
  };

  const updateRsvp = async (eventId: string, response: 'accepted' | 'declined' | 'tentative') => {
    try {
      setUpdatingRsvp(eventId);

      const authHeader = jwtAuth.getAuthHeader();
      if (!authHeader) {
        throw new Error('Not authenticated');
      }

      const apiResponse = await fetch('http://localhost:5002/api/actions/confirm', {
        method: 'POST',
        headers: {
          'Authorization': authHeader,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          action_type: 'rsvp',
          payload: {
            event_id: eventId,
            response: response,
          },
        }),
      });

      if (!apiResponse.ok) {
        const errorData = await apiResponse.json().catch(() => ({}));
        throw new Error(errorData.error || 'Failed to update RSVP');
      }

      const result = await apiResponse.json();

      // Update local state immediately for instant UI feedback
      setEvents((prev) =>
        prev.map((event) =>
          event.id === eventId
            ? { ...event, user_response_status: response }
            : event
        )
      );

      // Show success toast
      const responseMessages = {
        accepted: '✅ Accepted',
        declined: '❌ Declined',
        tentative: '⏸️  Tentative',
      };
      toast?.success('RSVP Updated', responseMessages[response]);

      // Refresh events to get latest state from server
      setTimeout(() => fetchEvents(), 1000);
    } catch (err) {
      console.error('[CalendarWidget] RSVP error:', err);
      toast?.error('RSVP Failed', err instanceof Error ? err.message : 'Could not update RSVP');
    } finally {
      setUpdatingRsvp(null);
    }
  };

  useEffect(() => {
    fetchEvents();

    if (autoRefresh) {
      const interval = setInterval(fetchEvents, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [days, maxEvents, autoRefresh, refreshInterval]);

  if (isLoading) {
    return (
      <div className="p-4 text-center">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
          className="inline-block"
        >
          <Calendar className="w-6 h-6 text-primary-600 dark:text-primary-400" />
        </motion.div>
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">Loading events...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4">
        <div className="flex items-center gap-2 text-red-600 dark:text-red-400 mb-2">
          <AlertCircle className="w-5 h-5" />
          <span className="text-sm font-medium">Error loading calendar</span>
        </div>
        <p className="text-xs text-gray-600 dark:text-gray-400">{error}</p>
      </div>
    );
  }

  if (events.length === 0) {
    return (
      <div className="p-4 text-center">
        <Calendar className="w-8 h-8 mx-auto text-gray-400 dark:text-gray-600 mb-2" />
        <p className="text-sm text-gray-600 dark:text-gray-400">No upcoming events</p>
        <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">Next {days} days</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {events.map((event) => (
        <CalendarEventCard
          key={event.id}
          event={event}
          onUpdateRsvp={updateRsvp}
          isUpdating={updatingRsvp === event.id}
        />
      ))}
    </div>
  );
}

// Calendar Event Card with RSVP Pills
function CalendarEventCard({
  event,
  onUpdateRsvp,
  isUpdating,
}: {
  event: CalendarEvent;
  onUpdateRsvp: (eventId: string, response: 'accepted' | 'declined' | 'tentative') => void;
  isUpdating: boolean;
}) {
  const [showDetails, setShowDetails] = useState(false);

  const formatTime = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleTimeString('en-US', {
        hour: 'numeric',
        minute: '2-digit',
        hour12: true,
      });
    } catch {
      return isoString;
    }
  };

  const formatDate = (isoString: string) => {
    try {
      const date = new Date(isoString);
      const today = new Date();
      const tomorrow = new Date(today);
      tomorrow.setDate(tomorrow.getDate() + 1);

      // Check if today
      if (date.toDateString() === today.toDateString()) {
        return 'Today';
      }

      // Check if tomorrow
      if (date.toDateString() === tomorrow.toDateString()) {
        return 'Tomorrow';
      }

      // Otherwise show date
      return date.toLocaleDateString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
      });
    } catch {
      return isoString;
    }
  };

  const getTimeUntil = (startTime: string) => {
    try {
      const start = new Date(startTime);
      const now = new Date();
      const diffMs = start.getTime() - now.getTime();

      if (diffMs < 0) {
        return 'Now';
      }

      const diffMinutes = Math.floor(diffMs / 60000);
      if (diffMinutes < 60) {
        return `in ${diffMinutes}m`;
      }

      const diffHours = Math.floor(diffMinutes / 60);
      if (diffHours < 24) {
        return `in ${diffHours}h`;
      }

      const diffDays = Math.floor(diffHours / 24);
      return `in ${diffDays}d`;
    } catch {
      return '';
    }
  };

  const rsvpConfig = {
    accepted: {
      label: 'Accepted',
      icon: Check,
      color: 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 border-green-300 dark:border-green-700',
      hoverColor: 'hover:bg-green-200 dark:hover:bg-green-800/40',
    },
    declined: {
      label: 'Declined',
      icon: X,
      color: 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300 border-red-300 dark:border-red-700',
      hoverColor: 'hover:bg-red-200 dark:hover:bg-red-800/40',
    },
    tentative: {
      label: 'Maybe',
      icon: AlertCircle,
      color: 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300 border-yellow-300 dark:border-yellow-700',
      hoverColor: 'hover:bg-yellow-200 dark:hover:bg-yellow-800/40',
    },
    needsAction: {
      label: 'No Response',
      icon: Clock,
      color: 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 border-gray-300 dark:border-gray-600',
      hoverColor: 'hover:bg-gray-200 dark:hover:bg-gray-700',
    },
  };

  const currentStatus = event.user_response_status || 'needsAction';
  const statusConfig = rsvpConfig[currentStatus];

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-xl border border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 overflow-hidden hover:shadow-md transition-all"
    >
      {/* Main Event Info */}
      <div className="p-3">
        <div className="flex items-start justify-between mb-2">
          <div className="flex-1 min-w-0">
            <h4 className="text-sm font-semibold text-gray-900 dark:text-white truncate mb-1">
              {event.title}
            </h4>
            <div className="flex items-center gap-2 text-xs text-gray-600 dark:text-gray-400">
              <span className="font-medium">{formatDate(event.start)}</span>
              <span>•</span>
              <span>{formatTime(event.start)}</span>
              <span className="text-xs text-primary-600 dark:text-primary-400 font-medium">
                {getTimeUntil(event.start)}
              </span>
            </div>
          </div>

          {/* Quick Links */}
          <div className="flex gap-1 ml-2">
            {event.meet_link && (
              <button
                onClick={() => window.open(event.meet_link, '_blank')}
                className="p-1.5 rounded-lg bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 hover:bg-blue-200 dark:hover:bg-blue-800/40 transition-colors"
                title="Join Google Meet"
              >
                <Video className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* RSVP Status Pill + Actions */}
        <div className="flex items-center gap-2 mt-3">
          {/* Current Status Indicator */}
          <div
            className={cn(
              'px-2 py-1 rounded-lg text-xs font-medium border flex items-center gap-1',
              statusConfig.color
            )}
          >
            <statusConfig.icon className="w-3 h-3" />
            <span>{statusConfig.label}</span>
          </div>

          {/* RSVP Action Buttons (when needs action or changing) */}
          {(currentStatus === 'needsAction' || showDetails) && (
            <div className="flex gap-1">
              <button
                onClick={() => onUpdateRsvp(event.id, 'accepted')}
                disabled={isUpdating || currentStatus === 'accepted'}
                className={cn(
                  'px-2 py-1 rounded-lg text-xs font-medium transition-all flex items-center gap-1',
                  currentStatus === 'accepted'
                    ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 cursor-not-allowed'
                    : 'bg-green-600 text-white hover:bg-green-700 disabled:opacity-50'
                )}
              >
                <Check className="w-3 h-3" />
                Accept
              </button>

              <button
                onClick={() => onUpdateRsvp(event.id, 'tentative')}
                disabled={isUpdating || currentStatus === 'tentative'}
                className={cn(
                  'px-2 py-1 rounded-lg text-xs font-medium transition-all flex items-center gap-1',
                  currentStatus === 'tentative'
                    ? 'bg-yellow-100 dark:bg-yellow-900/30 text-yellow-700 dark:text-yellow-300 cursor-not-allowed'
                    : 'bg-yellow-600 text-white hover:bg-yellow-700 disabled:opacity-50'
                )}
              >
                <AlertCircle className="w-3 h-3" />
                Maybe
              </button>

              <button
                onClick={() => onUpdateRsvp(event.id, 'declined')}
                disabled={isUpdating || currentStatus === 'declined'}
                className={cn(
                  'px-2 py-1 rounded-lg text-xs font-medium transition-all flex items-center gap-1',
                  currentStatus === 'declined'
                    ? 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300 cursor-not-allowed'
                    : 'bg-red-600 text-white hover:bg-red-700 disabled:opacity-50'
                )}
              >
                <X className="w-3 h-3" />
                Decline
              </button>
            </div>
          )}

          {/* Change RSVP button (when already responded) */}
          {currentStatus !== 'needsAction' && !showDetails && (
            <button
              onClick={() => setShowDetails(!showDetails)}
              className="text-xs text-gray-600 dark:text-gray-400 hover:text-primary-600 dark:hover:text-primary-400 font-medium"
            >
              Change
            </button>
          )}
        </div>

        {/* Optional Details (attendees, location) */}
        {event.attendees && event.attendees.length > 0 && (
          <div className="mt-2 flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400">
            <Users className="w-3 h-3" />
            <span>{event.attendees.length} attendees</span>
          </div>
        )}

        {event.location && (
          <div className="mt-1 flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400 truncate">
            <MapPin className="w-3 h-3 flex-shrink-0" />
            <span className="truncate">{event.location}</span>
          </div>
        )}
      </div>

      {/* Updating Indicator */}
      {isUpdating && (
        <div className="px-3 pb-2">
          <div className="h-1 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
            <motion.div
              animate={{ x: ['0%', '100%'] }}
              transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
              className="h-full w-1/3 bg-primary-600"
            />
          </div>
        </div>
      )}
    </motion.div>
  );
}
