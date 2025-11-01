export {};

declare global {
  interface Window {
    electronAPI: {
      getGhostMode: () => Promise<boolean>;
      setGhostMode: (enabled: boolean) => Promise<boolean>;
      onGhostModeChanged: (callback: (enabled: boolean) => void) => void;
      getWindowPosition: () => Promise<{ x: number; y: number } | null>;
      setWindowPosition: (x: number, y: number) => Promise<void>;
      minimizeWindow: () => Promise<void>;
      quitApp: () => Promise<void>;
      platform: string;
    };
  }
}
