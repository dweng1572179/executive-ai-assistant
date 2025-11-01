# Executive AI Assistant - HUD Overlay

Modern, React-based HUD overlay for the Executive AI Assistant.

## Features

✅ **Modern UI Stack**
- React 18 + TypeScript
- Tailwind CSS for styling
- Headless UI components
- Framer Motion animations
- Lucide React icons

✅ **HUD Behavior**
- Always-on-top overlay
- Visible on all workspaces/desktops
- Transparent glass-effect design
- Ghost mode (click-through)
- Keyboard shortcuts

✅ **UI Regions** (per spec)
- **Header**: Status, Now/Next, search, notifications, profile
- **Suggestions**: AI recommendations with actions
- **Notifications**: Priority-based cards
- **Chat**: Inline assistant with context pills
- **Footer**: Quick controls and settings

✅ **Accessibility**
- Keyboard navigation
- Focus management
- Dark/light mode
- Reduced motion support

## Prerequisites

- Node.js 18+
- Python 3.10+ (for backend)
- Running Flask backend on `localhost:5001`

## Installation

```bash
# Navigate to electron-hud directory
cd electron-hud

# Install dependencies
npm install

# Build Electron preload script
npm run build:main
```

## Development

```bash
# Start development mode (hot reload)
npm run dev

# This will:
# 1. Start Vite dev server (port 5173)
# 2. Launch Electron app
```

## Production Build

```bash
# Build renderer + main process
npm run build

# Start production app
npm start
```

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd+Shift+G` | Toggle ghost mode (click-through) |
| `Cmd+Shift+H` | Show/hide HUD |
| `Escape` | Exit ghost mode |
| `Cmd+K` | Focus chat input |

## Architecture

```
electron-hud/
├── src/
│   ├── main/              # Electron main process
│   │   ├── main.ts        # Window setup, HUD config
│   │   └── preload.ts     # IPC bridge
│   └── renderer/          # React app
│       ├── components/    # UI components
│       │   ├── Header/
│       │   ├── Suggestions/
│       │   ├── Notifications/
│       │   ├── Chat/
│       │   └── Footer/
│       ├── hooks/         # Custom hooks
│       ├── utils/         # Utilities
│       └── styles/        # Global styles
├── dist/                  # Build output
├── package.json
└── vite.config.ts
```

## Connecting to Backend

The HUD connects to your Python Flask backend at `http://localhost:5001/api`.

Ensure the backend is running:

```bash
# From project root
./scripts/start_dashboard.sh
```

API endpoints used:
- `GET /api/health` - Health check
- `GET /api/emails` - Fetch categorized emails
- `GET /api/calendar/events` - Fetch calendar events
- `POST /api/chat` - Send chat messages
- `POST /api/actions` - Perform actions

## Customization

### Design Tokens

Edit `tailwind.config.js` to customize:
- Colors
- Spacing
- Border radius
- Shadows
- Typography

### Theme

Dark/light mode auto-detects system preference. Toggle via footer button.

## Troubleshooting

### HUD not always-on-top

Check Electron window config in `src/main/main.ts`:
- `alwaysOnTop: true`
- `setVisibleOnAllWorkspaces(true)`

### Backend connection failed

1. Verify Flask backend is running: `curl http://localhost:5001/api/health`
2. Check CORS is enabled in Flask
3. Check API_URL in `src/renderer/hooks/useAPI.ts`

### Ghost mode stuck

Press `Escape` or `Cmd+Shift+G` to exit.

## Next Steps

1. **Wire up real data**: Connect API hooks to components
2. **Implement actions**: Email triage, calendar ops
3. **Add learning**: Track user preferences
4. **Add tests**: E2E with Playwright
5. **Add notifications**: System notifications for urgent items

## License

MIT
