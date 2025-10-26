# Native macOS Overlay - True HUD Behavior

## What This Does

The native macOS overlay module transforms the Electron window into a **true HUD** that:

✅ **Visible on ALL Spaces** - Follows you across virtual desktops
✅ **Survives fullscreen apps** - Stays visible during presentations/videos
✅ **Hidden from Dock** - No Dock icon or Cmd+Tab appearance
✅ **Ghost/Peek modes** - Toggle between click-through and interactive
✅ **Multi-monitor support** - Handles display changes gracefully

## How to Test

### 1. Start the Flask Backend (Required)

```bash
cd /Users/darrylweng/executive-ai-assistant
./scripts/start_dashboard.sh
```

Leave this running in one terminal.

### 2. Launch the Overlay (New Terminal)

```bash
cd /Users/darrylweng/executive-ai-assistant
./scripts/start_overlay.sh
```

### 3. Test Spaces Behavior

**Critical Test**: Does it follow you across Spaces?

1. The overlay window should appear in top-right corner
2. Create a new Space (Control + Up Arrow → Click + at top right)
3. **Switch to the new Space** (Control + Left/Right Arrow OR swipe with 3 fingers)
4. **Expected**: Overlay FOLLOWS you to the new Space ✅
5. **Old behavior**: Overlay stays on original Space ❌

### 4. Test Ghost Mode

Right-click the menu bar icon → Preferences → Enable "Ghost Mode (Click-Through)"

- **Ghost Mode ON**: Clicks pass through the overlay to windows beneath
- **Ghost Mode OFF** (Peek): Overlay is fully interactive

### 5. Test Fullscreen Apps

1. Open a fullscreen app (e.g., Safari → View → Enter Full Screen)
2. **Expected**: Overlay persists as a floating HUD
3. Toggle ghost mode to avoid blocking content

### 6. Test Hide from Dock

Right-click menu bar icon → Preferences → "Hide from Dock"

- **Enabled**: No Dock icon, doesn't appear in Cmd+Tab
- **Disabled**: Shows in Dock and app switcher

## Troubleshooting

### "Native overlay not available"

**Cause**: Native module didn't build
**Fix**:
```bash
cd /Users/darrylweng/executive-ai-assistant/src/overlay/native-macos
npm install
```

### Overlay doesn't follow Spaces

**Check console output**:
```bash
# Should see:
✓ Native macOS overlay module loaded
✓ Overlay configured for all Spaces
✓ Hidden from Dock and App Switcher
```

**If not**, the native module isn't loading. Run:
```bash
cd /Users/darrylweng/executive-ai-assistant/src/overlay
npm install
npm start
```

### Window still appears in Cmd+Tab

This is expected if "Hide from Dock" is disabled in preferences.
Enable it via: Right-click menu bar icon → Preferences → "Hide from Dock"

## Technical Details

### Native Module Location

```
src/overlay/native-macos/
├── binding.gyp              # node-gyp build config
├── overlay_macos.mm         # Objective-C++ implementation
├── index.js                 # JavaScript wrapper
└── build/Release/           # Compiled .node binary
    └── overlay_macos.node
```

### Key Functions

1. **configureOverlayWindow(windowId)**
   - Sets `NSWindowCollectionBehaviorCanJoinAllSpaces`
   - Sets `NSWindowCollectionBehaviorStationary`
   - Sets `NSWindowCollectionBehaviorFullScreenAuxiliary`

2. **setGhostMode(windowId, enabled)**
   - `enabled=true`: Click-through + semi-transparent
   - `enabled=false`: Interactive + opaque

3. **setAccessoryMode(enabled)**
   - `enabled=true`: Hides from Dock/Cmd+Tab
   - `enabled=false`: Shows in Dock

### Cross-Platform Behavior

- **macOS**: Native overlay with full HUD features
- **Windows/Linux**: Graceful fallback (always-on-top only, no Spaces support)

## Next Steps

Once you verify macOS behavior works, we can:

1. Build Windows native module (similar Win32 API approach)
2. Add Linux X11/Wayland support
3. Package as standalone .app bundle

The foundation is now in place for true cross-platform HUD behavior! 🚀
