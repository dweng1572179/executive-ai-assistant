/**
 * Dashboard UI Tests - G3 Requirement
 *
 * Tests cover:
 * 1. Visual regression (screenshots at 320/768/1024/1440px)
 * 2. Anti-cutoff assertions (all UI elements visible)
 * 3. Aesthetic baseline verification
 * 4. Responsive layout behavior
 * 5. Interactive elements functionality
 */

import { test, expect } from '@playwright/test';

test.describe('Dashboard Visual Regression Tests', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the dashboard
    await page.goto('/');

    // Wait for the dashboard to be fully loaded
    await page.waitForSelector('header', { timeout: 10000 });
    await page.waitForLoadState('networkidle');
  });

  test('should render dashboard without visual regressions', async ({ page }, testInfo) => {
    // Get viewport info for screenshot naming
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Take full-page screenshot for visual regression
    await expect(page).toHaveScreenshot(`dashboard-${width}px.png`, {
      fullPage: true,
      maxDiffPixelRatio: 0.05, // Allow up to 5% pixel difference for dynamic content
    });
  });

  test('should render header without cutoff', async ({ page }) => {
    // Check header is visible
    const header = page.locator('header').first();
    await expect(header).toBeVisible();

    // Get header bounding box
    const headerBox = await header.boundingBox();
    expect(headerBox).not.toBeNull();

    // Assert header is not cut off (fully within viewport)
    const viewport = page.viewportSize();
    if (headerBox && viewport) {
      expect(headerBox.x).toBeGreaterThanOrEqual(0);
      expect(headerBox.y).toBeGreaterThanOrEqual(0);
      expect(headerBox.x + headerBox.width).toBeLessThanOrEqual(viewport.width);
    }
  });

  test('should render three-column layout correctly', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // On desktop (1024+), verify three-column layout
    if (width >= 1024) {
      // Left column (priority queue)
      const leftColumn = page.locator('text=Upcoming Events').first();
      await expect(leftColumn).toBeVisible();

      // Right column (suggestions)
      const rightColumn = page.locator('text=Strategic Actions').first();
      await expect(rightColumn).toBeVisible();

      // Verify columns are positioned correctly (left and right should be visible side-by-side)
      const leftBox = await leftColumn.boundingBox();
      const rightBox = await rightColumn.boundingBox();

      if (leftBox && rightBox) {
        // Left column should be on the left side
        expect(leftBox.x).toBeLessThan(width / 2);

        // Right column should be on the right side
        expect(rightBox.x).toBeGreaterThan(width / 2);

        // Both columns should be visible in viewport
        expect(leftBox.x).toBeGreaterThanOrEqual(0);
        expect(rightBox.x + rightBox.width).toBeLessThanOrEqual(width);
      }
    }
  });

  test('should render calendar widget without cutoff', async ({ page }) => {
    // Find calendar widget
    const calendarWidget = page.locator('text=Upcoming Events').first();
    await expect(calendarWidget).toBeVisible();

    // Get widget container
    const widgetContainer = calendarWidget.locator('..').locator('..');
    const containerBox = await widgetContainer.boundingBox();

    // Assert widget is fully visible
    expect(containerBox).not.toBeNull();
    if (containerBox) {
      expect(containerBox.width).toBeGreaterThan(0);
      expect(containerBox.height).toBeGreaterThan(0);

      const viewport = page.viewportSize();
      if (viewport) {
        expect(containerBox.x + containerBox.width).toBeLessThanOrEqual(viewport.width);
      }
    }
  });

  test('should render priority queue items without cutoff', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Only test on desktop where priority queue is visible
    if (width >= 768) {
      // Find priority queue items (email cards)
      const emailCards = page.locator('[class*="email-card"], [class*="motion"]').filter({ hasText: /.+@.+/ });

      const count = await emailCards.count();
      if (count > 0) {
        // Check first 3 email cards for cutoff
        for (let i = 0; i < Math.min(3, count); i++) {
          const card = emailCards.nth(i);
          const isVisible = await card.isVisible();

          if (isVisible) {
            const cardBox = await card.boundingBox();
            if (cardBox && viewport) {
              // Card should not extend beyond viewport
              expect(cardBox.x + cardBox.width).toBeLessThanOrEqual(viewport.width + 5); // 5px tolerance
              expect(cardBox.y + cardBox.height).toBeGreaterThan(0);
            }
          }
        }
      }
    }
  });

  test('should render suggestions panel without cutoff', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Only test on desktop where suggestions panel is visible
    if (width >= 1024) {
      // Find suggestions panel
      const suggestionsPanel = page.locator('text=Strategic Actions').first();

      if (await suggestionsPanel.isVisible()) {
        const panelContainer = suggestionsPanel.locator('..').locator('..');
        const panelBox = await panelContainer.boundingBox();

        if (panelBox && viewport) {
          // Panel should not extend beyond right edge
          expect(panelBox.x + panelBox.width).toBeLessThanOrEqual(viewport.width + 5);

          // Panel should not be cut off at top
          expect(panelBox.y).toBeGreaterThanOrEqual(0);
        }
      }
    }
  });
});

