import { Calendar, Target } from 'lucide-react';

export default function TodayNext() {
  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-gray-900 dark:text-white flex items-center gap-2">
        <Calendar className="w-4 h-4 text-primary-600" />
        Today & Next
      </h3>
      <div className="p-4 rounded-lg bg-gray-100 dark:bg-gray-800">
        <p className="text-xs text-gray-600 dark:text-gray-400">No upcoming events</p>
      </div>
    </div>
  );
}
