import { app, BrowserWindow, globalShortcut, ipcMain, screen, shell } from 'electron';
import * as path from 'path';
import { meetingDetector } from './meetingDetector';

let mainWindow: BrowserWindow | null = null;
let overlayWindow: BrowserWindow | null = null;
let ghostMode = false;
let currentMode: 'hud' | 'dashboard' = 'dashboard'; // Dashboard is now default

const HUD_WIDTH = 420;
const HUD_HEIGHT = 600;
const OVERLAY_BUTTON_SIZE = 80; // Collapsed state - just the button
const OVERLAY_PANEL_WIDTH = 420; // Expanded state - panel width (wider to prevent cutoff)
const OVERLAY_PANEL_HEIGHT = 650; // Expanded state - panel height

function createWindow() {
  const display = screen.getPrimaryDisplay();
  const { workAreaSize } = display;

  // Create window in Dashboard mode (full-size, normal window)
  mainWindow = new BrowserWindow({
    width: workAreaSize.width,
    height: workAreaSize.height,
    x: 0,
    y: 0,
    frame: true, // Show title bar for Dashboard
    transparent: false,
    alwaysOnTop: false,
    skipTaskbar: false,
    resizable: true,
    minimizable: true,
    maximizable: true,
    hasShadow: true,
    backgroundColor: '#ffffff',
    title: 'Executive AI Assistant',
    show: false, // Don't show immediately - prevents flash and unwanted focus
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  // Dashboard is the main app - show it on startup
  mainWindow.maximize();
  mainWindow.show();

  // Load renderer
  if (process.env.NODE_ENV === 'development') {
    mainWindow.loadURL('http://localhost:5173');
    // REMOVED: Auto-open devtools (use Cmd+Shift+I or View menu to open manually)
    // mainWindow.webContents.openDevTools({ mode: 'detach' });
  } else {
    mainWindow.loadFile(path.join(__dirname, '../renderer/index.html'));
  }

  // FIXED: Overlay should be ALWAYS visible (independent of Dashboard)
  // User should be able to use both Dashboard AND Overlay simultaneously
  mainWindow.on('show', () => {
    console.log('📊 Dashboard shown');
    // Overlay stays visible
  });

  mainWindow.on('focus', () => {
    console.log('📊 Dashboard focused');
    // Overlay stays visible
  });

  mainWindow.on('hide', () => {
    console.log('📊 Dashboard hidden');
    // Overlay stays visible
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

function createOverlayWindow() {
  const display = screen.getPrimaryDisplay();
  const { workAreaSize } = display;

  // Start with TINY size (just the button) to avoid blocking screen
  overlayWindow = new BrowserWindow({
    width: OVERLAY_BUTTON_SIZE,
    height: OVERLAY_BUTTON_SIZE,
    x: workAreaSize.width - OVERLAY_BUTTON_SIZE - 20,
    y: 20,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    minimizable: false,
    maximizable: false,
    closable: false,
    hasShadow: true,
    focusable: true, // FIXED: Make clickable
    acceptFirstMouse: true,
    show: false,
    parent: undefined, // No parent - completely independent window
    type: 'panel', // Use panel type to avoid app activation on macOS
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
      backgroundThrottling: false,
    },
  });

  // Set window level to float above EVERYTHING (including fullscreen apps)
  // Use 'screen-saver' level which is the highest on macOS
  overlayWindow.setAlwaysOnTop(true, 'screen-saver');
  overlayWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });

  // FIXED: Removed setIgnoreMouseEvents - button needs to be clickable!

  // Additional macOS-specific settings for window level
  if (process.platform === 'darwin') {
    // Ensure the window stays on top even when other apps are focused
    overlayWindow.setWindowButtonVisibility(false);
  }

  // Load overlay page
  if (process.env.NODE_ENV === 'development') {
    overlayWindow.loadURL('http://localhost:5173/#/overlay');
  } else {
    overlayWindow.loadFile(path.join(__dirname, '../renderer/index.html'), { hash: 'overlay' });
  }

  // FIXED: Overlay is ALWAYS visible (independent window)
  overlayWindow.once('ready-to-show', () => {
    overlayWindow?.show();
    console.log('🎯 Overlay window ready and ALWAYS visible');
  });

  // FIXED: Allow overlay to receive focus so user can interact with it
  // (Removed auto-blur - user needs to be able to click and type)

  // Prevent overlay clicks from activating the app
  overlayWindow.webContents.on('before-input-event', (event, input) => {
    // Allow all input but prevent app activation
    // The 'panel' type should handle this, but double-check
  });

  overlayWindow.on('closed', () => {
    overlayWindow = null;
  });

  console.log('🎯 Overlay window created (system-wide HUD)');
}

function setupGlobalShortcuts() {
  // Cmd+Shift+D: Show Dashboard (main window)
  globalShortcut.register('CommandOrControl+Shift+D', () => {
    if (mainWindow) {
      if (mainWindow.isVisible()) {
        mainWindow.hide();
      } else {
        mainWindow.show();
        mainWindow.focus();
      }
    }
  });

  // Cmd+Shift+H: Toggle between Dashboard and HUD mode (for legacy/debugging)
  globalShortcut.register('CommandOrControl+Shift+H', () => {
    if (currentMode === 'dashboard') {
      setViewMode('hud');
    } else {
      setViewMode('dashboard');
    }
  });

  // Cmd+Shift+M: Minimize/Show window
  globalShortcut.register('CommandOrControl+Shift+M', () => {
    if (mainWindow) {
      if (mainWindow.isVisible()) {
        mainWindow.minimize();
      } else {
        mainWindow.show();
        mainWindow.restore();
      }
    }
  });

  // Cmd+Shift+I: Toggle Developer Tools (only when you need them)
  globalShortcut.register('CommandOrControl+Shift+I', () => {
    if (mainWindow) {
      if (mainWindow.webContents.isDevToolsOpened()) {
        mainWindow.webContents.closeDevTools();
        console.log('🔧 DevTools closed');
      } else {
        mainWindow.webContents.openDevTools({ mode: 'detach' });
        console.log('🔧 DevTools opened');
      }
    }
  });
}

function toggleGhostMode() {
  setGhostMode(!ghostMode);
}

function setGhostMode(enabled: boolean) {
  ghostMode = enabled;

  if (mainWindow) {
    mainWindow.setIgnoreMouseEvents(enabled, { forward: true });
    mainWindow.webContents.send('ghost-mode-changed', enabled);
  }

  console.log(`Ghost mode: ${enabled ? 'ON' : 'OFF'}`);
}

function setViewMode(mode: 'hud' | 'dashboard') {
  if (!mainWindow) return;

  currentMode = mode;
  const display = screen.getPrimaryDisplay();
  const { workAreaSize } = display;

  if (mode === 'dashboard') {
    // Dashboard mode: Full-size professional window
    mainWindow.setBackgroundColor('#ffffff');
    mainWindow.setAlwaysOnTop(false);
    mainWindow.setVisibleOnAllWorkspaces(false);
    mainWindow.setSkipTaskbar(false);
    mainWindow.maximize();
    console.log('📊 Dashboard Mode: Full-size window with notification sidebar');
  } else {
    // HUD mode (legacy): Small overlay in top-right for debugging
    mainWindow.unmaximize();
    mainWindow.setSize(HUD_WIDTH, HUD_HEIGHT);
    mainWindow.setPosition(workAreaSize.width - HUD_WIDTH - 20, 20);
    mainWindow.setBackgroundColor('#f0f0f0');
    mainWindow.setAlwaysOnTop(true, 'floating', 1);
    mainWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
    mainWindow.setSkipTaskbar(true);
    console.log('🎯 HUD Mode (Legacy): Small overlay - press Cmd+Shift+H to return to Dashboard');
  }
}

// IPC handlers
function setupIPC() {
  ipcMain.handle('get-ghost-mode', () => ghostMode);

  ipcMain.handle('set-ghost-mode', (_event, enabled: boolean) => {
    setGhostMode(enabled);
    return ghostMode;
  });

  ipcMain.handle('get-window-position', () => {
    if (!mainWindow) return null;
    const bounds = mainWindow.getBounds();
    return { x: bounds.x, y: bounds.y };
  });

  ipcMain.handle('set-window-position', (_event, x: number, y: number) => {
    if (mainWindow) {
      mainWindow.setPosition(x, y);
    }
  });

  ipcMain.handle('minimize-window', () => {
    if (mainWindow) {
      mainWindow.hide();
    }
  });

  ipcMain.handle('quit-app', () => {
    app.quit();
  });

  ipcMain.handle('set-view-mode', (_event, mode: 'hud' | 'dashboard') => {
    setViewMode(mode);
    return currentMode;
  });

  // Show dashboard explicitly (from overlay or other triggers)
  ipcMain.handle('show-dashboard', () => {
    if (mainWindow) {
      mainWindow.show();
      mainWindow.focus();
      return true;
    }
    return false;
  });

  // Hide dashboard explicitly
  ipcMain.handle('hide-dashboard', () => {
    if (mainWindow) {
      mainWindow.hide();
      return true;
    }
    return false;
  });

  // Meeting detector IPC handlers
  ipcMain.handle('get-current-meeting', () => {
    return meetingDetector.getCurrentMeeting();
  });

  ipcMain.handle('set-meeting-detection-enabled', (_event, enabled: boolean) => {
    meetingDetector.setEnabled(enabled);
    return enabled;
  });

  // Overlay window IPC handlers
  ipcMain.handle('resize-overlay', (_event, expanded: boolean) => {
    if (!overlayWindow || overlayWindow.isDestroyed()) return;

    const display = screen.getPrimaryDisplay();
    const { workAreaSize } = display;

    if (expanded) {
      // EXPANDED: Resize to panel size
      const newWidth = OVERLAY_PANEL_WIDTH;
      const newHeight = Math.min(OVERLAY_PANEL_HEIGHT, workAreaSize.height - 40);
      const newX = workAreaSize.width - newWidth - 20;
      const newY = 20;

      // FIX: Disable Electron animation (false) - let React/Framer Motion handle it
      // This prevents animation conflict and flicker
      overlayWindow.setBounds({
        x: newX,
        y: newY,
        width: newWidth,
        height: newHeight,
      }, false); // animate = false (React handles animation)

      console.log(`📏 Overlay EXPANDED: ${newWidth}x${newHeight}`);
    } else {
      // COLLAPSED: Resize to button size
      const newX = workAreaSize.width - OVERLAY_BUTTON_SIZE - 20;
      const newY = 20;

      // FIX: Disable Electron animation (false) - let React/Framer Motion handle it
      overlayWindow.setBounds({
        x: newX,
        y: newY,
        width: OVERLAY_BUTTON_SIZE,
        height: OVERLAY_BUTTON_SIZE,
      }, false); // animate = false (React handles animation)

      console.log(`📏 Overlay COLLAPSED: ${OVERLAY_BUTTON_SIZE}x${OVERLAY_BUTTON_SIZE}`);
    }
  });

  ipcMain.handle('show-overlay', (_event, notifications: any[]) => {
    if (overlayWindow) {
      overlayWindow.webContents.send('notifications-updated', notifications);
      overlayWindow.show();
      return true;
    }
    return false;
  });

  ipcMain.handle('hide-overlay', () => {
    if (overlayWindow) {
      overlayWindow.hide();
      return true;
    }
    return false;
  });

  ipcMain.handle('update-overlay-notifications', (_event, notifications: any[]) => {
    if (overlayWindow) {
      overlayWindow.webContents.send('notifications-updated', notifications);
      if (notifications.length > 0) {
        overlayWindow.show();
      } else {
        overlayWindow.hide();
      }
      return true;
    }
    return false;
  });

  // Open external URLs in default browser (respects existing sessions)
  ipcMain.handle('open-external', async (_event, url: string) => {
    await shell.openExternal(url);
  });
}

// Configure app BEFORE ready
// Set app name for proper userData path (fixes IndexedDB issues)
app.setName('Executive AI Assistant');

// App lifecycle
app.whenReady().then(() => {
  // Log userData path for debugging
  console.log('[App] userData path:', app.getPath('userData'));

  createWindow();
  createOverlayWindow(); // Create system-wide notification overlay
  setupGlobalShortcuts();
  setupIPC();

  // Start meeting detection
  if (mainWindow) {
    meetingDetector.setMainWindow(mainWindow);
    meetingDetector.start();
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
      createOverlayWindow();
    }
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
  meetingDetector.stop();
});

// Log startup
console.log('🚀 Executive AI Assistant');
console.log('✅ Dashboard: Main app window (opens on startup)');
console.log('✅ Notification overlay: Independent floating window (always on top)');
console.log('✅ Overlay clicks do NOT activate dashboard (panel mode)');
console.log('✅ Keyboard shortcuts:');
console.log('   - Cmd+Shift+D: Toggle Dashboard visibility');
console.log('   - Cmd+Shift+H: Toggle HUD mode (legacy)');
console.log('   - Cmd+Shift+M: Minimize/restore window');
console.log('   - Cmd+Shift+I: Toggle Developer Tools');
console.log('   - Cmd+Q: Quit application');
