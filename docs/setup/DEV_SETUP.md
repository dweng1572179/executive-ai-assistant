# Developer Setup - Quick Start

**For running the app directly from VSCode**

---

## ⚡ 3-Minute Setup

### 1. Install Dependencies

```bash
cd electron-hud
npm install
```

### 2. Configure Environment

Copy the example file and add your Google OAuth credentials:

```bash
cp .env.example .env
```

Then edit `.env` and fill in:
```env
GOOGLE_CLIENT_ID=your_actual_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_actual_client_secret
```

**Note**: Since you already have these credentials, just paste them in!

### 3. Run the App

**Option A: Development Mode (with hot reload)**
```bash
npm run dev
```

This starts:
- Vite dev server at `http://localhost:5173`
- Electron app with auto-reload on code changes

**Option B: Production Mode**
```bash
npm start
```

This builds and runs the production version.

---

## 🔧 VSCode Integration

### Recommended Extensions

- **ESLint** - Code linting
- **Prettier** - Code formatting
- **TypeScript** - Enhanced TypeScript support

### VSCode Tasks

Create `.vscode/tasks.json`:

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Run Dev",
      "type": "npm",
      "script": "dev",
      "path": "electron-hud/",
      "problemMatcher": [],
      "presentation": {
        "reveal": "always",
        "panel": "new"
      }
    },
    {
      "label": "Build",
      "type": "npm",
      "script": "build",
      "path": "electron-hud/",
      "problemMatcher": ["$tsc"],
      "group": {
        "kind": "build",
        "isDefault": true
      }
    }
  ]
}
```

Then press `Cmd+Shift+B` to build, or `Cmd+Shift+P` → "Run Task" → "Run Dev"

### VSCode Launch Configuration

Create `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug Electron Main",
      "type": "node",
      "request": "launch",
      "cwd": "${workspaceFolder}/electron-hud",
      "runtimeExecutable": "${workspaceFolder}/electron-hud/node_modules/.bin/electron",
      "runtimeArgs": ["."],
      "outputCapture": "std",
      "sourceMaps": true,
      "resolveSourceMapLocations": [
        "${workspaceFolder}/electron-hud/**",
        "!**/node_modules/**"
      ]
    }
  ]
}
```

Then press `F5` to debug the Electron main process.

---

## 🧪 Testing Your Setup

1. **Start the app**:
   ```bash
   npm run dev
   ```

2. **Check the HUD appears** - You should see a compact overlay in the top-right corner

3. **Open DevTools** - `Cmd+Option+I` (macOS) or `Ctrl+Shift+I` (Windows/Linux)

4. **Test OAuth** - Click "Connect Gmail" and verify the OAuth flow works

5. **Check Feature Flags** - Open Settings → Feature Flags panel

---

## 🐛 Common Issues

### "Cannot find module" errors
```bash
cd electron-hud
rm -rf node_modules package-lock.json
npm install
```

### Port 5173 already in use
```bash
# Kill the process using port 5173
lsof -ti:5173 | xargs kill
```

### OAuth redirect fails
- Verify redirect URI in Google Cloud Console: `http://localhost:5173/oauth/callback`
- Check `.env` file exists and has correct credentials

### Build fails
```bash
# Clear build cache
rm -rf electron-hud/dist electron-hud/dist-electron
npm run build
```

---

## 📂 Project Structure

```
executive-ai-assistant/
├── electron-hud/
│   ├── src/
│   │   ├── main/           # Electron main process
│   │   │   ├── main.ts
│   │   │   └── meetingDetector.ts
│   │   └── renderer/       # React app
│   │       ├── components/ # UI components
│   │       ├── services/   # Business logic
│   │       ├── hooks/      # React hooks
│   │       └── App.tsx
│   ├── .env               # Your credentials (gitignored)
│   ├── package.json
│   └── vite.config.ts
├── setup.sh               # Automated setup script
├── API_SETUP.md          # OAuth setup guide
└── DEPLOYMENT.md         # Build & distribution guide
```

---

## 🚀 Next Steps After Setup

1. **Explore the codebase** - Start with `src/renderer/App.tsx`
2. **Enable features** - Use the Feature Flags panel to test different features
3. **Test OAuth flows** - Connect Gmail and Calendar
4. **Try meeting detection** - Open Zoom/Meet and see the HUD react
5. **Check the services** - Review `src/renderer/services/` for business logic

---

## 🔥 Hot Reload Development

When running `npm run dev`:
- Changes to `.tsx/.ts` files auto-reload
- Changes to main process require manual restart
- Vite HMR handles UI updates instantly

Press `Cmd+R` to reload the renderer, or `Cmd+Shift+R` for full reload.

---

## 📝 Making Changes

### Adding a new feature
1. Add feature flag to `services/config/FeatureFlagsService.ts`
2. Create service in `services/`
3. Add UI in `components/`
4. Use `useFeatureFlag()` hook to gate the feature

### Debugging
- Renderer: Chrome DevTools (`Cmd+Option+I`)
- Main process: VSCode debugger or `console.log()`
- IPC: Check both main and renderer logs

---

**You're all set!** Run `npm run dev` from the `electron-hud` directory and start coding. 🎉
