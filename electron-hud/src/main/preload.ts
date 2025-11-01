import { contextBridge, ipcRenderer } from 'electron';

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
  // Ghost mode
  getGhostMode: () => ipcRenderer.invoke('get-ghost-mode'),
  setGhostMode: (enabled: boolean) => ipcRenderer.invoke('set-ghost-mode', enabled),
  onGhostModeChanged: (callback: (enabled: boolean) => void) => {
    ipcRenderer.on('ghost-mode-changed', (_event, enabled) => callback(enabled));
  },

  // Window controls
  getWindowPosition: () => ipcRenderer.invoke('get-window-position'),
  setWindowPosition: (x: number, y: number) => ipcRenderer.invoke('set-window-position', x, y),
  minimizeWindow: () => ipcRenderer.invoke('minimize-window'),
  quitApp: () => ipcRenderer.invoke('quit-app'),
  setViewMode: (mode: 'hud' | 'dashboard') => ipcRenderer.invoke('set-view-mode', mode),
  showDashboard: () => ipcRenderer.invoke('show-dashboard'),
  hideDashboard: () => ipcRenderer.invoke('hide-dashboard'),

  // Overlay resize
  resizeOverlay: (expanded: boolean) => ipcRenderer.invoke('resize-overlay', expanded),

  // External links
  openExternal: (url: string) => ipcRenderer.invoke('open-external', url),

  // Platform info
  platform: process.platform,
});

// Type definitions for TypeScript
export interface ElectronAPI {
  getGhostMode: () => Promise<boolean>;
  setGhostMode: (enabled: boolean) => Promise<boolean>;
  onGhostModeChanged: (callback: (enabled: boolean) => void) => void;
  getWindowPosition: () => Promise<{ x: number; y: number } | null>;
  setWindowPosition: (x: number, y: number) => Promise<void>;
  minimizeWindow: () => Promise<void>;
  quitApp: () => Promise<void>;
  setViewMode: (mode: 'hud' | 'dashboard') => Promise<string>;
  showDashboard: () => Promise<boolean>;
  hideDashboard: () => Promise<boolean>;
  resizeOverlay: (expanded: boolean) => Promise<void>;
  openExternal: (url: string) => Promise<void>;
  platform: string;
}

declare global {
  interface Window {
    electronAPI: ElectronAPI;
  }
}
