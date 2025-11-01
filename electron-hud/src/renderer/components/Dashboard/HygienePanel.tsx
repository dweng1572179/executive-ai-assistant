import { Sparkles } from 'lucide-react';
import type { Email } from '../../services/types';

interface HygienePanelProps {
  emails: Email[];
}

export default function HygienePanel({ emails }: HygienePanelProps) {
  const hygieneItems = [
    { label: 'Stale holds', count: 0 },
    { label: 'Unsent drafts', count: 0 },
    { label: 'Unanswered VIP', count: 0 },
    { label: 'Newsletter cleanup', count: emails.filter(e => e.classification?.category === 'newsletter').length },
  ];

  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
        <Sparkles className="w-4 h-4 text-primary-600" />
        Hygiene
      </h3>
      <div className="space-y-2">
        {hygieneItems.map((item) => (
          <div
            key={item.label}
            className="flex items-center justify-between p-2 rounded-lg bg-gray-100 dark:bg-gray-800"
          >
            <span className="text-xs text-gray-700 dark:text-gray-300">{item.label}</span>
            <span className="text-xs font-medium text-gray-900 dark:text-white">{item.count}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
