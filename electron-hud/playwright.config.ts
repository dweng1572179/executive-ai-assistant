import { defineConfig, devices } from '@playwright/test';

/**
 * Playwright Configuration for Executive AI Assistant HUD
 *
 * G3 Requirements:
 * - Screenshot tests at 320/768/1024/1440px
 * - Anti-cutoff assertions (UI elements fully visible)
 * - Aesthetic baseline verification (visual regression)
 */

export default defineConfig({
  testDir: './tests',

  // Maximum time one test can run for
  timeout: 30 * 1000,

  // Test execution settings
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,

  // Reporter configuration
  reporter: [
    ['html', { outputFolder: 'playwright-report' }],
    ['list'],
    ['json', { outputFile: 'test-results.json' }],
  ],

  // Shared settings for all tests
  use: {
    // Base URL for the dev server
    baseURL: 'http://localhost:5173',

    // Screenshot on failure
    screenshot: 'only-on-failure',

    // Video on retry
    video: 'retain-on-failure',

    // Trace on retry
    trace: 'on-first-retry',

    // Action timeout
    actionTimeout: 10 * 1000,
  },

  // Projects for different viewport sizes (G3 requirement)
  projects: [
    {
      name: 'mobile-320',
      use: {
        ...devices['iPhone SE'],
        viewport: { width: 320, height: 568 },
      },
    },
    {
      name: 'tablet-768',
      use: {
        ...devices['iPad Mini'],
        viewport: { width: 768, height: 1024 },
      },
    },
    {
      name: 'laptop-1024',
      use: {
        viewport: { width: 1024, height: 768 },
      },
    },
    {
      name: 'desktop-1440',
      use: {
        viewport: { width: 1440, height: 900 },
      },
    },
  ],

  // Dev server configuration
  webServer: {
    command: 'npm run dev:renderer',
    url: 'http://localhost:5173',
    reuseExistingServer: !process.env.CI,
    timeout: 120 * 1000,
  },
});
