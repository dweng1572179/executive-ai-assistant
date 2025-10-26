#import <Cocoa/Cocoa.h>
#import <AppKit/AppKit.h>
#include <napi.h>

/**
 * Native macOS module for true overlay behavior
 *
 * Provides functions to:
 * - Make Electron window visible on all Spaces/virtual desktops
 * - Enable ghost mode (click-through) and peek mode (interactive)
 * - Survive fullscreen apps
 */

// Get NSWindow from NSView pointer (Electron's getNativeWindowHandle returns NSView*)
NSWindow* getWindowFromViewPointer(void* viewPtr) {
    if (!viewPtr) return nil;

    NSView* view = (__bridge NSView*)viewPtr;
    return [view window];
}

/**
 * Configure window to appear on all Spaces and survive fullscreen
 */
Napi::Value ConfigureOverlayWindow(const Napi::CallbackInfo& info) {
    Napi::Env env = info.Env();

    if (info.Length() < 1 || !info[0].IsBuffer()) {
        Napi::TypeError::New(env, "Window handle (Buffer) expected").ThrowAsJavaScriptException();
        return env.Null();
    }

    Napi::Buffer<char> buffer = info[0].As<Napi::Buffer<char>>();
    void** viewPtr = reinterpret_cast<void**>(buffer.Data());
    NSWindow* window = getWindowFromViewPointer(*viewPtr);

    if (!window) {
        Napi::Error::New(env, "Window not found").ThrowAsJavaScriptException();
        return env.Null();
    }

    // Configure window collection behavior
    // - canJoinAllSpaces: visible on all Spaces/virtual desktops
    // - stationary: doesn't move when switching Spaces
    // - fullScreenAuxiliary: persists during fullscreen apps
    [window setCollectionBehavior:
        NSWindowCollectionBehaviorCanJoinAllSpaces |
        NSWindowCollectionBehaviorStationary |
        NSWindowCollectionBehaviorFullScreenAuxiliary
    ];

    // Set window level to float above all normal windows
    [window setLevel:NSFloatingWindowLevel];

    // Ensure window stays on top
    [window setHidesOnDeactivate:NO];

    return Napi::Boolean::New(env, true);
}

/**
 * Enable ghost mode (click-through)
 */
Napi::Value SetGhostMode(const Napi::CallbackInfo& info) {
    Napi::Env env = info.Env();

    if (info.Length() < 2 || !info[0].IsBuffer() || !info[1].IsBoolean()) {
        Napi::TypeError::New(env, "Window handle (Buffer) and enabled (boolean) expected").ThrowAsJavaScriptException();
        return env.Null();
    }

    Napi::Buffer<char> buffer = info[0].As<Napi::Buffer<char>>();
    void** viewPtr = reinterpret_cast<void**>(buffer.Data());
    bool enabled = info[1].As<Napi::Boolean>().Value();

    NSWindow* window = getWindowFromViewPointer(*viewPtr);

    if (!window) {
        Napi::Error::New(env, "Window not found").ThrowAsJavaScriptException();
        return env.Null();
    }

    if (enabled) {
        // Ghost mode: clicks pass through
        [window setIgnoresMouseEvents:YES];
        [window setLevel:NSStatusWindowLevel]; // Higher level for ghost mode
        [window setAlphaValue:0.7]; // Semi-transparent
    } else {
        // Peek mode: interactive
        [window setIgnoresMouseEvents:NO];
        [window setLevel:NSFloatingWindowLevel];
        [window setAlphaValue:1.0]; // Fully opaque
    }

    return Napi::Boolean::New(env, true);
}

/**
 * Get current Space ID (for debugging)
 */
Napi::Value GetCurrentSpace(const Napi::CallbackInfo& info) {
    Napi::Env env = info.Env();

    // Get current Space UUID
    NSNumber* spaceId = [[NSWorkspace sharedWorkspace] valueForKey:@"activeSpaceIndex"];

    if (spaceId) {
        return Napi::Number::New(env, [spaceId intValue]);
    }

    return Napi::Number::New(env, -1);
}

/**
 * Hide from Dock and Cmd+Tab switcher
 */
Napi::Value SetAccessoryMode(const Napi::CallbackInfo& info) {
    Napi::Env env = info.Env();

    if (info.Length() < 1 || !info[0].IsBoolean()) {
        Napi::TypeError::New(env, "Enabled (boolean) expected").ThrowAsJavaScriptException();
        return env.Null();
    }

    bool enabled = info[0].As<Napi::Boolean>().Value();

    if (enabled) {
        // Hide from Dock and app switcher
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
    } else {
        // Show in Dock and app switcher
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
    }

    return Napi::Boolean::New(env, true);
}

// Initialize the addon
Napi::Object Init(Napi::Env env, Napi::Object exports) {
    exports.Set(
        Napi::String::New(env, "configureOverlayWindow"),
        Napi::Function::New(env, ConfigureOverlayWindow)
    );

    exports.Set(
        Napi::String::New(env, "setGhostMode"),
        Napi::Function::New(env, SetGhostMode)
    );

    exports.Set(
        Napi::String::New(env, "getCurrentSpace"),
        Napi::Function::New(env, GetCurrentSpace)
    );

    exports.Set(
        Napi::String::New(env, "setAccessoryMode"),
        Napi::Function::New(env, SetAccessoryMode)
    );

    return exports;
}

NODE_API_MODULE(overlay_macos, Init)
