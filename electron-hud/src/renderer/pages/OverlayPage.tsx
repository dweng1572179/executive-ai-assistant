import React, { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Mail, Reply, Archive, Clock, X, Bell, BellOff, Settings } from 'lucide-react';
import { cn } from '../utils/cn';
import type { Email } from '../services/types';
import SnoozeMenu from '../components/Snooze/SnoozeMenu';
import { SnoozeService } from '../services/SnoozeService';
import { DNDService, type DNDMode } from '../services/DoNotDisturbService';
import { jwtAuth } from '../services/auth/JWTAuthService';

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

interface OverlayPageProps {}

interface NotificationAction {
  icon: typeof Reply;
  label: string;
  onClick: () => void;
  variant?: 'primary' | 'secondary' | 'danger';
}

interface EmailNotification extends Email {
  actions?: NotificationAction[];
}

export default function OverlayPage({}: OverlayPageProps) {
  const [notifications, setNotifications] = useState<EmailNotification[]>([]);
  const [dismissedIds, setDismissedIds] = useState<Set<string>>(new Set());
  const [isExpanded, setIsExpanded] = useState(false);
  const [snoozeMenuOpen, setSnoozeMenuOpen] = useState(false);
  const [emailToSnooze, setEmailToSnooze] = useState<EmailNotification | null>(null);
  const [showDNDMenu, setShowDNDMenu] = useState(false);
  const [dndStatus, setDndStatus] = useState(DNDService.getDNDStatus());

  // Fetch urgent emails directly from backend
  const fetchUrgentEmails = useCallback(async () => {
    // Skip if not authenticated
    if (!jwtAuth.isAuthenticated()) {
      console.log('[OverlayPage] Skipping email fetch - not authenticated');
      return;
    }

    try {
      const response = await fetch('http://localhost:5002/api/emails?max_results=50', {
        headers: getAuthHeaders(),
      });

      // Handle 401/403 gracefully (OAuth not configured)
      if (response.status === 401 || response.status === 403) {
        console.log('[OverlayPage] Authentication required - OAuth not configured');
        return;
      }

      if (!response.ok) throw new Error('Failed to fetch emails');

      const data = await response.json();
      const emails = data.emails || [];

      // Filter for URGENT emails that require response AND are not snoozed
      const urgentEmails = emails.filter((email: any) => {
        const classification = email.classification;
        const isUrgent =
          classification?.requires_response === true &&
          (classification?.urgency === 'urgent' || classification?.urgency === 'high');

        // Exclude snoozed emails
        const isSnoozed = SnoozeService.isEmailSnoozed(email.id);

        return isUrgent && !isSnoozed;
      });

      // Convert to frontend format
      const converted = urgentEmails.map((email: any) => ({
        id: email.id,
        threadId: email.thread_id || undefined,
        from: email.from_email || 'Unknown Sender',
        to: email.to_email || '',
        subject: email.subject || '(No Subject)',
        body: email.body || '',
        snippet: email.snippet || '',
        timestamp: email.received_at ? new Date(email.received_at) : new Date(),
        labels: email.labels || [],
        classification: email.classification,
        unread: email.labels?.includes('UNREAD') || false,
      }));

      console.log('[OverlayPage] Fetched urgent emails:', converted.length);

      // Filter out dismissed AND snoozed emails
      let active = converted.filter((e: Email) => !dismissedIds.has(e.id));

      // Apply DND filtering (RULE-BASED, NO AI)
      const dnd = DNDService.getDNDStatus();
      if (dnd.isActive) {
        active = active.filter((e: Email) => {
          const urgency = e.classification?.urgency;
          return DNDService.shouldShowNotification(urgency as any);
        });
      }

      setNotifications(active);
      setDndStatus(dnd); // Update DND status for UI
    } catch (err) {
      console.error('[OverlayPage] Error fetching urgent emails:', err);
    }
  }, [dismissedIds]);

  // Initial fetch and polling
  useEffect(() => {
    fetchUrgentEmails();

    // Poll every 30 seconds for new urgent emails
    const interval = setInterval(fetchUrgentEmails, 30000);

    // Clean up expired snoozes every minute
    const snoozeCleanup = setInterval(() => {
      SnoozeService.cleanupExpiredSnoozes();
      // Re-fetch to show emails that just "woke up"
      fetchUrgentEmails();
    }, 60000);

    return () => {
      clearInterval(interval);
      clearInterval(snoozeCleanup);
    };
  }, [fetchUrgentEmails]);

  const handleDismiss = (emailId: string) => {
    setDismissedIds(prev => new Set(prev).add(emailId));

    // Auto-hide overlay if no notifications left
    const remainingNotifications = notifications.filter(n => !dismissedIds.has(n.id) && n.id !== emailId);
    if (remainingNotifications.length === 0) {
      window.electronAPI?.hideOverlay();
    }
  };

  const handleReply = async (email: EmailNotification) => {
    console.log('[OverlayPage] Reply to:', email.subject);
    // TODO: Open reply modal in overlay itself (not dashboard)
    handleDismiss(email.id);
  };

  const handleArchive = async (email: EmailNotification) => {
    console.log('[OverlayPage] Archive:', email.subject);
    try {
      const response = await fetch(`http://localhost:5002/api/email/${email.id}/archive`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });
      if (response.ok) {
        handleDismiss(email.id);
      }
    } catch (err) {
      console.error('[OverlayPage] Archive error:', err);
    }
  };

  const handleSnoozeClick = (email: EmailNotification) => {
    setEmailToSnooze(email);
    setSnoozeMenuOpen(true);
  };

  const handleSnooze = (durationMs: number, label: string) => {
    if (emailToSnooze) {
      SnoozeService.snoozeEmail(emailToSnooze.id, durationMs, label);
      handleDismiss(emailToSnooze.id);
      setSnoozeMenuOpen(false);
      setEmailToSnooze(null);

      console.log(`[OverlayPage] Snoozed "${emailToSnooze.subject}" for ${label}`);
    }
  };

  const handleSnoozeCancel = () => {
    setSnoozeMenuOpen(false);
    setEmailToSnooze(null);
  };

  // Removed handleOpenInApp - no dashboard redirects allowed

  const activeNotifications = notifications.filter(n => !dismissedIds.has(n.id));

  // Always show DND indicator, even with no notifications
  const showDNDIndicator = dndStatus.isActive && activeNotifications.length === 0;

  // Show only the first (most urgent) notification
  const primaryNotification = activeNotifications[0];
  const remainingCount = activeNotifications.length - 1;

  // Don't render if no notifications AND not in DND mode
  if (activeNotifications.length === 0 && !showDNDIndicator) {
    return null;
  }

  return (
    <div className="fixed inset-0 pointer-events-none">
      <div
        className="absolute top-5 right-5 pointer-events-auto"
        onMouseEnter={() => setIsExpanded(true)}
        onMouseLeave={() => setIsExpanded(false)}
      >
        {/* Collapsed state - TINY pill badge */}
        {!isExpanded && (
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            className="cursor-pointer flex items-center gap-2"
          >
            {/* DND Indicator */}
            {dndStatus.isActive && (
              <div
                className="px-2 py-1 bg-purple-500 rounded-full shadow-lg hover:shadow-xl transition-shadow cursor-pointer"
                onClick={() => setShowDNDMenu(true)}
                title={dndStatus.reason}
              >
                <BellOff className="text-white" size={14} />
              </div>
            )}

            {/* Notification Badge */}
            {activeNotifications.length > 0 && (
              <div className="flex items-center gap-2 px-3 py-2 bg-red-500 rounded-full shadow-lg hover:shadow-xl transition-shadow">
                <Mail className="text-white" size={16} />
                <span className="text-white text-sm font-semibold">{activeNotifications.length}</span>
              </div>
            )}
          </motion.div>
        )}

        {/* Expanded view - shows all notifications + DND control */}
        <AnimatePresence>
          {isExpanded && (
            <motion.div
              initial={{ opacity: 0, x: 100, scale: 0.9 }}
              animate={{ opacity: 1, x: 0, scale: 1 }}
              exit={{ opacity: 0, x: 100, scale: 0.9 }}
              transition={{ duration: 0.2 }}
              className="w-96 space-y-2 max-h-[700px] overflow-y-auto"
            >
              {/* DND Status Card */}
              {dndStatus.isActive && (
                <motion.div
                  initial={{ opacity: 0, x: 50 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="bg-purple-500 text-white rounded-xl p-3 shadow-lg"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <BellOff size={16} />
                      <div>
                        <p className="text-xs font-semibold">Do Not Disturb</p>
                        <p className="text-xs opacity-90">{dndStatus.reason}</p>
                      </div>
                    </div>
                    <button
                      onClick={() => setShowDNDMenu(true)}
                      className="p-1 hover:bg-white/20 rounded transition-colors"
                    >
                      <Settings size={14} />
                    </button>
                  </div>
                </motion.div>
              )}
              {/* Primary notification - full card */}
              <NotificationCard
                notification={primaryNotification}
                onDismiss={() => handleDismiss(primaryNotification.id)}
                onReply={() => handleReply(primaryNotification)}
                onArchive={() => handleArchive(primaryNotification)}
                onSnooze={() => handleSnoozeClick(primaryNotification)}
              />

              {/* Remaining notifications - compact cards */}
              {activeNotifications.slice(1).map((notification, index) => (
                <motion.div
                  key={notification.id}
                  initial={{ opacity: 0, x: 50 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: index * 0.05 }}
                >
                  <CompactNotificationCard
                    notification={notification}
                    onDismiss={() => handleDismiss(notification.id)}
                    onReply={() => handleReply(notification)}
                    onArchive={() => handleArchive(notification)}
                  />
                </motion.div>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Snooze Menu */}
      <SnoozeMenu
        isOpen={snoozeMenuOpen}
        onSnooze={handleSnooze}
        onCancel={handleSnoozeCancel}
      />

      {/* DND Settings Menu */}
      <DNDSettingsMenu
        isOpen={showDNDMenu}
        onClose={() => setShowDNDMenu(false)}
        onSettingsChange={() => setDndStatus(DNDService.getDNDStatus())}
      />
    </div>
  );
}

// DND Settings Menu Component
interface DNDSettingsMenuProps {
  isOpen: boolean;
  onClose: () => void;
  onSettingsChange: () => void;
}

function DNDSettingsMenu({ isOpen, onClose, onSettingsChange }: DNDSettingsMenuProps) {
  const modes: DNDMode[] = ['off', 'work-hours', 'focus-mode', 'full'];

  const handleModeChange = (mode: DNDMode) => {
    DNDService.setMode(mode);
    onSettingsChange();
    onClose();
  };

  const handleQuickDND = (minutes: number) => {
    DNDService.setManualDND(minutes);
    onSettingsChange();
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
            className="fixed inset-0 bg-black/20 z-40"
            onClick={onClose}
          />

          {/* Menu */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: -10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: -10 }}
            transition={{ duration: 0.15 }}
            className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-50"
          >
            <div className="bg-white rounded-2xl shadow-2xl border border-gray-200 p-4 w-80">
              {/* Header */}
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <BellOff size={20} className="text-purple-600" />
                  Do Not Disturb
                </h3>
                <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
                  <X size={18} />
                </button>
              </div>

              {/* Quick DND */}
              <div className="mb-4">
                <p className="text-xs text-gray-600 mb-2">Quick DND</p>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleQuickDND(30)}
                    className="flex-1 px-3 py-2 text-xs bg-purple-100 hover:bg-purple-200 text-purple-700 rounded-lg transition-colors"
                  >
                    30 min
                  </button>
                  <button
                    onClick={() => handleQuickDND(60)}
                    className="flex-1 px-3 py-2 text-xs bg-purple-100 hover:bg-purple-200 text-purple-700 rounded-lg transition-colors"
                  >
                    1 hour
                  </button>
                  <button
                    onClick={() => handleQuickDND(120)}
                    className="flex-1 px-3 py-2 text-xs bg-purple-100 hover:bg-purple-200 text-purple-700 rounded-lg transition-colors"
                  >
                    2 hours
                  </button>
                </div>
              </div>

              {/* Modes */}
              <div>
                <p className="text-xs text-gray-600 mb-2">DND Mode</p>
                <div className="space-y-1">
                  {modes.map((mode) => (
                    <button
                      key={mode}
                      onClick={() => handleModeChange(mode)}
                      className={cn(
                        'w-full px-3 py-2 text-left text-sm rounded-lg transition-colors',
                        DNDService.getSettings().mode === mode
                          ? 'bg-purple-600 text-white'
                          : 'bg-gray-100 hover:bg-gray-200 text-gray-700'
                      )}
                    >
                      {DNDService.getModeLabel(mode)}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

interface NotificationCardProps {
  notification: EmailNotification;
  onDismiss: () => void;
  onReply: () => void;
  onArchive: () => void;
  onSnooze: () => void;
}

function NotificationCard({
  notification,
  onDismiss,
  onReply,
  onArchive,
  onSnooze,
}: NotificationCardProps) {
  const [isHovered, setIsHovered] = useState(false);

  // Determine urgency color
  const urgencyColor = notification.classification?.urgency === 'urgent'
    ? 'border-red-500'
    : notification.classification?.urgency === 'high'
    ? 'border-orange-500'
    : 'border-blue-500';

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      className={cn(
        'bg-white/95 backdrop-blur-xl rounded-2xl shadow-2xl border-l-4',
        'overflow-hidden transition-all duration-200',
        urgencyColor
      )}
    >
      {/* Header */}
      <div className="p-4 pb-3">
        <div className="flex items-start justify-between gap-3 mb-2">
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <Mail className="text-blue-600 flex-shrink-0" size={18} />
            <div className="flex-1 min-w-0">
              <h4 className="font-semibold text-gray-900 text-sm truncate">
                {notification.from}
              </h4>
              <p className="text-xs text-gray-600 truncate">
                {notification.subject}
              </p>
            </div>
          </div>

          {/* Dismiss button */}
          <button
            onClick={onDismiss}
            className="flex-shrink-0 p-1 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X size={16} className="text-gray-500" />
          </button>
        </div>

        {/* Preview */}
        <p className="text-xs text-gray-600 line-clamp-2 ml-7">
          {notification.snippet || notification.body}
        </p>

        {/* Classification */}
        {notification.classification?.rationale && (
          <div className="mt-2 ml-7 px-2 py-1 bg-blue-50 rounded-lg">
            <p className="text-xs text-blue-700">
              {notification.classification.rationale}
            </p>
          </div>
        )}
      </div>

      {/* Quick Actions */}
      <AnimatePresence>
        {isHovered && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="border-t border-gray-100 bg-gray-50/50 overflow-hidden"
          >
            <div className="p-3 flex gap-2">
              <QuickActionButton
                icon={Reply}
                label="Reply"
                onClick={onReply}
                variant="primary"
              />
              <QuickActionButton
                icon={Archive}
                label="Archive"
                onClick={onArchive}
                variant="secondary"
              />
              <QuickActionButton
                icon={Clock}
                label="Snooze"
                onClick={onSnooze}
                variant="secondary"
              />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

interface QuickActionButtonProps {
  icon: typeof Reply;
  label: string;
  onClick: () => void;
  variant?: 'primary' | 'secondary' | 'danger';
}

function QuickActionButton({
  icon: Icon,
  label,
  onClick,
  variant = 'secondary',
}: QuickActionButtonProps) {
  return (
    <motion.button
      whileHover={{ scale: 1.05, y: -2 }}
      whileTap={{ scale: 0.95 }}
      onClick={onClick}
      className={cn(
        'flex-1 flex items-center justify-center gap-1.5 px-3 py-2',
        'rounded-lg text-xs font-medium transition-all',
        variant === 'primary' && 'bg-blue-600 hover:bg-blue-700 text-white shadow-sm',
        variant === 'secondary' && 'bg-white hover:bg-gray-100 text-gray-700 border border-gray-200',
        variant === 'danger' && 'bg-red-600 hover:bg-red-700 text-white shadow-sm'
      )}
    >
      <Icon size={14} />
      <span>{label}</span>
    </motion.button>
  );
}

// Compact notification card for the expanded list
interface CompactNotificationCardProps {
  notification: EmailNotification;
  onDismiss: () => void;
  onReply: () => void;
  onArchive: () => void;
}

function CompactNotificationCard({
  notification,
  onDismiss,
  onReply,
  onArchive,
}: CompactNotificationCardProps) {
  const urgencyColor = notification.classification?.urgency === 'urgent'
    ? 'border-red-500'
    : notification.classification?.urgency === 'high'
    ? 'border-orange-500'
    : 'border-blue-500';

  return (
    <motion.div
      whileHover={{ scale: 1.01 }}
      className={cn(
        'bg-white/90 backdrop-blur-lg rounded-xl shadow-lg border-l-3',
        'p-3 overflow-hidden cursor-pointer',
        urgencyColor
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <Mail className="text-blue-600 flex-shrink-0" size={14} />
            <h5 className="font-semibold text-gray-900 text-xs truncate">
              {notification.from}
            </h5>
          </div>
          <p className="text-xs text-gray-600 truncate pl-5">
            {notification.subject}
          </p>
        </div>

        {/* Quick actions */}
        <div className="flex items-center gap-1 flex-shrink-0">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onReply();
            }}
            className="p-1 hover:bg-blue-100 rounded transition-colors"
            title="Reply"
          >
            <Reply size={12} className="text-blue-600" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onArchive();
            }}
            className="p-1 hover:bg-gray-100 rounded transition-colors"
            title="Archive"
          >
            <Archive size={12} className="text-gray-600" />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDismiss();
            }}
            className="p-1 hover:bg-gray-100 rounded transition-colors"
            title="Dismiss"
          >
            <X size={12} className="text-gray-500" />
          </button>
        </div>
      </div>
    </motion.div>
  );
}
