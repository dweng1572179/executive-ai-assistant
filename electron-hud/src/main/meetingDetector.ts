/**
 * Meeting Window Detector (Electron Main Process)
 *
 * Detects when meeting applications are running and active.
 * Supports: Zoom, Google Meet, Microsoft Teams, and other platforms.
 * Notifies renderer process when meetings start/end.
 *
 * Part of Phase 3: Meeting Intelligence
 */

import { BrowserWindow } from 'electron';
import { exec } from 'child_process';
import { promisify } from 'util';

const execAsync = promisify(exec);

/**
 * Meeting platform types
 */
export type MeetingPlatform = 'zoom' | 'meet' | 'teams' | 'webex' | 'other';

/**
 * Meeting session info
 */
export interface MeetingInfo {
  platform: MeetingPlatform;
  windowTitle: string;
  processName: string;
  isActive: boolean;
  detectedAt: Date;
  meetingId?: string;
}

/**
 * Meeting detector configuration
 */
interface DetectorConfig {
  pollIntervalMs: number; // How often to check for meeting windows
  enabled: boolean;
}

/**
 * Meeting detector class
 */
export class MeetingDetector {
  private config: DetectorConfig;
  private pollInterval: NodeJS.Timeout | null = null;
  private currentMeeting: MeetingInfo | null = null;
  private mainWindow: BrowserWindow | null = null;

  constructor(config?: Partial<DetectorConfig>) {
    this.config = {
      pollIntervalMs: 5000, // Check every 5 seconds
      enabled: true,
      ...config,
    };
  }

  /**
   * Set the main window reference for IPC
   */
  setMainWindow(window: BrowserWindow) {
    this.mainWindow = window;
  }

  /**
   * Start detecting meetings
   */
  start() {
    if (!this.config.enabled) {
      console.log('[MeetingDetector] Disabled, skipping start');
      return;
    }

    console.log('[MeetingDetector] Starting meeting detection');

    // Initial check
    this.checkForMeeting();

    // Poll at interval
    this.pollInterval = setInterval(() => {
      this.checkForMeeting();
    }, this.config.pollIntervalMs);
  }

  /**
   * Stop detecting meetings
   */
  stop() {
    console.log('[MeetingDetector] Stopping meeting detection');

    if (this.pollInterval) {
      clearInterval(this.pollInterval);
      this.pollInterval = null;
    }

    // If there's an active meeting, send meeting-ended event
    if (this.currentMeeting) {
      this.notifyMeetingEnded(this.currentMeeting);
      this.currentMeeting = null;
    }
  }

  /**
   * Check for active meeting windows
   */
  private async checkForMeeting() {
    try {
      const activeWindows = await this.getActiveWindows();
      const meetingWindow = this.identifyMeetingWindow(activeWindows);

      if (meetingWindow && !this.currentMeeting) {
        // Meeting started
        this.currentMeeting = meetingWindow;
        this.notifyMeetingStarted(meetingWindow);
      } else if (!meetingWindow && this.currentMeeting) {
        // Meeting ended
        this.notifyMeetingEnded(this.currentMeeting);
        this.currentMeeting = null;
      } else if (meetingWindow && this.currentMeeting) {
        // Meeting ongoing - check if it changed
        if (meetingWindow.windowTitle !== this.currentMeeting.windowTitle) {
          this.currentMeeting = meetingWindow;
          this.notifyMeetingChanged(meetingWindow);
        }
      }
    } catch (error) {
      console.error('[MeetingDetector] Error checking for meetings:', error);
    }
  }

  /**
   * Get list of active windows (macOS)
   */
  private async getActiveWindows(): Promise<WindowInfo[]> {
    try {
      // On macOS, use AppleScript to get window info
      const script = `
        tell application "System Events"
          set windowList to {}
          repeat with proc in (every process whose background only is false)
            try
              set procName to name of proc
              repeat with win in (every window of proc)
                try
                  set winTitle to name of win
                  set end of windowList to {procName:procName, winTitle:winTitle}
                end try
              end repeat
            end try
          end repeat
          return windowList
        end tell
      `;

      const { stdout } = await execAsync(`osascript -e '${script.replace(/'/g, "'\"'\"'")}'`);

      // Parse AppleScript output
      const windows: WindowInfo[] = [];
      const items = stdout.split(', ');

      for (let i = 0; i < items.length; i += 2) {
        if (i + 1 < items.length) {
          const procName = items[i].replace(/procName:/, '').trim();
          const winTitle = items[i + 1].replace(/winTitle:/, '').trim();

          windows.push({
            processName: procName,
            windowTitle: winTitle,
          });
        }
      }

      return windows;
    } catch (error) {
      console.error('[MeetingDetector] Error getting windows:', error);
      return [];
    }
  }

