import { useState, useEffect } from 'react';

export function useGhostMode() {
  const [ghostMode, setGhostMode] = useState(false);
  const [showGhostIndicator, setShowGhostIndicator] = useState(false);

  useEffect(() => {
    // Get initial ghost mode state
    if (window.electronAPI) {
      window.electronAPI.getGhostMode().then(setGhostMode);

      // Listen for ghost mode changes from main process
      window.electronAPI.onGhostModeChanged((enabled) => {
        setGhostMode(enabled);
        setShowGhostIndicator(enabled);

        // Auto-hide indicator after 3 seconds
        if (enabled) {
          setTimeout(() => setShowGhostIndicator(false), 3000);
        }
      });
    }
  }, []);

  const toggleGhostMode = async () => {
    if (window.electronAPI) {
      const newState = await window.electronAPI.setGhostMode(!ghostMode);
      setGhostMode(newState);
      setShowGhostIndicator(newState);

      if (newState) {
        setTimeout(() => setShowGhostIndicator(false), 3000);
      }
    }
  };

  return { ghostMode, showGhostIndicator, toggleGhostMode };
}
