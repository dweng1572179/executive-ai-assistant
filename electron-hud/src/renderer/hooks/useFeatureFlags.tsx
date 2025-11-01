/**
 * useFeatureFlags Hook
 *
 * React hook for accessing and managing feature flags.
 * Automatically re-renders components when flags change.
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  featureFlagsService,
  FeatureFlags,
  FeatureFlagKey,
  FeatureFlagMetadata,
} from '../services/config/FeatureFlagsService';

interface UseFeatureFlagsReturn {
  flags: FeatureFlags;
  isEnabled: (key: FeatureFlagKey) => boolean;
  toggleFlag: (key: FeatureFlagKey) => void;
  setFlag: (key: FeatureFlagKey, value: boolean) => void;
  setFlags: (updates: Partial<FeatureFlags>) => void;
  resetToDefaults: () => void;
  getMetadata: (key: FeatureFlagKey) => FeatureFlagMetadata;
  getAllMetadata: () => Record<FeatureFlagKey, FeatureFlagMetadata>;
  getFlagsByCategory: (category: FeatureFlagMetadata['category']) => FeatureFlagKey[];
  exportFlags: () => string;
  importFlags: (json: string) => void;
}

export function useFeatureFlags(): UseFeatureFlagsReturn {
  const [flags, setFlags] = useState<FeatureFlags>(featureFlagsService.getFlags());

  // Subscribe to flag changes
  useEffect(() => {
    const unsubscribe = featureFlagsService.subscribe((newFlags) => {
      setFlags(newFlags);
    });

    return unsubscribe;
  }, []);

  // Check if a specific flag is enabled
  const isEnabled = useCallback((key: FeatureFlagKey): boolean => {
    return featureFlagsService.isEnabled(key);
  }, []);

  // Toggle a flag
  const toggleFlag = useCallback((key: FeatureFlagKey): void => {
    featureFlagsService.toggleFlag(key);
  }, []);

  // Set a specific flag value
  const setFlag = useCallback((key: FeatureFlagKey, value: boolean): void => {
    featureFlagsService.setFlag(key, value);
  }, []);

  // Set multiple flags at once
  const setFlagsCallback = useCallback((updates: Partial<FeatureFlags>): void => {
    featureFlagsService.setFlags(updates);
  }, []);

  // Reset all flags to defaults
  const resetToDefaults = useCallback((): void => {
    featureFlagsService.resetToDefaults();
  }, []);

  // Get metadata for a flag
  const getMetadata = useCallback((key: FeatureFlagKey): FeatureFlagMetadata => {
    return featureFlagsService.getMetadata(key);
  }, []);

  // Get all metadata
  const getAllMetadata = useCallback((): Record<FeatureFlagKey, FeatureFlagMetadata> => {
    return featureFlagsService.getAllMetadata();
  }, []);

  // Get flags by category
  const getFlagsByCategory = useCallback(
    (category: FeatureFlagMetadata['category']): FeatureFlagKey[] => {
      return featureFlagsService.getFlagsByCategory(category);
    },
    []
  );

  // Export flags
  const exportFlags = useCallback((): string => {
    return featureFlagsService.export();
  }, []);

  // Import flags
  const importFlags = useCallback((json: string): void => {
    featureFlagsService.import(json);
  }, []);

  return {
    flags,
    isEnabled,
    toggleFlag,
    setFlag,
    setFlags: setFlagsCallback,
    resetToDefaults,
    getMetadata,
    getAllMetadata,
    getFlagsByCategory,
    exportFlags,
    importFlags,
  };
}

/**
 * Hook to check a single feature flag
 * Useful for conditional rendering
 */
export function useFeatureFlag(key: FeatureFlagKey): boolean {
  const [isEnabled, setIsEnabled] = useState<boolean>(
    featureFlagsService.isEnabled(key)
  );

  useEffect(() => {
    const unsubscribe = featureFlagsService.subscribe((flags) => {
      setIsEnabled(flags[key]);
    });

    return unsubscribe;
  }, [key]);

  return isEnabled;
}

/**
 * HOC to conditionally render components based on feature flag
 *
 * Example:
 * ```tsx
 * const EnhancedMorningBrief = withFeatureFlag(
 *   MorningBrief,
 *   'morning_brief_enhanced'
 * );
 * ```
 */
export function withFeatureFlag<P extends object>(
  Component: React.ComponentType<P>,
  flagKey: FeatureFlagKey
): React.ComponentType<P> {
  return function FeatureFlaggedComponent(props: P) {
    const isEnabled = useFeatureFlag(flagKey);

    if (!isEnabled) {
      return null;
    }

    return <Component {...props} />;
  };
}
