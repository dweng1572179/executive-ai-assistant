# Quick Start Guide

## 1. Install Dependencies (One Time)

```bash
cd /Users/darrylweng/executive-ai-assistant/electron-hud
npm install
```

## 2. Start the Backend (Terminal 1)

The HUD needs the Python Flask backend running:

```bash
cd /Users/darrylweng/executive-ai-assistant
python src/api/server.py
```

Wait for:
```
🌐 Starting server at http://0.0.0.0:5001
```

## 3. Start the HUD (Terminal 2)

### Development Mode (with hot reload)

```bash
cd /Users/darrylweng/executive-ai-assistant/electron-hud
npm run dev
```

This will:
1. Start Vite dev server on port 5173
2. Launch Electron HUD window

### Production Mode

```bash
cd /Users/darrylweng/executive-ai-assistant/electron-hud
npm start
```

This builds everything and launches the app.

## What You'll See

A floating HUD window in the top-right corner with:

✅ **Header**: Status indicator, search, notifications, settings
✅ **Suggestions**: AI recommendations with action buttons
✅ **Notifications**: Priority-based cards (Urgent/Time-Sensitive/Approval)
✅ **Chat**: Inline assistant for natural language commands
✅ **Footer**: Quick controls (ghost mode, theme, quiet hours)

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd+Shift+G` | Toggle ghost mode (click-through) |
| `Cmd+Shift+H` | Show/hide HUD |
| `Escape` | Exit ghost mode |
| `Cmd+K` | Focus chat input |

## Testing Ghost Mode

1. Click the 👻 button in header OR press `Cmd+Shift+G`
2. HUD becomes click-through (you can interact with apps behind it)
3. Press `Escape` or `Cmd+Shift+G` again to exit

## Testing Features

### 1. Suggestions
- Should show mock reschedule suggestion
- Click "Approve", "Suggest Alt", or "Open" buttons

### 2. Notifications
- Shows urgent and time-sensitive items
- Priority badges with colors
- Action buttons (Reply, Reschedule, Snooze, Archive)

### 3. Chat
- Type a message and press Enter
- Simulated AI response appears
- Context pills show active integrations (Gmail/Calendar/People)

### 4. Theme Toggle
- Click moon/sun icon in footer
- Switches between dark and light mode
- Auto-detects system preference on startup

## Connecting Real Data

Currently showing **mock data**. To connect to your Gmail/Calendar:

1. Ensure Flask backend is running and connected to Gmail/Calendar
2. Check `http://localhost:5001/api/health` returns `{"status": "ok"}`
3. The HUD will auto-fetch data every 2 minutes
4. Or click refresh button in header

## Troubleshooting

### "Cannot find module" errors
```bash
cd electron-hud
rm -rf node_modules package-lock.json
npm install
```

### Backend not connecting
```bash
# Check backend is running
curl http://localhost:5001/api/health

# Should return: {"status":"ok"}
```

### HUD not showing
- Check for errors in terminal
- Try `Cmd+Shift+H` to toggle visibility
- Check if another instance is running

### Ghost mode stuck
- Press `Escape`
- Or press `Cmd+Shift+G`

## Next Steps

1. **Connect real data**: Wire up API hooks to Gmail/Calendar backend
2. **Implement actions**: Email replies, calendar reschedule
3. **Add learning**: Track user preferences
4. **Add notifications**: System notifications for urgent items
5. **E2E tests**: Add Playwright tests

## Development Tips

- **Hot reload**: Changes to renderer code auto-refresh
- **DevTools**: Automatically opens in development mode
- **Logs**: Check terminal for React errors and API calls
- **Inspect**: Right-click HUD → Inspect Element

Enjoy your new HUD! 🚀
