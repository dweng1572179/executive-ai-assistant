import { BookOpen } from 'lucide-react';

export default function DigestPanel() {
  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
        <BookOpen className="w-4 h-4 text-primary-600" />
        Digest
      </h3>
      <div className="flex gap-2">
        {['Morning', 'EOD', 'Week'].map((tab) => (
          <button
            key={tab}
            className="flex-1 px-3 py-2 rounded-lg bg-gray-100 dark:bg-gray-800 text-xs font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
          >
            {tab}
          </button>
        ))}
      </div>
      <div className="p-4 rounded-lg bg-gray-100 dark:bg-gray-800">
        <p className="text-xs text-gray-600 dark:text-gray-400">No digest available</p>
      </div>
    </div>
  );
}
