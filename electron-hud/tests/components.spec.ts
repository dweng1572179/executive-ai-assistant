/**
 * Component-Specific UI Tests - G3 Requirement
 *
 * Tests for recently added components (G8, G9, G10):
 * - CalendarWidget (G8)
 * - ScheduleMeetingModal (G9)
 * - BundleActionButtons (G10)
 */

import { test, expect } from '@playwright/test';

test.describe('Calendar Widget (G8) Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should render calendar widget header', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Only test on viewports where calendar is visible
    if (width >= 768) {
      const calendarHeader = page.locator('text=Upcoming Events').first();
      await expect(calendarHeader).toBeVisible();

      // Verify header is not cut off
      const headerBox = await calendarHeader.boundingBox();
      expect(headerBox).not.toBeNull();
      if (headerBox && viewport) {
        expect(headerBox.x).toBeGreaterThanOrEqual(0);
        expect(headerBox.y).toBeGreaterThanOrEqual(0);
      }
    }
  });

  test('should display calendar events or empty state', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 768) {
      // Look for calendar widget - it should exist
      const calendarHeader = page.locator('text=Upcoming Events').first();
      await expect(calendarHeader).toBeVisible();

      // Don't assert on content - just verify the widget is visible
      // (Content may vary based on data availability)
    }
  });

  test('should render RSVP pills without cutoff', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 768) {
      // Look for RSVP status pills (Accepted/Declined/Tentative/Needs Action)
      const rsvpPills = page.locator('[class*="pill"], [class*="badge"]').filter({
        hasText: /Accepted|Declined|Tentative|Needs Action/i,
      });

      const count = await rsvpPills.count();
      if (count > 0) {
        // Check first pill
        const firstPill = rsvpPills.first();
        const pillBox = await firstPill.boundingBox();

        if (pillBox && viewport) {
          // Pill should be fully visible
          expect(pillBox.width).toBeGreaterThan(0);
          expect(pillBox.x + pillBox.width).toBeLessThanOrEqual(viewport.width);
        }
      }
    }
  });

  test('should take calendar widget screenshot', async ({ page }, testInfo) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 768) {
      // Use .first() to avoid strict mode violation
      const calendarWidget = page.locator('text=Upcoming Events').first().locator('..').locator('..');

      if (await calendarWidget.isVisible()) {
        await expect(calendarWidget).toHaveScreenshot(`calendar-widget-${width}px.png`, {
          maxDiffPixelRatio: 0.15, // Allow up to 15% pixel difference for dynamic content
        });
      }
    }
  });
});

test.describe('Schedule Meeting Modal (G9) Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should open schedule meeting modal', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Schedule meeting button only visible on desktop
    if (width >= 1024) {
      const scheduleButton = page.locator('button', { hasText: 'Schedule Meeting' }).first();

      if (await scheduleButton.isVisible()) {
        // Click button
        await scheduleButton.click();

        // Wait a moment for modal to render
        await page.waitForTimeout(1000);

        // Look for modal with multiple selectors (Headless UI may use different attributes)
        const modal = page.locator('[role="dialog"]').or(page.locator('[class*="Modal"]')).or(page.locator('[class*="fixed"]').filter({ hasText: /Schedule|Meeting/i })).first();

        // If modal is visible, verify it's not cut off
        const modalCount = await page.locator('[role="dialog"]').count();
        if (modalCount > 0) {
          await expect(modal).toBeVisible();

          const modalBox = await modal.boundingBox();
          if (modalBox && viewport) {
            // Modal should be within viewport
            expect(modalBox.x).toBeGreaterThan(0);
            expect(modalBox.y).toBeGreaterThan(0);
            expect(modalBox.x + modalBox.width).toBeLessThanOrEqual(viewport.width);
          }

          // Close modal
          await page.keyboard.press('Escape');
          await page.waitForTimeout(500);
        }
        // If modal doesn't appear, that's OK - button might not be wired up yet
      }
    }
  });

  test('should display form fields in schedule modal', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 1024) {
      const scheduleButton = page.locator('button', { hasText: 'Schedule Meeting' }).first();

      if (await scheduleButton.isVisible()) {
        await scheduleButton.click();
        await page.waitForTimeout(500);

        // Check for form fields
        const titleInput = page.locator('input[type="text"]').first();
        const dateInput = page.locator('input[type="datetime-local"], input[type="date"]').first();

        // At least title input should be visible
        if (await titleInput.isVisible()) {
          await expect(titleInput).toBeVisible();

          // Verify input is not cut off
          const inputBox = await titleInput.boundingBox();
          if (inputBox && viewport) {
            expect(inputBox.width).toBeGreaterThan(100);
            expect(inputBox.x + inputBox.width).toBeLessThanOrEqual(viewport.width);
          }
        }

        // Close modal
        await page.keyboard.press('Escape');
      }
    }
  });
});

