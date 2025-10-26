# Persistent UI Overlay - User Guide

## Overview

The Executive AI Assistant Overlay is an always-on-top desktop application that provides:
- **Persistent notification window** - Always visible on your desktop
- **System tray integration** - Quick access from menu bar/taskbar
- **Native notifications** - OS-level alerts for urgent emails
- **Auto-start on login** - Launches automatically when you log in
- **Offline mode** - Works even when Flask backend is temporarily unavailable
- **Cross-platform** - Works on macOS, Windows, and Linux

---

## Installation

### Prerequisites

1. **Node.js 18+** - [Download from nodejs.org](https://nodejs.org/)
2. **Python 3.9+** - Should already be installed for Flask backend
3. **Flask backend** - Must be running for full functionality

### Installing Dependencies

```bash
# Navigate to overlay directory
cd src/overlay

# Install Electron and dependencies
npm install
```

This will install:
- Electron 28.0
- electron-store (persistent settings)
- auto-launch (auto-start functionality)
- electron-builder (for packaging)

---

## Running the Overlay

### Option 1: Using the start script (Recommended)

```bash
./scripts/start_overlay.sh
```

This script will:
- Check for Node.js and npm
- Install dependencies if needed
- Verify Flask backend is running
- Launch the overlay application

### Option 2: Manual start

```bash
cd src/overlay
npm start
```

### Option 3: Development mode

```bash
cd src/overlay
NODE_ENV=development npm start
```

This opens DevTools for debugging.

---

## Features

### 1. Always-On-Top Window

The overlay stays on top of other windows, providing constant visibility to:
- Urgent email count
- Time-sensitive emails count
- Approval-needed count
- Recent urgent emails (up to 5)
- Upcoming events (next 3)

**Window Size:** 400×600 pixels (resizable)

### 2. System Tray Integration

Right-click the tray icon for quick access to:
- **Show/Hide** - Toggle window visibility
- **Position** - Top-left, top-right, bottom-left, bottom-right
- **Start at Login** - Enable/disable auto-start
- **Show Notifications** - Toggle native notifications
- **Minimize to Tray** - Close button minimizes instead of quits
- **Quit** - Completely exit the application

### 3. Native Notifications

Receive OS-level notifications for:
- New urgent emails
- Time-sensitive emails
- Meeting reminders (when integrated with calendar)

Click notification to open the overlay window.

### 4. Settings

Click the ⚙️ button in the title bar to configure:

**Window Position:**
- Top Left
- Top Right (default)
- Bottom Left
- Bottom Right

**Behavior:**
- ✅ Start at login
- ✅ Show notifications
- ✅ Minimize to tray

**API Settings:**
- Flask backend URL (default: http://localhost:5000)

### 5. Auto-Refresh

The overlay automatically refreshes data every 2 minutes:
- Email counts
- Recent emails
- Upcoming events

Click 🔄 to manually refresh.

### 6. Quick Actions

- **🌐 Open Dashboard** - Opens full web dashboard in default browser

---

## Building Standalone Apps

Create distributable packages for different platforms:

### macOS

```bash
cd src/overlay
npm run build:mac
```

Creates:
- `dist/Executive AI Assistant-1.0.0.dmg` - Installer
- `dist/Executive AI Assistant-1.0.0-mac.zip` - Portable app

### Windows

```bash
cd src/overlay
npm run build:win
```

Creates:
- `dist/Executive AI Assistant Setup 1.0.0.exe` - Installer
- `dist/Executive AI Assistant 1.0.0.exe` - Portable app

### Linux

```bash
cd src/overlay
npm run build:linux
```

Creates:
- `dist/Executive AI Assistant-1.0.0.AppImage` - Portable app
- `dist/executive-ai-assistant_1.0.0_amd64.deb` - Debian package

---

## Architecture

```
src/overlay/
├── package.json           # Electron project config
├── main/
│   ├── main.js           # Electron main process
│   └── preload.js        # Secure bridge (contextBridge)
├── renderer/
│   ├── index.html        # Overlay UI
│   ├── styles.css        # Compact styles
│   └── app.js            # Renderer logic + API calls
└── assets/
    ├── icon.icns         # macOS icon
    ├── icon.ico          # Windows icon
    └── icon.png          # Linux icon
```

**Main Process (main.js):**
- Creates overlay window
- Manages system tray
- Handles auto-start
- Sends native notifications
- Stores user preferences

**Renderer Process (app.js):**
- Fetches data from Flask API
- Updates UI
- Handles user interactions
- Communicates with main process via IPC

**Preload Script (preload.js):**
- Secure bridge using contextBridge
- Exposes only specific IPC channels
- Prevents direct Node.js access from renderer

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| Cmd/Ctrl + W | Close/hide window |
| Cmd/Ctrl + M | Minimize window |
| Cmd/Ctrl + R | Refresh data |
| Cmd/Ctrl + , | Open settings |

---

## Configuration

Settings are stored in:
- **macOS:** `~/Library/Application Support/executive-ai-assistant-overlay/config.json`
- **Windows:** `%APPDATA%\executive-ai-assistant-overlay\config.json`
- **Linux:** `~/.config/executive-ai-assistant-overlay/config.json`

Default settings:
```json
{
  "position": "top-right",
  "autoStart": false,
  "minimizeToTray": true,
  "showNotifications": true,
  "apiUrl": "http://localhost:5000"
}
```

---

## Troubleshooting

### Overlay won't start

**Check Node.js:**
```bash
node --version  # Should be 18.0.0 or higher
npm --version   # Should be 9.0.0 or higher
```

**Reinstall dependencies:**
```bash
cd src/overlay
rm -rf node_modules package-lock.json
npm install
```

### Can't connect to Flask backend

- Verify Flask is running: `curl http://localhost:5000/api/health`
- Check API URL in settings
- Look for firewall blocking localhost:5000

### Auto-start not working

**macOS:**
- Check System Preferences → Users & Groups → Login Items
- App may need "Full Disk Access" in Security & Privacy

**Windows:**
- Check Task Manager → Startup tab
- Look for "Executive AI Assistant"

**Linux:**
- Check `~/.config/autostart/executive-ai-assistant.desktop`
- May need to grant execute permissions

### Notifications not showing

**macOS:**
- System Preferences → Notifications → Executive AI Assistant → Allow Notifications

**Windows:**
- Settings → System → Notifications → Executive AI Assistant → On

**Linux:**
- Depends on desktop environment (GNOME, KDE, etc.)

### High CPU/Memory usage

- Check for stale refresh intervals
- Restart the overlay application
- Update to latest Electron version

---

## Development

### Running in development mode

```bash
cd src/overlay
NODE_ENV=development npm start
```

This enables:
- DevTools automatically opened
- Detailed error logs
- Hot reload (requires additional setup)

### Debugging

**Main process:**
```bash
cd src/overlay
node --inspect-brk node_modules/electron/cli.js .
```

Then attach Chrome DevTools to `chrome://inspect`

**Renderer process:**
- DevTools automatically available in development mode
- Or press Cmd/Ctrl + Shift + I in the overlay window

### Building for distribution

```bash
# Build for current platform
npm run build

# Build for all platforms (requires cross-platform build tools)
npm run build:mac
npm run build:win
npm run build:linux
```

---

## Security Considerations

- **Context Isolation**: Enabled by default
- **Node Integration**: Disabled in renderer
- **Remote Module**: Disabled
- **Context Bridge**: Used for secure IPC
- **CSP**: Content Security Policy recommended for production

---

## Comparison: Overlay vs. Web Dashboard

| Feature | Overlay | Dashboard |
|---------|---------|-----------|
| Always visible | ✅ Yes | ❌ No |
| System tray | ✅ Yes | ❌ No |
| Native notifications | ✅ Yes | 🟡 Browser only |
| Auto-start | ✅ Yes | ❌ No |
| Full email list | ❌ No | ✅ Yes |
| AI drafting | ❌ No | ✅ Yes |
| Calendar view | 🟡 Limited | ✅ Full |
| Offline mode | 🟡 Partial | ❌ No |
| Resource usage | 🟡 ~100MB | 🟢 ~20MB |

**Recommendation:** Use both!
- Overlay for quick glances and notifications
- Dashboard for detailed work and AI drafting

---

## Future Enhancements

Planned for future versions:
- [ ] AI draft generation in overlay
- [ ] Reply directly from overlay
- [ ] Customizable themes
- [ ] Multiple account support
- [ ] Offline mode with local caching
- [ ] Widget-style minimal mode
- [ ] Keyboard-only navigation
- [ ] Global keyboard shortcuts

---

## Feedback

Found a bug or have a feature request?
Open an issue on the GitHub repository.
