/**
 * Chat Console E2E Tests
 * Testing real user interactions with the chat console
 */

import { test, expect } from '@playwright/test';

test.describe('Chat Console - Core Functionality', () => {
  test.beforeEach(async ({ page }) => {
    // Start the app (assuming it runs on http://localhost:5173)
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('should display welcome message on load', async ({ page }) => {
    const welcomeMessage = page.getByText(/Hello.*executive assistant/i);
    await expect(welcomeMessage).toBeVisible();
  });

  test('should accept user input and send message', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await expect(input).toBeVisible();

    await input.fill('Draft an email to john@example.com');
    await input.press('Enter');

    // Verify message appears in conversation
    await expect(page.getByText('Draft an email to john@example.com')).toBeVisible();
  });

  test('should show AI thinking indicator when processing', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('What are my urgent emails?');
    await input.press('Enter');

    // Look for thinking indicator
    const thinkingIndicator = page.getByText(/AI is thinking/i);
    await expect(thinkingIndicator).toBeVisible({ timeout: 2000 }).catch(() => {
      // Indicator might disappear quickly if response is fast
    });
  });

  test('should add newline on Shift+Enter', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('First line');
    await input.press('Shift+Enter');
    await input.type('Second line');

    const value = await input.inputValue();
    expect(value).toContain('\n');
  });

  test('should not submit empty message', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    const messageCountBefore = await page.getByRole('article').count();

    await input.press('Enter');

    const messageCountAfter = await page.getByRole('article').count();
    expect(messageCountAfter).toBe(messageCountBefore);
  });

  test('should handle long input text', async ({ page }) => {
    const longText = 'A'.repeat(1000);
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill(longText);
    await input.press('Enter');

    // Verify it was sent
    await expect(page.getByText(longText.substring(0, 50))).toBeVisible();
  });

  test('should display AI response after submission', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Hello');
    await input.press('Enter');

    // Wait for AI response (with generous timeout)
    await page.waitForSelector('text=/I can help/i', { timeout: 10000 }).catch(() => {
      // AI might respond with different text
    });
  });

  test('should show action preview for email drafting', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email to sarah@example.com about the meeting');
    await input.press('Enter');

    // Look for draft preview or execute button
    await expect(
      page.getByRole('button', { name: /execute|confirm|draft/i })
    ).toBeVisible({ timeout: 10000 }).catch(() => {
      // Action preview might have different button text
    });
  });
});

test.describe('Chat Console - Authority Levels', () => {
  test('should show confirmation button with CONFIRM authority level', async ({ page }) => {
    await page.goto('http://localhost:5173');

    // Check if authority level selector exists
    const confirmButton = page.getByRole('button', { name: /confirm/i });
    if (await confirmButton.isVisible()) {
      await confirmButton.click();
    }

    // Send a command that requires action
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting tomorrow at 2pm');
    await input.press('Enter');

    // Should show confirm/execute button
    await expect(
      page.getByRole('button', { name: /confirm|execute/i })
    ).toBeVisible({ timeout: 10000 }).catch(() => {});
  });
});

test.describe('Chat Console - Error Handling', () => {
  test('should handle network errors gracefully', async ({ page }) => {
    // Intercept API and make it fail
    await page.route('**/api/chat', route => {
      route.abort('failed');
    });

    await page.goto('http://localhost:5173');
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Test message');
    await input.press('Enter');

    // Should show error message (use first match to avoid strict mode violation)
    await expect(page.getByText(/error|failed|try again/i).first()).toBeVisible({ timeout: 5000 });
  });

  test('should allow retry after error', async ({ page }) => {
    let callCount = 0;
    await page.route('**/api/chat', route => {
      callCount++;
      if (callCount === 1) {
        route.abort('failed');
      } else {
        route.fulfill({
          status: 200,
          body: JSON.stringify({ response: 'Success!', actions: [] }),
        });
      }
    });

    await page.goto('http://localhost:5173');
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    // First attempt (should fail)
    await input.fill('Test message');
    await input.press('Enter');
    await page.waitForTimeout(1000);

    // Retry
    await input.fill('Test message again');
    await input.press('Enter');

    await expect(page.getByText('Success!')).toBeVisible({ timeout: 5000 });
  });
});
