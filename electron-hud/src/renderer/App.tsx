import React, { useState, useEffect, createContext } from 'react';
import { HashRouter, Routes, Route } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import Dashboard from './components/Dashboard/Dashboard';
// REMOVED: import OverlayPage from './pages/OverlayPage'; (DEAD CODE - replaced by NewOverlayPage)
import NewOverlayPage from './pages/NewOverlayPage';
import { ToastContainer } from './components/Toast/Toast';
import { EmailProvider, useEmails } from './contexts/EmailContext';
import { useTheme } from './hooks/useTheme';
import { useGhostMode } from './hooks/useGhostMode';
import { useToast } from './hooks/useToast';
import { useExecutiveAssistant } from './hooks/useExecutiveAssistant';
import { initializeServices } from './services/initialize';
import { backendAPI } from './services/api/BackendAPI';
import { cn } from './utils/cn';
import type { Email } from './services/types';
import { jwtAuth } from './services/auth/JWTAuthService';

// Create a context for toast
export const ToastContext = createContext<ReturnType<typeof useToast> | null>(null);

/**
 * AuthGate - Ensures authentication is ready before rendering children
 * Prevents 401 errors by blocking component mounting until JWT session is created
 *
 * CRITICAL: This component BLOCKS all rendering until JWT auth is 100% ready.
 * No "demo mode" bypasses - if auth fails, we show an error, not broken 401s.
 */