  /**
   * Identify if any window is a meeting app
   */
  private identifyMeetingWindow(windows: WindowInfo[]): MeetingInfo | null {
    for (const window of windows) {
      const platform = this.detectPlatform(window);

      if (platform) {
        const meetingId = this.extractMeetingId(window, platform);

        return {
          platform,
          windowTitle: window.windowTitle,
          processName: window.processName,
          isActive: true,
          detectedAt: new Date(),
          meetingId,
        };
      }
    }

    return null;
  }

  /**
   * Detect meeting platform from window info
   */
  private detectPlatform(window: WindowInfo): MeetingPlatform | null {
    const procLower = window.processName.toLowerCase();
    const titleLower = window.windowTitle.toLowerCase();

    // Zoom
    if (
      procLower.includes('zoom') ||
      titleLower.includes('zoom meeting') ||
      titleLower.includes('zoom webinar')
    ) {
      return 'zoom';
    }

    // Google Meet
    if (
      (procLower.includes('chrome') || procLower.includes('brave') || procLower.includes('edge')) &&
      (titleLower.includes('meet.google.com') || titleLower.includes('google meet'))
    ) {
      return 'meet';
    }

    // Microsoft Teams
    if (
      procLower.includes('teams') ||
      titleLower.includes('microsoft teams')
    ) {
      return 'teams';
    }

    // Webex
    if (
      procLower.includes('webex') ||
      titleLower.includes('webex')
    ) {
      return 'webex';
    }

    return null;
  }

  /**
   * Extract meeting ID from window title
   */
  private extractMeetingId(window: WindowInfo, platform: MeetingPlatform): string | undefined {
    const title = window.windowTitle;

    switch (platform) {
      case 'zoom':
        // Zoom meeting IDs are typically 9-11 digits
        const zoomMatch = title.match(/\b(\d{9,11})\b/);
        return zoomMatch ? zoomMatch[1] : undefined;

      case 'meet':
        // Google Meet uses URL format: meet.google.com/xxx-xxxx-xxx
        const meetMatch = title.match(/meet\.google\.com\/([a-z]{3}-[a-z]{4}-[a-z]{3})/i);
        return meetMatch ? meetMatch[1] : undefined;

      case 'teams':
        // Teams meeting IDs are harder to extract from window title
        // Usually just shows meeting name
        return undefined;

      default:
        return undefined;
    }
  }

  /**
   * Notify renderer that meeting started
   */
  private notifyMeetingStarted(meeting: MeetingInfo) {
    console.log('[MeetingDetector] Meeting started:', meeting);

    if (this.mainWindow) {
      this.mainWindow.webContents.send('meeting-started', meeting);
    }
  }

  /**
   * Notify renderer that meeting ended
   */
  private notifyMeetingEnded(meeting: MeetingInfo) {
    console.log('[MeetingDetector] Meeting ended:', meeting);

    if (this.mainWindow) {
      this.mainWindow.webContents.send('meeting-ended', meeting);
    }
  }

  /**
   * Notify renderer that meeting changed
   */
  private notifyMeetingChanged(meeting: MeetingInfo) {
    console.log('[MeetingDetector] Meeting changed:', meeting);

    if (this.mainWindow) {
      this.mainWindow.webContents.send('meeting-changed', meeting);
    }
  }

  /**
   * Get current meeting info
   */
  getCurrentMeeting(): MeetingInfo | null {
    return this.currentMeeting;
  }

  /**
   * Enable/disable detector
   */
  setEnabled(enabled: boolean) {
    this.config.enabled = enabled;

    if (enabled && !this.pollInterval) {
      this.start();
    } else if (!enabled && this.pollInterval) {
      this.stop();
    }
  }
}

/**
 * Window info from OS
 */
interface WindowInfo {
  processName: string;
  windowTitle: string;
}

// Singleton instance
export const meetingDetector = new MeetingDetector();
