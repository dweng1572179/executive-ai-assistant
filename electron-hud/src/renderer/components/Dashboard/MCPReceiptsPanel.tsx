/**
 * MCP Receipts Panel - Shows recent MCP operations (G6 requirement)
 *
 * Displays inline receipts for:
 * - Gmail operations (draft.insert)
 * - Calendar operations (events.create, events.rsvp)
 * - Other MCP tool calls
 *
 * Features:
 * - Real-time updates
 * - Relative timestamps ("2m ago")
 * - Truncated IDs for privacy
 * - Status indicators (success/error)
 */

import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Mail,
  Calendar,
  CheckCircle2,
  XCircle,
  Clock,
  Users,
} from 'lucide-react';
import { cn } from '../../utils/cn';
import { jwtAuth } from '../../services/auth/JWTAuthService';

interface MCPReceipt {
  tool: string;
  timestamp: string;
  status: string;
  id?: string;
  title?: string;
  when?: string;
  attendees_count?: number;
  time_ago: string;
  error?: string;
}

interface MCPReceiptsPanelProps {
  limit?: number;
  autoRefresh?: boolean;
  refreshInterval?: number; // ms
}

export default function MCPReceiptsPanel({
  limit = 5,
  autoRefresh = true,
  refreshInterval = 10000, // 10 seconds
}: MCPReceiptsPanelProps) {
  const [receipts, setReceipts] = useState<MCPReceipt[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchReceipts = async () => {
    try {
      const authHeader = jwtAuth.getAuthHeader();
      if (!authHeader) {
        setError('Not authenticated');
        return;
      }

      const response = await fetch(`http://localhost:5002/api/mcp-receipts?limit=${limit}`, {
        headers: {
          'Authorization': authHeader,
        },
      });

      if (!response.ok) {
        throw new Error('Failed to fetch receipts');
      }

      const data = await response.json();
      setReceipts(data.receipts || []);
      setError(null);
    } catch (err) {
      console.error('[MCPReceiptsPanel] Error fetching receipts:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchReceipts();

    if (autoRefresh) {
      const interval = setInterval(fetchReceipts, refreshInterval);
      return () => clearInterval(interval);
    }
  }, [limit, autoRefresh, refreshInterval]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-4">
        <Clock className="w-4 h-4 animate-spin text-gray-400" />
        <span className="ml-2 text-xs text-gray-500">Loading receipts...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 text-xs text-red-600 dark:text-red-400">
        Error: {error}
      </div>
    );
  }

  if (receipts.length === 0) {
    return (
      <div className="p-4 text-xs text-gray-500 dark:text-gray-400 text-center">
        No recent operations
      </div>
    );
  }

  return (
    <div className="space-y-2 p-3">
      <h3 className="text-xs font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
        <Clock className="w-3 h-3" />
        Recent Operations
      </h3>

      <AnimatePresence>
        {receipts.map((receipt, idx) => (
          <ReceiptCard key={`${receipt.timestamp}-${idx}`} receipt={receipt} index={idx} />
        ))}
      </AnimatePresence>
    </div>
  );
}

function ReceiptCard({ receipt, index }: { receipt: MCPReceipt; index: number }) {
  const isSuccess = receipt.status === 'success';
  const isGmail = receipt.tool.includes('gmail');
  const isCalendar = receipt.tool.includes('gcal') || receipt.tool.includes('calendar');

  const Icon = isGmail ? Mail : isCalendar ? Calendar : CheckCircle2;

  return (
    <motion.div
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 10 }}
      transition={{ delay: index * 0.05 }}
      className={cn(
        'rounded-lg p-3 border transition-all',
        isSuccess
          ? 'bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800'
          : 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800'
      )}
    >
      <div className="flex items-start gap-3">
        {/* Icon */}
        <div className={cn(
          'p-2 rounded-lg',
          isSuccess ? 'bg-green-100 dark:bg-green-900/40' : 'bg-red-100 dark:bg-red-900/40'
        )}>
          {isSuccess ? (
            <Icon className="w-4 h-4 text-green-600 dark:text-green-400" />
          ) : (
            <XCircle className="w-4 h-4 text-red-600 dark:text-red-400" />
          )}
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2">
            <div className="flex-1 min-w-0">
              <p className={cn(
                'text-xs font-medium truncate',
                isSuccess ? 'text-green-900 dark:text-green-200' : 'text-red-900 dark:text-red-200'
              )}>
                {formatToolName(receipt.tool)}
              </p>
              {receipt.title && (
                <p className="text-xs text-gray-700 dark:text-gray-300 truncate mt-0.5">
                  {receipt.title}
                </p>
              )}
              {receipt.when && (
                <p className="text-xs text-gray-600 dark:text-gray-400 truncate mt-0.5">
                  {new Date(receipt.when).toLocaleString()}
                </p>
              )}
              {receipt.attendees_count !== undefined && receipt.attendees_count > 0 && (
                <div className="flex items-center gap-1 mt-1">
                  <Users className="w-3 h-3 text-gray-500" />
                  <span className="text-xs text-gray-600 dark:text-gray-400">
                    {receipt.attendees_count} {receipt.attendees_count === 1 ? 'attendee' : 'attendees'}
                  </span>
                </div>
              )}
              {receipt.error && (
                <p className="text-xs text-red-600 dark:text-red-400 mt-1">
                  Error: {receipt.error}
                </p>
              )}
            </div>
            <span className="text-xs text-gray-500 dark:text-gray-400 whitespace-nowrap">
              {receipt.time_ago}
            </span>
          </div>

          {receipt.id && (
            <p className="text-xs text-gray-500 dark:text-gray-400 font-mono mt-1">
              {receipt.id}
            </p>
          )}
        </div>
      </div>
    </motion.div>
  );
}

function formatToolName(tool: string): string {
  // Convert "gmail_mcp.draft.insert" -> "Gmail Draft Created"
  // Convert "gcal_mcp.events.create" -> "Calendar Event Created"
  // Convert "gcal_mcp.events.rsvp" -> "RSVP Updated"

  if (tool.includes('draft.insert')) return 'Gmail Draft Created';
  if (tool.includes('events.create')) return 'Calendar Event Created';
  if (tool.includes('events.rsvp')) return 'RSVP Updated';

  // Fallback: capitalize and clean up
  return tool
    .replace(/_mcp\./g, ' ')
    .replace(/\./g, ' ')
    .replace(/_/g, ' ')
    .split(' ')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}
