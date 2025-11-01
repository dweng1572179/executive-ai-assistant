/**
 * Auto-Updating Inspector Hook
 * Inspector updates instantly on hover - no clicks needed
 */

import { useEffect, useCallback, useRef } from 'react';
import type { Email } from '../services/types';

interface UseHoverInspectorOptions {
  onHoverEmail: (email: Email | null) => void;
  hoverDelay?: number; // ms before inspector updates
  enabled?: boolean;
}

export function useHoverInspector(
  options: UseHoverInspectorOptions
) {
  const { onHoverEmail, hoverDelay = 300, enabled = true } = options;
  const hoverTimeout = useRef<NodeJS.Timeout | null>(null);
  const lastHoveredEmail = useRef<Email | null>(null);

  const handleEmailHover = useCallback(
    (email: Email | null) => {
      if (!enabled) return;

      // Clear existing timeout
      if (hoverTimeout.current) {
        clearTimeout(hoverTimeout.current);
      }

      if (email) {
        // Set new timeout for hover
        hoverTimeout.current = setTimeout(() => {
          if (lastHoveredEmail.current?.id !== email.id) {
            lastHoveredEmail.current = email;
            onHoverEmail(email);
          }
        }, hoverDelay);
      } else {
        // Clear immediately when cursor leaves
        lastHoveredEmail.current = null;
        onHoverEmail(null);
      }
    },
    [enabled, hoverDelay, onHoverEmail]
  );

  useEffect(() => {
    return () => {
      if (hoverTimeout.current) {
        clearTimeout(hoverTimeout.current);
      }
    };
  }, []);

  return {
    handleEmailHover,
    currentHoveredEmail: lastHoveredEmail.current,
  };
}
