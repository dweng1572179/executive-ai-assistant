/**
 * Native macOS Overlay Module
 *
 * Wrapper for native Objective-C++ addon that provides:
 * - True overlay behavior (visible on all Spaces)
 * - Ghost/peek mode toggling
 * - Fullscreen app survival
 */

let native = null;

// Try to load native module (only works on macOS)
try {
    if (process.platform === 'darwin') {
        native = require('./build/Release/overlay_macos.node');
    }
} catch (err) {
    console.warn('Native macOS overlay module not available:', err.message);
    console.warn('Run: cd src/overlay/native-macos && npm install');
}

module.exports = {
    /**
     * Check if native module is available
     */
    isAvailable() {
        return native !== null;
    },

    /**
     * Configure Electron window to behave as true overlay
     *
     * @param {Buffer} windowHandle - Native window handle from Electron (getNativeWindowHandle())
     * @returns {boolean} Success
     */
    configureOverlayWindow(windowHandle) {
        if (!native) {
            console.warn('Native overlay not available on this platform');
            return false;
        }
        return native.configureOverlayWindow(windowHandle);
    },

    /**
     * Toggle ghost mode (click-through)
     *
     * @param {Buffer} windowHandle - Native window handle from Electron
     * @param {boolean} enabled - true for ghost mode, false for peek mode
     * @returns {boolean} Success
     */
    setGhostMode(windowHandle, enabled) {
        if (!native) return false;
        return native.setGhostMode(windowHandle, enabled);
    },

    /**
     * Get current Space ID (for debugging)
     *
     * @returns {number} Space ID or -1 if unavailable
     */
    getCurrentSpace() {
        if (!native) return -1;
        return native.getCurrentSpace();
    },

    /**
     * Hide app from Dock and Cmd+Tab switcher
     *
     * @param {boolean} enabled - true to hide, false to show
     * @returns {boolean} Success
     */
    setAccessoryMode(enabled) {
        if (!native) return false;
        return native.setAccessoryMode(enabled);
    }
};