function AuthGate({ children }: { children: React.ReactNode }) {
  const [authState, setAuthState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [errorMessage, setErrorMessage] = useState<string>('');

  useEffect(() => {
    const initAuth = async () => {
      console.log('[AuthGate] Starting authentication initialization...');

      try {
        // CRITICAL: If a token exists in localStorage, verify it's still valid
        // If backend restarted with new JWT_SECRET_KEY, old tokens are invalid
        if (jwtAuth.isAuthenticated()) {
          console.log('[AuthGate] Found existing token, verifying with backend...');
          const isValid = await jwtAuth.verifyToken();

          if (!isValid) {
            console.warn('[AuthGate] Existing token is invalid (backend restarted?), clearing...');
            jwtAuth.clearSession();
          } else {
            console.log('[AuthGate] Existing token is valid');
          }
        }

        // Initialize services (creates JWT session if needed)
        await initializeServices();

        // Wait up to 5 seconds for authentication to be ready
        let attempts = 0;
        const maxAttempts = 50; // 5 seconds total

        while (!jwtAuth.isAuthenticated() && attempts < maxAttempts) {
          await new Promise(resolve => setTimeout(resolve, 100));
          attempts++;
        }

        // Final verification that token works
        if (jwtAuth.isAuthenticated()) {
          console.log('[AuthGate] Token exists, performing final verification...');
          const isValid = await jwtAuth.verifyToken();

          if (isValid) {
            console.log('✅ [AuthGate] Authentication ready - JWT token verified');
            console.log('[AuthGate] Token preview:', jwtAuth.getToken()?.substring(0, 30) + '...');
            setAuthState('ready');
          } else {
            console.error('❌ [AuthGate] Token verification failed');
            setAuthState('error');
            setErrorMessage('JWT token is invalid. Backend may have restarted. Please reload the app.');
          }
        } else {
          // Auth failed - do NOT allow app to load with 401 errors
          console.error('❌ [AuthGate] Authentication failed after 5 seconds');
          setAuthState('error');
          setErrorMessage('Failed to create authentication session. Please check if the backend server is running on port 5002.');
        }
      } catch (error) {
        console.error('❌ [AuthGate] Fatal error during initialization:', error);
        setAuthState('error');
        setErrorMessage(error instanceof Error ? error.message : 'Unknown initialization error');
      }
    };

    initAuth();
  }, []);

  if (authState === 'loading') {
    return (
      <div className="w-full h-screen flex items-center justify-center bg-gradient-to-br from-purple-900 via-gray-900 to-indigo-900">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-400 mx-auto mb-4"></div>
          <p className="text-gray-400 text-sm">Initializing authentication...</p>
          <p className="text-gray-500 text-xs mt-2">Creating JWT session...</p>
        </div>
      </div>
    );
  }

  if (authState === 'error') {
    return (
      <div className="w-full h-screen flex items-center justify-center bg-gradient-to-br from-red-900 via-gray-900 to-gray-800">
        <div className="text-center max-w-md px-6">
          <div className="text-red-400 text-6xl mb-4">⚠️</div>
          <h1 className="text-xl font-bold text-white mb-2">Authentication Failed</h1>
          <p className="text-gray-400 text-sm mb-4">{errorMessage}</p>
          <div className="bg-gray-800/50 rounded-lg p-4 text-left text-xs text-gray-300 mb-4">
            <p className="font-semibold mb-2">Troubleshooting:</p>
            <ul className="list-disc list-inside space-y-1">
              <li>Ensure Flask backend is running: <code className="text-purple-400">python3 src/api/server.py</code></li>
              <li>Check backend health: <code className="text-purple-400">curl http://localhost:5002/api/health</code></li>
              <li>Or use: <code className="text-purple-400">./start-all.sh</code></li>
            </ul>
          </div>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-sm"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}

type ViewMode = 'hud' | 'dashboard';

function AppContent() {
  const { theme, toggleTheme } = useTheme();
  const { ghostMode, showGhostIndicator } = useGhostMode();
  const toast = useToast();
  const [isLoading, setIsLoading] = useState(true);
  const [showMorningBrief, setShowMorningBrief] = useState(false);
  const [viewMode, setViewMode] = useState<ViewMode>('hud');

  // Use EmailContext for real-time email state
  const { emails } = useEmails();

  // Handle view mode changes and notify Electron
  const switchViewMode = (mode: ViewMode) => {
    setViewMode(mode);
    window.electronAPI?.setViewMode(mode);
    console.log(`Switching to ${mode} mode`);
  };

  // Initialize executive assistant services
  const { state, actions } = useExecutiveAssistant(emails, []);

  useEffect(() => {
    // Auth is already initialized by AuthGate
    setIsLoading(false);

    // Pre-load user tone profile in background (non-blocking, for better chat performance)
    // This ensures tone is ready when user drafts emails, without slowing down initial load
    const preloadToneProfile = async () => {
      try {
        if (jwtAuth.isAuthenticated()) {
          const authHeaders: HeadersInit = {
            'Content-Type': 'application/json',
          };
          const authHeader = jwtAuth.getAuthHeader();
          if (authHeader) {
            authHeaders['Authorization'] = authHeader;
          }

          fetch('http://localhost:5002/api/user/tone-profile', {
            method: 'GET',
            headers: authHeaders,
          })
            .then(res => {
              if (!res.ok) {
                if (res.status === 401 || res.status === 403) {
                  console.log('ℹ️  Tone profile unavailable: OAuth not configured');
                } else if (res.status === 500) {
                  console.log('ℹ️  Tone profile unavailable: Gmail service not connected');
                }
                return null;
              }
              return res.json();
            })
            .then(data => {
              if (data && data.success) {
                console.log('✅ Tone profile pre-loaded:', data.profile);
              }
            })
            .catch(err => {
              // Silent fail - tone profile is optional background optimization
            });
        }
      } catch (e) {
        // Silent fail - tone profile is optional optimization
      }
    };

    preloadToneProfile();
  }, []);

  return (
    <ToastContext.Provider value={toast}>
      <div className={cn('w-full h-full', theme === 'dark' && 'dark')}>
        {/* Dashboard is now the main view */}
        <Dashboard
          emails={emails}
          theme={theme}
          onToggleTheme={toggleTheme}
        />

        {/* Notification system is now handled by separate overlay window in main.ts */}

        {/* Toast Container */}
        <ToastContainer toasts={toast.toasts} onDismiss={toast.dismissToast} />
      </div>
    </ToastContext.Provider>
  );
}

function LoadingSkeleton() {
  return (
    <div className="space-y-4 animate-pulse">
      <div className="h-20 bg-gray-200 dark:bg-gray-700 rounded-xl"></div>
      <div className="h-20 bg-gray-200 dark:bg-gray-700 rounded-xl"></div>
      <div className="h-32 bg-gray-200 dark:bg-gray-700 rounded-xl"></div>
    </div>
  );
}

// CRITICAL: Single EmailProvider for BOTH Dashboard and Overlay
// Prevents duplicate API calls - they share the same email state
// AuthGate ensures JWT authentication is ready before mounting any components
function App() {
  return (
    <HashRouter>
      <AuthGate>
        <EmailProvider>
          {/* Single EmailProvider wraps ALL routes - shared state, no duplicate calls */}
          <Routes>
            {/* Main Dashboard Route */}
            <Route path="/" element={<AppContent />} />

            {/* System-wide Overlay Route - NEW compact design with full dashboard capabilities */}
            <Route path="/overlay" element={<NewOverlayPage />} />
          </Routes>
        </EmailProvider>
      </AuthGate>
    </HashRouter>
  );
}

export default App;
