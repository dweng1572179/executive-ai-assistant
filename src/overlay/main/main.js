/**
 * Executive AI Assistant - Electron Main Process
 *
 * Creates persistent overlay window with system tray integration
 */

const { app, BrowserWindow, Tray, Menu, nativeImage, ipcMain, Notification, screen } = require('electron');
const path = require('path');
const Store = require('electron-store');
const AutoLaunch = require('auto-launch');

// Load native macOS overlay module (if available)
let nativeOverlay = null;
try {
  if (process.platform === 'darwin') {
    nativeOverlay = require('../native-macos');
    console.log('✓ Native macOS overlay module loaded');
  }
} catch (err) {
  console.log('⚠️  Native overlay not available:', err.message);
}

// Initialize persistent store for settings
const store = new Store({
  defaults: {
    position: 'top-right',
    autoStart: false,
    minimizeToTray: true,
    showNotifications: true,
    apiUrl: 'http://localhost:5001',
    ghostMode: false,  // Click-through mode
    hideFromDock: true  // Hide from Dock/App Switcher on macOS
  }
});

// Global references
let mainWindow = null;
let tray = null;
let autoLauncher = null;

// Initialize auto-launch
autoLauncher = new AutoLaunch({
  name: 'Executive AI Assistant',
  path: app.getPath('exe')
});

/**
 * Create the overlay window
 */
function createWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  const position = store.get('position');

  // Calculate window position based on preference
  let x, y;
  const windowWidth = 400;
  const windowHeight = 600;

  switch (position) {
    case 'top-left':
      x = 20;
      y = 20;
      break;
    case 'top-right':
      x = width - windowWidth - 20;
      y = 20;
      break;
    case 'bottom-left':
      x = 20;
      y = height - windowHeight - 20;
      break;
    case 'bottom-right':
      x = width - windowWidth - 20;
      y = height - windowHeight - 20;
      break;
    default:
      x = width - windowWidth - 20;
      y = 20;
  }

  mainWindow = new BrowserWindow({
    width: windowWidth,
    height: windowHeight,
    x: x,
    y: y,
    alwaysOnTop: true,
    frame: false,
    transparent: false,
    resizable: true,
    skipTaskbar: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    }
  });

  // Load the overlay UI
  mainWindow.loadFile(path.join(__dirname, '../renderer/index.html'));

  // Apply native macOS overlay behavior
  if (nativeOverlay && nativeOverlay.isAvailable()) {
    mainWindow.once('ready-to-show', () => {
      const windowId = mainWindow.getNativeWindowHandle().readInt32LE(0);

      // Configure window to appear on all Spaces
      if (nativeOverlay.configureOverlayWindow(windowId)) {
        console.log('✓ Overlay configured for all Spaces');
      }

      // Hide from Dock if enabled
      if (store.get('hideFromDock')) {
        nativeOverlay.setAccessoryMode(true);
        console.log('✓ Hidden from Dock and App Switcher');
      }

      // Apply ghost mode if enabled
      if (store.get('ghostMode')) {
        nativeOverlay.setGhostMode(windowId, true);
        console.log('✓ Ghost mode enabled');
      }
    });
  }

  // Open DevTools in development
  if (process.env.NODE_ENV === 'development') {
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }

  // Handle window close
  mainWindow.on('close', (event) => {
    if (store.get('minimizeToTray')) {
      event.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  return mainWindow;
}

/**
 * Create system tray icon and menu
 */
function createTray() {
  // Create tray icon (use a simple colored square for demo)
  const icon = nativeImage.createFromDataURL(
    'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAABHNCSVQICAgIfAhkiAAAAAlwSFlzAAAA7AAAAOwBeShxvQAAABl0RVh0U29mdHdhcmUAd3d3Lmlua3NjYXBlLm9yZ5vuPBoAAAETSURBVFiF7ZYxTsNAEEXfOBJSRIGEKLiCuQQlZ+AKXIAzUHIJjkBJR0GBEAUSBRJCQoqVLY9kx7u2d+2w0pdW3p3Z/W92xrsBGIY5J9YA7gE8A3gC8ArgBsAagEVuY48AvgF8A/gC8A7gGsBVCvwSwBeArwQfTR+pLBP4KIDPAvhZAC9zQTYAvhPg2wBepvRmAP4B/E3w7QAvU3ozAb8H8JHgfwC8TOmZAH8K4E8BfNJvRQAf1YdnAfwswEfTRwIflYdnAXxUHp4F8FF5eBbAy5SeJYAvBPCFAF6m9CwBfC6AzwXwMqVnCeBLAXwpgJcpPZkSsBTAlwJ4mdKTKQFLAXwpgJcpPVkTKAXwpQBepvRkTaAUwJcCeJnSY5jhL/IPD7Jn7qv9AAAAAElFTkSuQmCC'
  );

  tray = new Tray(icon);
  tray.setToolTip('Executive AI Assistant');

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Show Assistant',
      click: () => {
        if (mainWindow) {
          mainWindow.show();
          mainWindow.focus();
        } else {
          createWindow();
        }
      }
    },
    {
      label: 'Hide',
      click: () => {
        if (mainWindow) {
          mainWindow.hide();
        }
      }
    },
    { type: 'separator' },
    {
      label: 'Preferences',
      submenu: [
        {
          label: 'Position',
          submenu: [
            {
              label: 'Top Left',
              type: 'radio',
              checked: store.get('position') === 'top-left',
              click: () => {
                store.set('position', 'top-left');
                repositionWindow();
              }
            },
            {
              label: 'Top Right',
              type: 'radio',
              checked: store.get('position') === 'top-right',
              click: () => {
                store.set('position', 'top-right');
                repositionWindow();
              }
            },
            {
              label: 'Bottom Left',
              type: 'radio',
              checked: store.get('position') === 'bottom-left',
              click: () => {
                store.set('position', 'bottom-left');
                repositionWindow();
              }
            },
            {
              label: 'Bottom Right',
              type: 'radio',
              checked: store.get('position') === 'bottom-right',
              click: () => {
                store.set('position', 'bottom-right');
                repositionWindow();
              }
            }
          ]
        },
        { type: 'separator' },
        {
          label: 'Ghost Mode (Click-Through)',
          type: 'checkbox',
          checked: store.get('ghostMode'),
          enabled: nativeOverlay && nativeOverlay.isAvailable(),
          click: (item) => {
            store.set('ghostMode', item.checked);
            if (mainWindow && nativeOverlay) {
              const windowId = mainWindow.getNativeWindowHandle().readInt32LE(0);
              nativeOverlay.setGhostMode(windowId, item.checked);
            }
          }
        },
        {
          label: 'Hide from Dock',
          type: 'checkbox',
          checked: store.get('hideFromDock'),
          enabled: nativeOverlay && nativeOverlay.isAvailable(),
          click: (item) => {
            store.set('hideFromDock', item.checked);
            if (nativeOverlay) {
              nativeOverlay.setAccessoryMode(item.checked);
            }
          }
        },
        { type: 'separator' },
        {
          label: 'Start at Login',
          type: 'checkbox',
          checked: store.get('autoStart'),
          click: async (item) => {
            store.set('autoStart', item.checked);
            if (item.checked) {
              await autoLauncher.enable();
            } else {
              await autoLauncher.disable();
            }
          }
        },
        {
          label: 'Show Notifications',
          type: 'checkbox',
          checked: store.get('showNotifications'),
          click: (item) => {
            store.set('showNotifications', item.checked);
          }
        },
        {
          label: 'Minimize to Tray',
          type: 'checkbox',
          checked: store.get('minimizeToTray'),
          click: (item) => {
            store.set('minimizeToTray', item.checked);
          }
        }
      ]
    },
    { type: 'separator' },
    {
      label: 'Quit',
      click: () => {
        app.quit();
      }
    }
  ]);

  tray.setContextMenu(contextMenu);

  // Click tray icon to toggle window
  tray.on('click', () => {
    if (mainWindow) {
      if (mainWindow.isVisible()) {
        mainWindow.hide();
      } else {
        mainWindow.show();
        mainWindow.focus();
      }
    } else {
      createWindow();
    }
  });
}

