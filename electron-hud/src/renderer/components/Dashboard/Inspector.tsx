import React, { useState } from 'react';
import { FileText, MessageSquare, Mail, Tag, Clock, TrendingUp } from 'lucide-react';
import type { Email } from '../../services/types';
import EmailThreadModal from '../EmailThread/EmailThreadModal';
import { cn } from '../../utils/cn';

interface InspectorProps {
  email: Email | null;
  event: any | null;
  mode?: 'hover' | 'selected';
}

export default function Inspector({ email, event, mode = 'hover' }: InspectorProps) {
  const [isThreadModalOpen, setIsThreadModalOpen] = useState(false);

  if (!email && !event) {
    return (
      <div className="h-full flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-center text-gray-500 dark:text-gray-400">
          <FileText className="w-8 h-8 mx-auto mb-2 opacity-50" />
          <p className="text-sm">Select an item to inspect</p>
        </div>
      </div>
    );
  }

  const formatTimestamp = (dateStr?: string): string => {
    if (!dateStr) return 'Unknown';
    try {
      const date = new Date(dateStr);
      return date.toLocaleString('en-US', {
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
        hour12: true,
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <>
      <div className="h-full overflow-y-auto p-4 bg-gray-50 dark:bg-gray-900">
        {email && (
          <div className="space-y-4">
            {/* Header */}
            <div className="flex items-start gap-3 pb-3 border-b border-gray-200 dark:border-gray-700">
              <Mail className="w-5 h-5 text-blue-500 mt-1 flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <h3 className="text-sm font-semibold text-gray-900 dark:text-white line-clamp-2 mb-1">
                  {email.subject || 'No Subject'}
                </h3>
                {email.timestamp && (
                  <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400">
                    <Clock size={12} />
                    {formatTimestamp(email.timestamp.toString())}
                  </div>
                )}
              </div>
            </div>

            {/* From/To */}
            <div className="space-y-2">
              <div>
                <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">From</div>
                <div className="text-sm text-gray-900 dark:text-white break-words">{email.from}</div>
              </div>
              {email.to && (
                <div>
                  <div className="text-xs text-gray-500 dark:text-gray-400 mb-1">To</div>
                  <div className="text-sm text-gray-900 dark:text-white break-words">{email.to}</div>
                </div>
              )}
            </div>

            {/* Full Body/Content */}
            <div>
              <div className="text-xs text-gray-500 dark:text-gray-400 mb-2">Email Content</div>
              <div className="max-h-64 overflow-y-auto bg-white dark:bg-gray-800 rounded-lg p-3 border border-gray-200 dark:border-gray-700">
                <div className="prose dark:prose-invert prose-sm max-w-none">
                  <pre className="whitespace-pre-wrap font-sans text-sm text-gray-900 dark:text-white">
                    {email.body || email.snippet || 'No content available'}
                  </pre>
                </div>
              </div>
            </div>

            {/* Labels */}
            {email.labels && email.labels.length > 0 && (
              <div>
                <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400 mb-2">
                  <Tag size={12} />
                  Labels
                </div>
                <div className="flex flex-wrap gap-1">
                  {email.labels.slice(0, 8).map((label, i) => (
                    <span
                      key={i}
                      className="px-2 py-1 bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300 text-xs rounded-full"
                    >
                      {label}
                    </span>
                  ))}
                  {email.labels.length > 8 && (
                    <span className="px-2 py-1 bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-400 text-xs rounded-full">
                      +{email.labels.length - 8}
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* Classification */}
            {email.classification && (
              <div className="bg-white dark:bg-gray-800 rounded-lg p-3 border border-gray-200 dark:border-gray-700">
                <div className="flex items-center gap-1.5 text-xs text-gray-500 dark:text-gray-400 mb-2">
                  <TrendingUp size={12} />
                  AI Classification
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div>
                    <span className="text-gray-500 dark:text-gray-400">Category:</span>
                    <span className="ml-2 font-medium text-gray-900 dark:text-white capitalize">
                      {email.classification.category}
                    </span>
                  </div>
                  <div>
                    <span className="text-gray-500 dark:text-gray-400">Urgency:</span>
                    <span className={cn(
                      "ml-2 font-medium capitalize",
                      email.classification.urgency === 'high' || email.classification.urgency === 'urgent'
                        ? 'text-red-600 dark:text-red-400'
                        : 'text-gray-900 dark:text-white'
                    )}>
                      {email.classification.urgency}
                    </span>
                  </div>
                  <div className="col-span-2">
                    <span className="text-gray-500 dark:text-gray-400">Response Needed:</span>
                    <span className="ml-2 font-medium text-gray-900 dark:text-white">
                      {email.classification.requires_response ? 'Yes' : 'No'}
                    </span>
                  </div>
                  {email.classification.rationale && (
                    <div className="col-span-2 text-xs text-gray-600 dark:text-gray-400 mt-1">
                      {email.classification.rationale}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* View Full Thread Button */}
            {email.threadId && (
              <button
                onClick={() => setIsThreadModalOpen(true)}
                className="w-full px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium rounded-lg transition-colors flex items-center justify-center gap-2"
              >
                <MessageSquare size={16} />
                View Full Thread
              </button>
            )}
          </div>
        )}
      </div>

      {/* Email Thread Modal */}
      {email?.threadId && (
        <EmailThreadModal
          isOpen={isThreadModalOpen}
          onClose={() => setIsThreadModalOpen(false)}
          threadId={email.threadId}
          initialEmailId={email.id}
        />
      )}
    </>
  );
}
