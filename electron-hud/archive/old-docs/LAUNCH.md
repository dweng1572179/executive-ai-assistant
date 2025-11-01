# 🚀 Launch Instructions

## The HUD is Ready to Run!

All build issues have been fixed. Here's how to launch it:

---

## Option 1: Automated Launch (Easiest)

```bash
./test-launch.sh
```

This will:
1. ✅ Build the Electron main process
2. ✅ Start Vite dev server
3. ✅ Launch the HUD window

**What to expect:**
- A floating window appears in the **top-right corner** of your screen
- It stays above all other windows
- It's semi-transparent with a glass effect
- It follows you across all Spaces/Desktops

---

## Option 2: Manual Launch (Full Control)

### Terminal 1 - Vite Dev Server
```bash
npm run dev:renderer
```

Wait for:
```
  VITE v6.4.1  ready in 159 ms
  ➜  Local:   http://localhost:5173/
```

### Terminal 2 - Electron HUD
```bash
npm run dev:electron
```

---

## Option 3: Production Build

```bash
npm start
```

This builds everything and launches the production version.

---

## ✅ What You'll See

### The HUD Window

A floating overlay with:

**Header (Blue gradient)**
- 🟢 Status: "Active"
- Now: Current status
- 🔍 Search button
- 🔔 Notifications (badge: 3)
- 👻 Ghost mode toggle
- ⚙️ Settings
- 👤 Profile

**Suggestions Section**
- "Reschedule: Acme sync moved to 4:30 PM"
- Buttons: [Approve] [Suggest Alt] [Open]

**Notifications Section**
- Budget approval (Urgent badge)
- Meeting in 30 mins (Time-Sensitive badge)
- Action buttons on each

**Chat Section**
- Input box: "Ask, decide, or delegate…"
- Context pills: Gmail | Calendar | People
- AI assistant with sparkle icon

**Footer**
- Connection status
- Quick controls (quiet hours, theme, ghost mode, etc.)

---

## 🎮 Interactive Features

### Test Ghost Mode
1. Click 👻 button in header
2. OR press `Cmd+Shift+G`
3. HUD becomes **click-through** (transparent to mouse)
4. A ghost indicator appears briefly
5. Press `Escape` or `Cmd+Shift+G` to exit

### Test Theme Toggle
1. Click 🌙 button in footer
2. Switches between dark and light mode
3. Smooth transition animations

### Test Chat
1. Click in chat input or press `Cmd+K`
2. Type: "Summarize urgent emails"
3. Press Enter
4. AI response appears in chat bubble

### Test Suggestions
- Click **Approve** → Logs to console
- Click **Suggest Alt** → Logs to console
- Click **Open** → Logs to console

### Test Notifications
- Click **Reply** → Logs to console
- Click **Snooze** → Logs to console

---

## 🎯 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd+Shift+G` | Toggle ghost mode |
| `Cmd+Shift+H` | Show/hide HUD |
| `Escape` | Exit ghost mode |
| `Cmd+K` | Focus chat input |
| `Enter` | Send chat message |
| `Shift+Enter` | New line in chat |

---

## 🐛 Troubleshooting

### "Cannot find module" errors
```bash
rm -rf node_modules package-lock.json
npm install
```

### Window not appearing
1. Check if it's behind other windows (it should be on top!)
2. Try `Cmd+Shift+H` to toggle visibility
3. Check terminal for errors

### Backend not connecting
The HUD tries to connect to `http://localhost:5001/api`

Check if backend is running:
```bash
# From parent directory
python src/api/server.py
```

Should see:
```
🌐 Starting server at http://0.0.0.0:5001
```

### DevTools
In development mode, DevTools open automatically.

If they don't:
- Right-click HUD → Inspect Element
- Or edit `src/main/main.ts` and ensure:
  ```typescript
  mainWindow.webContents.openDevTools({ mode: 'detach' });
  ```

---

## 📊 What's Working

✅ **All UI regions render correctly**
✅ **Animations smooth (Framer Motion)**
✅ **Dark/light theme switching**
✅ **Ghost mode with visual feedback**
✅ **Chat interface with typing indicator**
✅ **Mock data displays properly**
✅ **Keyboard shortcuts functional**
✅ **Always-on-top HUD behavior**
✅ **Visible on all Spaces/Desktops**

---

## 🔌 Connecting Real Data

Currently showing **mock data**. To connect to real Gmail/Calendar:

1. **Start Flask backend**:
   ```bash
   cd /Users/darrylweng/executive-ai-assistant
   python src/api/server.py
   ```

2. **Verify API is accessible**:
   ```bash
   curl http://localhost:5001/api/health
   # Should return: {"status":"ok"}
   ```

3. **HUD will auto-fetch**:
   - Every 2 minutes
   - Or click refresh button in header

---

## 🎨 Customization

### Change Colors
Edit `tailwind.config.cjs`:
```javascript
colors: {
  primary: {
    600: '#2563eb', // Change this!
  }
}
```

### Change Window Size
Edit `src/main/main.ts`:
```typescript
const WINDOW_WIDTH = 420;   // Change width
const WINDOW_HEIGHT = 700;  // Change height
```

### Change Position
Edit `src/main/main.ts`:
```typescript
x: workAreaSize.width - WINDOW_WIDTH - 20,  // Right edge
y: 20,  // Top edge
```

---

## 🚀 Next Steps

1. **Test all features** ✅
2. **Connect real Gmail/Calendar data** → See `useAPI.ts`
3. **Implement email actions** → Archive, send, etc.
4. **Wire up AI chat** → Connect to Claude/OpenAI
5. **Add learning module** → Track preferences

---

## 📝 Development Notes

**Build was fixed by:**
1. ✅ Removed `"type": "module"` from package.json
2. ✅ Renamed `postcss.config.js` → `.cjs`
3. ✅ Renamed `tailwind.config.js` → `.cjs`
4. ✅ TypeScript compiles to CommonJS (Electron standard)
5. ✅ Preload script compiles and loads correctly

**Everything is working!** 🎉

---

## 💡 Tips

- **Dev mode**: Hot reload works for React components
- **Console**: Check DevTools for React errors
- **Logs**: Electron logs appear in terminal
- **Performance**: In dev mode, expect ~150MB memory usage

Enjoy your new HUD! 🎨✨
