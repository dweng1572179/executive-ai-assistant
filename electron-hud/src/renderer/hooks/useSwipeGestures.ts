/**
 * Swipe Gesture Hook - Trackpad-optimized email triage
 * Swipe right = Archive, Swipe left = Delete/Snooze
 */

import { useEffect, useRef, useCallback } from 'react';

interface SwipeGestureOptions {
  onSwipeRight?: () => void;
  onSwipeLeft?: () => void;
  onSwipeUp?: () => void;
  onSwipeDown?: () => void;
  threshold?: number;
  enabled?: boolean;
}

export function useSwipeGestures(
  elementRef: React.RefObject<HTMLElement>,
  options: SwipeGestureOptions
) {
  const {
    onSwipeRight,
    onSwipeLeft,
    onSwipeUp,
    onSwipeDown,
    threshold = 80,
    enabled = true,
  } = options;

  const touchStartX = useRef<number>(0);
  const touchStartY = useRef<number>(0);
  const isDragging = useRef<boolean>(false);
  const currentOffset = useRef<number>(0);

  const handleTouchStart = useCallback((e: TouchEvent) => {
    touchStartX.current = e.touches[0].clientX;
    touchStartY.current = e.touches[0].clientY;
    isDragging.current = true;
  }, []);

  const handleTouchMove = useCallback((e: TouchEvent) => {
    if (!isDragging.current || !elementRef.current) return;

    const touchX = e.touches[0].clientX;
    const touchY = e.touches[0].clientY;
    const deltaX = touchX - touchStartX.current;
    const deltaY = touchY - touchStartY.current;

    // Determine if horizontal or vertical swipe
    if (Math.abs(deltaX) > Math.abs(deltaY)) {
      // Horizontal swipe - apply transform for visual feedback
      currentOffset.current = deltaX;
      elementRef.current.style.transform = `translateX(${deltaX}px)`;
      elementRef.current.style.transition = 'none';

      // Add visual indicators
      if (deltaX > 30) {
        elementRef.current.style.backgroundColor = 'rgba(34, 197, 94, 0.1)'; // Green tint for archive
      } else if (deltaX < -30) {
        elementRef.current.style.backgroundColor = 'rgba(239, 68, 68, 0.1)'; // Red tint for delete
      }
    } else {
      // Vertical swipe
      currentOffset.current = deltaY;
    }
  }, [elementRef]);

  const handleTouchEnd = useCallback(() => {
    if (!isDragging.current || !elementRef.current) return;

    const offset = currentOffset.current;
    const element = elementRef.current;

    // Reset styles
    element.style.transition = 'transform 0.3s cubic-bezier(0.4, 0, 0.2, 1), background-color 0.3s';
    element.style.transform = 'translateX(0)';
    element.style.backgroundColor = '';

    // Trigger actions based on threshold
    if (Math.abs(offset) >= threshold) {
      if (offset > 0 && onSwipeRight) {
        // Swipe right = Archive
        onSwipeRight();
      } else if (offset < 0 && onSwipeLeft) {
        // Swipe left = Delete
        onSwipeLeft();
      }
    }

    isDragging.current = false;
    currentOffset.current = 0;
  }, [threshold, onSwipeRight, onSwipeLeft, elementRef]);

  // Mouse drag support (for trackpad two-finger swipe simulation)
  const handleMouseDown = useCallback((e: MouseEvent) => {
    // Only trigger on two-finger trackpad gestures (detected as wheel events)
    if (e.buttons === 1 && e.shiftKey) {
      touchStartX.current = e.clientX;
      touchStartY.current = e.clientY;
      isDragging.current = true;
    }
  }, []);

  const handleMouseMove = useCallback((e: MouseEvent) => {
    if (!isDragging.current || !elementRef.current) return;

    const deltaX = e.clientX - touchStartX.current;
    const deltaY = e.clientY - touchStartY.current;

    if (Math.abs(deltaX) > Math.abs(deltaY)) {
      currentOffset.current = deltaX;
      elementRef.current.style.transform = `translateX(${deltaX}px)`;
      elementRef.current.style.transition = 'none';

      if (deltaX > 30) {
        elementRef.current.style.backgroundColor = 'rgba(34, 197, 94, 0.1)';
      } else if (deltaX < -30) {
        elementRef.current.style.backgroundColor = 'rgba(239, 68, 68, 0.1)';
      }
    }
  }, [elementRef]);

  const handleMouseUp = useCallback(() => {
    if (!isDragging.current || !elementRef.current) return;

    const offset = currentOffset.current;
    const element = elementRef.current;

    element.style.transition = 'transform 0.3s cubic-bezier(0.4, 0, 0.2, 1), background-color 0.3s';
    element.style.transform = 'translateX(0)';
    element.style.backgroundColor = '';

    if (Math.abs(offset) >= threshold) {
      if (offset > 0 && onSwipeRight) {
        onSwipeRight();
      } else if (offset < 0 && onSwipeLeft) {
        onSwipeLeft();
      }
    }

    isDragging.current = false;
    currentOffset.current = 0;
  }, [threshold, onSwipeRight, onSwipeLeft, elementRef]);

  useEffect(() => {
    const element = elementRef.current;
    if (!element || !enabled) return;

    // Touch events
    element.addEventListener('touchstart', handleTouchStart, { passive: true });
    element.addEventListener('touchmove', handleTouchMove, { passive: true });
    element.addEventListener('touchend', handleTouchEnd);

    // Mouse events (for trackpad simulation)
    element.addEventListener('mousedown', handleMouseDown);
    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);

    return () => {
      element.removeEventListener('touchstart', handleTouchStart);
      element.removeEventListener('touchmove', handleTouchMove);
      element.removeEventListener('touchend', handleTouchEnd);
      element.removeEventListener('mousedown', handleMouseDown);
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, [
    enabled,
    elementRef,
    handleTouchStart,
    handleTouchMove,
    handleTouchEnd,
    handleMouseDown,
    handleMouseMove,
    handleMouseUp,
  ]);

  return {
    isDragging: isDragging.current,
    offset: currentOffset.current,
  };
}