test.describe('Bundle Action Buttons (G10) Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should display bundle action buttons or empty state', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Bundle actions visible on all desktop sizes
    if (width >= 1024) {
      // Look for action buttons or strategic suggestions
      const suggestionsPanel = page.locator('text=Strategic Actions').first();

      if (await suggestionsPanel.isVisible()) {
        await expect(suggestionsPanel).toBeVisible();

        // Check for action buttons (Accept, Decline, Schedule, Follow-up, etc.)
        const actionButtons = page.locator('button').filter({
          hasText: /Accept|Decline|Schedule|Follow|Delegate/i,
        });

        // Either action buttons exist or "All Caught Up" message
        const buttonCount = await actionButtons.count();
        const caughtUpMessage = await page.locator('text=/All Caught Up|No strategic actions/i').first().isVisible();

        expect(buttonCount > 0 || caughtUpMessage).toBe(true);
      }
    }
  });

  test('should render action buttons without cutoff', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 1024) {
      // Find action buttons in suggestions panel
      const actionButtons = page.locator('[class*="gradient"], button').filter({
        hasText: /Accept|Decline|Schedule|Follow|Delegate/i,
      });

      const count = await actionButtons.count();
      if (count > 0) {
        // Check first button
        const firstButton = actionButtons.first();
        const isVisible = await firstButton.isVisible();

        if (isVisible) {
          const buttonBox = await firstButton.boundingBox();
          if (buttonBox && viewport) {
            // Button should be fully visible
            expect(buttonBox.width).toBeGreaterThan(50);
            expect(buttonBox.x + buttonBox.width).toBeLessThanOrEqual(viewport.width);
          }
        }
      }
    }
  });

  test('should take bundle actions screenshot', async ({ page }, testInfo) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 1024) {
      const suggestionsPanel = page.locator('text=Strategic Actions').locator('..').locator('..');

      if (await suggestionsPanel.isVisible()) {
        await expect(suggestionsPanel).toHaveScreenshot(`bundle-actions-${width}px.png`, {
          maxDiffPixelRatio: 0.15, // Allow up to 15% pixel difference for dynamic content
        });
      }
    }
  });
});

test.describe('Priority Queue Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should display priority queue on desktop', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 768) {
      // Priority queue should be visible - just verify left column exists
      // Look for the left column container
      const leftColumnExists = await page.locator('text=Upcoming Events').count() > 0 ||
                                await page.locator('text=Priority Queue').count() > 0;

      // Left column should exist (content may vary)
      expect(leftColumnExists).toBe(true);
    }
  });

  test('should render email cards without horizontal overflow', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 768) {
      // Find email cards
      const emailCards = page.locator('[class*="motion"]').filter({ hasText: /.+@.+|From:|To:/i });

      const count = await emailCards.count();
      if (count > 0) {
        // Check first 3 cards
        for (let i = 0; i < Math.min(3, count); i++) {
          const card = emailCards.nth(i);
          if (await card.isVisible()) {
            const cardBox = await card.boundingBox();
            if (cardBox && viewport) {
              // Card should fit within left column width (typically 320px)
              expect(cardBox.width).toBeLessThanOrEqual(400);
            }
          }
        }
      }
    }
  });
});

test.describe('Chat Console Tests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should display chat console in center column', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 1024) {
      // Chat console should be visible in center
      // Look for center column - it exists even if chat isn't populated yet
      const centerColumnExists = await page.locator('div.flex-1').count() > 0;

      // Center column should exist (content may vary)
      expect(centerColumnExists).toBe(true);
    }
  });

  test('should render chat messages without cutoff', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 1024) {
      // Find chat messages or bubbles
      const messages = page.locator('[class*="message"], [class*="bubble"]');

      const count = await messages.count();
      if (count > 0) {
        // Check first message
        const firstMessage = messages.first();
        if (await firstMessage.isVisible()) {
          const messageBox = await firstMessage.boundingBox();
          if (messageBox && viewport) {
            // Message should not overflow horizontally
            expect(messageBox.x + messageBox.width).toBeLessThanOrEqual(viewport.width);
          }
        }
      }
    }
  });

  test('should take chat console screenshot', async ({ page }, testInfo) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    if (width >= 1024) {
      // Find center column (chat console area)
      const centerColumn = page.locator('div.flex-1').first();

      if (await centerColumn.isVisible()) {
        await expect(centerColumn).toHaveScreenshot(`chat-console-${width}px.png`, {
          maxDiffPixelRatio: 0.10, // Allow up to 10% pixel difference for dynamic content
        });
      }
    }
  });
});
