import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Trash2, Calendar, Clock, Video } from 'lucide-react';
import { cn } from '../../utils/cn';

interface MeetingSlot {
  id: string;
  date: string; // YYYY-MM-DD
  time: string; // HH:MM (24h format)
  duration: number; // minutes
  meet_link?: string;
  event_id?: string;
}

interface MeetingEditorProps {
  slots: MeetingSlot[];
  onChange: (slots: MeetingSlot[]) => void;
  onGenerate: (slots: MeetingSlot[]) => Promise<void>;
  isGenerating?: boolean;
}

export default function MeetingEditor({ slots, onChange, onGenerate, isGenerating }: MeetingEditorProps) {
  const [selectedSlotId, setSelectedSlotId] = useState<string | null>(null);

  // Get default date/time for new slots
  const getDefaultDateTime = () => {
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    tomorrow.setHours(14, 0, 0, 0); // 2:00 PM

    return {
      date: tomorrow.toISOString().split('T')[0],
      time: '14:00',
    };
  };

  const addSlot = () => {
    const { date, time } = getDefaultDateTime();
    const newSlot: MeetingSlot = {
      id: `slot-${Date.now()}`,
      date,
      time,
      duration: 30,
    };
    onChange([...slots, newSlot]);
    setSelectedSlotId(newSlot.id);
  };

  const removeSlot = (id: string) => {
    onChange(slots.filter(slot => slot.id !== id));
    if (selectedSlotId === id) {
      setSelectedSlotId(null);
    }
  };

  const updateSlot = (id: string, updates: Partial<MeetingSlot>) => {
    onChange(slots.map(slot => slot.id === id ? { ...slot, ...updates } : slot));
  };

  const handleGenerate = async () => {
    if (slots.length === 0) return;
    await onGenerate(slots);
  };

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Calendar className="w-4 h-4 text-primary-600 dark:text-primary-400" />
          <h3 className="text-sm font-semibold text-gray-900 dark:text-white">
            Meeting Proposals
          </h3>
        </div>
        <button
          onClick={addSlot}
          disabled={isGenerating}
          className="flex items-center gap-1 px-3 py-1 bg-primary-600 hover:bg-primary-700 text-white text-xs rounded-lg transition-colors disabled:opacity-50"
        >
          <Plus size={14} />
          Add Time Slot
        </button>
      </div>

      {/* Meeting Slots */}
      <AnimatePresence>
        {slots.length === 0 ? (
          <div className="text-center py-8 text-sm text-gray-500 dark:text-gray-400">
            No meeting slots added yet. Click "Add Time Slot" to propose meeting times.
          </div>
        ) : (
          <div className="space-y-3">
            {slots.map((slot, index) => (
              <motion.div
                key={slot.id}
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                className={cn(
                  "relative bg-white dark:bg-gray-800 border rounded-lg p-4 transition-all",
                  selectedSlotId === slot.id
                    ? "border-primary-500 dark:border-primary-600 ring-2 ring-primary-100 dark:ring-primary-900/30"
                    : "border-gray-200 dark:border-gray-700"
                )}
                onClick={() => setSelectedSlotId(slot.id)}
              >
                {/* Slot Header */}
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-gray-500 dark:text-gray-400">
                      Option {index + 1}
                    </span>
                    {slot.event_id && (
                      <span className="px-2 py-0.5 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300 text-xs rounded">
                        ✓ Created
                      </span>
                    )}
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      removeSlot(slot.id);
                    }}
                    disabled={isGenerating}
                    className="text-red-500 hover:text-red-700 dark:text-red-400 dark:hover:text-red-300 transition-colors disabled:opacity-50"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>

                {/* Date/Time Inputs */}
                <div className="grid grid-cols-2 gap-3 mb-3">
                  {/* Date Input */}
                  <div>
                    <label className="block text-xs font-medium text-gray-600 dark:text-gray-400 mb-1">
                      Date
                    </label>
                    <input
                      type="date"
                      value={slot.date}
                      onChange={(e) => updateSlot(slot.id, { date: e.target.value })}
                      disabled={isGenerating || !!slot.event_id}
                      className="w-full px-3 py-2 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                    />
                  </div>

                  {/* Time Input */}
                  <div>
                    <label className="block text-xs font-medium text-gray-600 dark:text-gray-400 mb-1">
                      Time
                    </label>
                    <input
                      type="time"
                      value={slot.time}
                      onChange={(e) => updateSlot(slot.id, { time: e.target.value })}
                      disabled={isGenerating || !!slot.event_id}
                      className="w-full px-3 py-2 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                    />
                  </div>
                </div>

                {/* Duration Selector */}
                <div className="mb-3">
                  <label className="block text-xs font-medium text-gray-600 dark:text-gray-400 mb-1">
                    Duration
                  </label>
                  <select
                    value={slot.duration}
                    onChange={(e) => updateSlot(slot.id, { duration: parseInt(e.target.value) })}
                    disabled={isGenerating || !!slot.event_id}
                    className="w-full px-3 py-2 bg-gray-50 dark:bg-gray-900 border border-gray-300 dark:border-gray-600 rounded-lg text-sm text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-primary-500 focus:border-transparent disabled:opacity-50"
                  >
                    <option value={15}>15 minutes</option>
                    <option value={30}>30 minutes</option>
                    <option value={45}>45 minutes</option>
                    <option value={60}>1 hour</option>
                    <option value={90}>1.5 hours</option>
                    <option value={120}>2 hours</option>
                  </select>
                </div>

                {/* Meet Link (if created) */}
                {slot.meet_link && (
                  <div className="bg-green-50 dark:bg-green-900/20 rounded-lg p-3 border border-green-200 dark:border-green-800">
                    <div className="flex items-center gap-2 mb-2">
                      <Video size={14} className="text-green-600 dark:text-green-400" />
                      <span className="text-xs font-semibold text-green-700 dark:text-green-300">
                        Google Meet Link Created
                      </span>
                    </div>
                    <a
                      href={slot.meet_link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-green-600 dark:text-green-400 hover:text-green-700 dark:hover:text-green-300 underline break-all"
                    >
                      {slot.meet_link}
                    </a>
                  </div>
                )}

                {/* Formatted Preview */}
                <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
                  <div className="text-xs text-gray-600 dark:text-gray-400">
                    Preview: <span className="font-medium text-gray-900 dark:text-gray-100">
                      {new Date(`${slot.date}T${slot.time}`).toLocaleString('en-US', {
                        weekday: 'long',
                        month: 'long',
                        day: 'numeric',
                        hour: 'numeric',
                        minute: '2-digit',
                      })}
                    </span> ({slot.duration} min)
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </AnimatePresence>

      {/* Generate Button */}
      {slots.length > 0 && !slots.some(s => s.event_id) && (
        <motion.button
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          onClick={handleGenerate}
          disabled={isGenerating}
          className="w-full py-3 bg-gradient-to-r from-primary-600 to-purple-600 hover:from-primary-700 hover:to-purple-700 text-white rounded-lg font-medium transition-all flex items-center justify-center gap-2 disabled:opacity-50"
        >
          {isGenerating ? (
            <>
              <Clock size={16} className="animate-spin" />
              Creating Calendar Events...
            </>
          ) : (
            <>
              <Calendar size={16} />
              Create Calendar Events with Meet Links
            </>
          )}
        </motion.button>
      )}

      {/* Help Text */}
      <div className="text-xs text-gray-500 dark:text-gray-400 text-center">
        💡 Add multiple time slots to give your recipient options. Google Meet links will be created automatically.
      </div>
    </div>
  );
}