test.describe('Dashboard Interactive Elements', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should toggle theme without errors', async ({ page }) => {
    // Find theme toggle button
    const themeToggle = page.locator('button[title="Toggle theme"]').or(
      page.locator('button').filter({ has: page.locator('svg[class*="Sun"], svg[class*="Moon"]') })
    ).first();

    if (await themeToggle.isVisible()) {
      // Click theme toggle
      await themeToggle.click();

      // Wait for theme transition
      await page.waitForTimeout(300);

      // Verify no console errors
      const errors: string[] = [];
      page.on('console', (msg) => {
        if (msg.type() === 'error') {
          errors.push(msg.text());
        }
      });

      await page.waitForTimeout(500);
      expect(errors.length).toBe(0);
    }
  });

  test('should display authority level controls', async ({ page }) => {
    // Find authority level buttons
    const autoButton = page.locator('button', { hasText: 'AUTO' }).first();
    const confirmButton = page.locator('button', { hasText: 'CONFIRM' }).first();
    const suggestButton = page.locator('button', { hasText: 'SUGGEST' }).first();

    // Verify all three buttons exist
    await expect(autoButton).toBeVisible();
    await expect(confirmButton).toBeVisible();
    await expect(suggestButton).toBeVisible();

    // Verify buttons are not cut off
    for (const button of [autoButton, confirmButton, suggestButton]) {
      const box = await button.boundingBox();
      expect(box).not.toBeNull();
      if (box) {
        expect(box.width).toBeGreaterThan(0);
        expect(box.height).toBeGreaterThan(0);
      }
    }
  });

  test('should display schedule meeting button', async ({ page }) => {
    const viewport = page.viewportSize();
    const width = viewport?.width || 0;

    // Only test on desktop where button is visible
    if (width >= 1024) {
      // Find schedule meeting button
      const scheduleButton = page.locator('button', { hasText: 'Schedule Meeting' }).first();

      if (await scheduleButton.isVisible()) {
        await expect(scheduleButton).toBeVisible();

        // Verify button is not cut off
        const box = await scheduleButton.boundingBox();
        expect(box).not.toBeNull();
        if (box && viewport) {
          expect(box.x + box.width).toBeLessThanOrEqual(viewport.width);
        }
      }
    }
  });
});

test.describe('Dashboard Responsive Layout', () => {
  test('mobile-320px: should stack layout vertically', async ({ page }, testInfo) => {
    if (testInfo.project.name !== 'mobile-320') {
      test.skip();
    }

    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });

    // On mobile, verify header is responsive
    const header = page.locator('header').first();
    await expect(header).toBeVisible();

    const headerBox = await header.boundingBox();
    expect(headerBox).not.toBeNull();
    if (headerBox) {
      // Header should fit within 320px width
      expect(headerBox.width).toBeLessThanOrEqual(320);
    }

    // Take screenshot for visual verification
    await expect(page).toHaveScreenshot('dashboard-mobile-320px.png', {
      fullPage: true,
    });
  });

  test('tablet-768px: should show two-column layout', async ({ page }, testInfo) => {
    if (testInfo.project.name !== 'tablet-768') {
      test.skip();
    }

    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });

    // Verify no horizontal overflow
    const viewport = page.viewportSize();
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);

    expect(bodyWidth).toBeLessThanOrEqual((viewport?.width || 768) + 10);

    // Take screenshot
    await expect(page).toHaveScreenshot('dashboard-tablet-768px.png', {
      fullPage: true,
    });
  });

  test('laptop-1024px: should show three-column layout', async ({ page }, testInfo) => {
    if (testInfo.project.name !== 'laptop-1024') {
      test.skip();
    }

    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });

    // Verify three columns are visible
    const leftColumn = page.locator('text=Upcoming Events').first();
    const rightColumn = page.locator('text=Strategic Actions').first();

    await expect(leftColumn).toBeVisible();
    await expect(rightColumn).toBeVisible();

    // Take screenshot
    await expect(page).toHaveScreenshot('dashboard-laptop-1024px.png', {
      fullPage: true,
    });
  });

  test('desktop-1440px: should show full three-column layout', async ({ page }, testInfo) => {
    if (testInfo.project.name !== 'desktop-1440') {
      test.skip();
    }

    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });

    // Verify all major sections are visible
    const header = page.locator('header').first();
    const leftColumn = page.locator('text=Upcoming Events').first();
    const rightColumn = page.locator('text=Strategic Actions').first();

    await expect(header).toBeVisible();
    await expect(leftColumn).toBeVisible();
    await expect(rightColumn).toBeVisible();

    // Verify no cutoff at large viewport
    const viewport = page.viewportSize();
    const bodyWidth = await page.evaluate(() => document.body.scrollWidth);

    expect(bodyWidth).toBeLessThanOrEqual((viewport?.width || 1440) + 10);

    // Take screenshot with tolerance for dynamic content
    await expect(page).toHaveScreenshot('dashboard-desktop-1440px.png', {
      fullPage: true,
      maxDiffPixelRatio: 0.05, // Allow up to 5% pixel difference for dynamic content like time displays
    });
  });
});

test.describe('Dashboard Accessibility', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('header', { timeout: 10000 });
  });

  test('should have no missing alt text on images', async ({ page }) => {
    // Find all images
    const images = page.locator('img');
    const count = await images.count();

    for (let i = 0; i < count; i++) {
      const img = images.nth(i);
      const alt = await img.getAttribute('alt');

      // Images should have alt text (or role="presentation" if decorative)
      const role = await img.getAttribute('role');
      if (role !== 'presentation') {
        expect(alt).not.toBeNull();
      }
    }
  });

  test('should have keyboard-accessible interactive elements', async ({ page }) => {
    // Find all buttons
    const buttons = page.locator('button');
    const count = await buttons.count();

    // Verify at least some buttons exist
    expect(count).toBeGreaterThan(0);

    // Spot check: buttons should be focusable
    if (count > 0) {
      const firstButton = buttons.first();
      await firstButton.focus();

      // Verify button is focused
      const isFocused = await firstButton.evaluate((el) => el === document.activeElement);
      expect(isFocused).toBe(true);
    }
  });
});