/**
 * Reposition window based on settings
 */
function repositionWindow() {
  if (!mainWindow) return;

  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  const position = store.get('position');
  const [currentWidth, currentHeight] = mainWindow.getSize();

  let x, y;
  switch (position) {
    case 'top-left':
      x = 20;
      y = 20;
      break;
    case 'top-right':
      x = width - currentWidth - 20;
      y = 20;
      break;
    case 'bottom-left':
      x = 20;
      y = height - currentHeight - 20;
      break;
    case 'bottom-right':
      x = width - currentWidth - 20;
      y = height - currentHeight - 20;
      break;
  }

  mainWindow.setPosition(x, y);
}

/**
 * Show native notification
 */
function showNotification(title, body, actions = []) {
  if (!store.get('showNotifications')) {
    return;
  }

  const notification = new Notification({
    title: title,
    body: body,
    icon: path.join(__dirname, '../assets/icon.png'),
    actions: actions
  });

  notification.show();

  notification.on('click', () => {
    if (mainWindow) {
      mainWindow.show();
      mainWindow.focus();
    }
  });

  return notification;
}

/**
 * IPC Handlers
 */

// Get settings
ipcMain.handle('get-settings', () => {
  return {
    position: store.get('position'),
    autoStart: store.get('autoStart'),
    minimizeToTray: store.get('minimizeToTray'),
    showNotifications: store.get('showNotifications'),
    apiUrl: store.get('apiUrl')
  };
});

// Update settings
ipcMain.handle('update-settings', (event, settings) => {
  Object.keys(settings).forEach(key => {
    store.set(key, settings[key]);
  });
  return true;
});

// Show notification
ipcMain.handle('show-notification', (event, { title, body, actions }) => {
  showNotification(title, body, actions);
});

// Minimize window
ipcMain.handle('minimize-window', () => {
  if (mainWindow) {
    mainWindow.minimize();
  }
});

// Close window
ipcMain.handle('close-window', () => {
  if (mainWindow) {
    if (store.get('minimizeToTray')) {
      mainWindow.hide();
    } else {
      app.quit();
    }
  }
});

// Toggle always on top
ipcMain.handle('toggle-always-on-top', () => {
  if (mainWindow) {
    const isAlwaysOnTop = mainWindow.isAlwaysOnTop();
    mainWindow.setAlwaysOnTop(!isAlwaysOnTop);
    return !isAlwaysOnTop;
  }
  return false;
});

/**
 * App lifecycle
 */

app.whenReady().then(() => {
  createTray();
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on('window-all-closed', () => {
  // On macOS, keep app running in tray even when all windows closed
  if (process.platform !== 'darwin' && !store.get('minimizeToTray')) {
    app.quit();
  }
});

// Prevent app from quitting when all windows are closed (if tray is enabled)
app.on('before-quit', () => {
  if (mainWindow) {
    mainWindow.removeAllListeners('close');
  }
});
