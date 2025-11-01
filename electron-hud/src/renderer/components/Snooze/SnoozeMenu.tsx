import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Clock, Calendar, Coffee, Sunset, Moon } from 'lucide-react';
import { cn } from '../../utils/cn';

export interface SnoozeOption {
  id: string;
  label: string;
  icon: typeof Clock;
  duration: number; // milliseconds
  description?: string;
}

interface SnoozeMenuProps {
  onSnooze: (duration: number, label: string) => void;
  onCancel: () => void;
  isOpen: boolean;
}

const DEFAULT_SNOOZE_OPTIONS: SnoozeOption[] = [
  {
    id: '1hour',
    label: '1 hour',
    icon: Clock,
    duration: 60 * 60 * 1000,
    description: 'Quick snooze',
  },
  {
    id: '3hours',
    label: '3 hours',
    icon: Coffee,
    duration: 3 * 60 * 60 * 1000,
    description: 'After lunch',
  },
  {
    id: 'eod',
    label: 'End of day',
    icon: Sunset,
    duration: getMillisecondsUntilEndOfDay(),
    description: '5:00 PM today',
  },
  {
    id: 'tomorrow',
    label: 'Tomorrow 9 AM',
    icon: Calendar,
    duration: getMillisecondsUntilTomorrowMorning(),
    description: 'Start of next day',
  },
  {
    id: 'nextweek',
    label: 'Next Monday',
    icon: Moon,
    duration: getMillisecondsUntilNextMonday(),
    description: 'Next work week',
  },
];

function getMillisecondsUntilEndOfDay(): number {
  const now = new Date();
  const eod = new Date(now);
  eod.setHours(17, 0, 0, 0); // 5:00 PM

  if (eod <= now) {
    // If it's already past 5 PM, set to tomorrow 5 PM
    eod.setDate(eod.getDate() + 1);
  }

  return eod.getTime() - now.getTime();
}

function getMillisecondsUntilTomorrowMorning(): number {
  const now = new Date();
  const tomorrow = new Date(now);
  tomorrow.setDate(tomorrow.getDate() + 1);
  tomorrow.setHours(9, 0, 0, 0); // 9:00 AM tomorrow

  return tomorrow.getTime() - now.getTime();
}

function getMillisecondsUntilNextMonday(): number {
  const now = new Date();
  const daysUntilMonday = (8 - now.getDay()) % 7 || 7; // Days until next Monday
  const nextMonday = new Date(now);
  nextMonday.setDate(nextMonday.getDate() + daysUntilMonday);
  nextMonday.setHours(9, 0, 0, 0); // 9:00 AM next Monday

  return nextMonday.getTime() - now.getTime();
}

export default function SnoozeMenu({ onSnooze, onCancel, isOpen }: SnoozeMenuProps) {
  const [hoveredOption, setHoveredOption] = useState<string | null>(null);

  const handleSnoozeClick = (option: SnoozeOption) => {
    onSnooze(option.duration, option.label);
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
            onClick={onCancel}
          />

          {/* Snooze Menu */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: -10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: -10 }}
            transition={{ duration: 0.15 }}
            className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-50"
          >
            <div className="bg-white rounded-2xl shadow-2xl border border-gray-200 p-4 w-80">
              {/* Header */}
              <div className="mb-3">
                <h3 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <Clock size={20} className="text-blue-600" />
                  Snooze until...
                </h3>
                <p className="text-xs text-gray-500 mt-1">
                  Hide this notification temporarily
                </p>
              </div>

              {/* Options */}
              <div className="space-y-1">
                {DEFAULT_SNOOZE_OPTIONS.map((option) => (
                  <motion.button
                    key={option.id}
                    whileHover={{ scale: 1.02, x: 4 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => handleSnoozeClick(option)}
                    onMouseEnter={() => setHoveredOption(option.id)}
                    onMouseLeave={() => setHoveredOption(null)}
                    className={cn(
                      'w-full flex items-center gap-3 px-4 py-3 rounded-xl',
                      'transition-all duration-200',
                      'hover:bg-blue-50 hover:shadow-sm',
                      'border border-transparent hover:border-blue-200',
                      'group'
                    )}
                  >
                    {/* Icon */}
                    <div className="flex-shrink-0 p-2 bg-blue-100 rounded-lg group-hover:bg-blue-200 transition-colors">
                      <option.icon size={16} className="text-blue-600" />
                    </div>

                    {/* Label and Description */}
                    <div className="flex-1 text-left">
                      <div className="text-sm font-medium text-gray-900">
                        {option.label}
                      </div>
                      {option.description && (
                        <div className="text-xs text-gray-500">
                          {option.description}
                        </div>
                      )}
                    </div>

                    {/* Hover indicator */}
                    {hoveredOption === option.id && (
                      <motion.div
                        layoutId="snooze-hover"
                        className="w-1 h-8 bg-blue-500 rounded-full"
                      />
                    )}
                  </motion.button>
                ))}
              </div>

              {/* Cancel */}
              <div className="mt-4 pt-3 border-t border-gray-100">
                <button
                  onClick={onCancel}
                  className="w-full py-2 text-sm text-gray-600 hover:text-gray-900 font-medium transition-colors"
                >
                  Cancel
                </button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
