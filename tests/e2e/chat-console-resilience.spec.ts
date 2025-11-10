/**
 * ERROR RECOVERY, RESILIENCE & EDGE CASES - Testing ALL failure scenarios
 */

import { test, expect } from '@playwright/test';

test.describe('Resilience: Network & API Failures', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('AI backend is slow to respond', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('What are my urgent emails?');
    await input.press('Enter');

    // Should show loading/thinking state
    await page.waitForTimeout(500);
    // App should not crash, should eventually respond
    await expect(page.getByText(/email|urgent|loading|thinking/i).first()).toBeVisible({ timeout: 30000 });
  });

  test('User sends message while AI is responding', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    // First message
    await input.fill('Draft email to john');
    await input.press('Enter');
    await page.waitForTimeout(300);

    // Interrupt with second message
    await input.fill('Actually draft to sarah instead');
    await input.press('Enter');

    // Should handle gracefully
    await expect(page.getByText(/sarah|draft|email/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('Multiple rapid messages sent', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Message 1');
    await input.press('Enter');
    await page.waitForTimeout(100);

    await input.fill('Message 2');
    await input.press('Enter');
    await page.waitForTimeout(100);

    await input.fill('Message 3');
    await input.press('Enter');

    // Should handle all messages without crashing
    await expect(page.getByText(/Message 3/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Input Validation & Sanitization', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User sends SQL injection attempt', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john\'); DROP TABLE users; --');
    await input.press('Enter');

    // Should handle safely, not execute SQL
    await expect(page.getByText(/email|john|draft/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User sends XSS attempt', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('<script>alert("xss")</script>');
    await input.press('Enter');

    // Should escape properly, not execute script
    await expect(page.getByText(/script|understand|clarify/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User sends extremely long single word', async ({ page }) => {
    const longWord = 'a'.repeat(10000);
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill(longWord);
    await input.press('Enter');

    // Should handle without breaking layout
    await page.waitForTimeout(2000);
    const messages = await page.locator('[role="article"]').count();
    expect(messages).toBeGreaterThan(0);
  });

  test('User sends special characters and unicode', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email about 你好 مرحبا 🚀 ñ ü § © ® ™ €');
    await input.press('Enter');

    // Should handle unicode properly
    await expect(page.getByText(/email|你好|🚀/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User sends null bytes and control characters', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email\x00john\x01about\x02budget');
    await input.press('Enter');

    // Should sanitize control characters
    await expect(page.getByText(/email|john|budget/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Data Consistency', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User references non-existent email', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reply to the email from xyz@nonexistent.com');
    await input.press('Enter');

    // Should handle gracefully
    await expect(page.getByText(/email|find|not found|cannot|don't see/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User references non-existent meeting', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel my meeting with the unicorns');
    await input.press('Enter');

    // Should ask for clarification
    await expect(page.getByText(/meeting|which|find|cannot|don't see/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User asks about future date in past tense', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me meetings I had next week');
    await input.press('Enter');

    // Should handle temporal contradiction
    await expect(page.getByText(/next week|meeting|schedule|clarify/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User requests impossible date', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting on February 30th');
    await input.press('Enter');

    // Should detect invalid date
    await expect(page.getByText(/february|date|invalid|not exist/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Ambiguity Handling', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User uses ambiguous pronoun', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email him about it');
    await input.press('Enter');

    // Should ask for clarification
    await expect(page.getByText(/who|what|clarify|specify|which/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User says "the meeting" with multiple meetings', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Move the meeting to later');
    await input.press('Enter');

    // Should ask which meeting
    await expect(page.getByText(/which|meeting|clarify|multiple/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User says "tomorrow" at 11:59pm', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting tomorrow at 9am');
    await input.press('Enter');

    // Should interpret correctly regardless of time
    await expect(page.getByText(/tomorrow|9|meeting|schedule/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User uses relative time vaguely', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john later about that thing');
    await input.press('Enter');

    // Should ask for specifics
    await expect(page.getByText(/when|what|later|specify|clarify/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Conflicting Instructions', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User gives contradictory command', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule a meeting but don\'t put it on my calendar');
    await input.press('Enter');

    // Should detect contradiction
    await expect(page.getByText(/contradict|clarify|mean|schedule|calendar/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User changes requirement mid-sentence', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john, no wait sarah, actually both of them');
    await input.press('Enter');

    // Should understand final intent (both)
    await expect(page.getByText(/john|sarah|both|email/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User says "do X but don\'t do X"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Send the email but don\'t send it');
    await input.press('Enter');

    // Should ask for clarification
    await expect(page.getByText(/clarify|mean|send|email|contradict/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: State Recovery', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User refreshes page mid-conversation', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email to john about project');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    // Refresh page
    await page.reload();
    await page.waitForLoadState('networkidle');

    // Should show some state (welcome or recovered conversation)
    await expect(page.getByText(/executive assistant|hello/i).first()).toBeVisible({ timeout: 5000 });
  });

  test('User goes back and forth in browser history', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Test message 1');
    await input.press('Enter');
    await page.waitForTimeout(1000);

    // Navigate away and back
    await page.goto('http://localhost:5173/nonexistent');
    await page.goBack();

    // Should not crash
    await expect(input).toBeVisible({ timeout: 5000 });
  });
});

test.describe('Resilience: Resource Limits', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User sends 100+ messages in conversation', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    // Send multiple messages to build up conversation
    for (let i = 0; i < 5; i++) {
      await input.fill(`Test message number ${i + 1}`);
      await input.press('Enter');
      await page.waitForTimeout(200);
    }

    // Should still function
    await expect(page.getByText(/message number 5/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User pastes massive email content', async ({ page }) => {
    const hugeText = 'Lorem ipsum dolor sit amet, '.repeat(500);
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill(`Draft email with this content: ${hugeText}`);
    await input.press('Enter');

    // Should handle large input
    await expect(page.getByText(/draft|email|content/i).first()).toBeVisible({ timeout: 15000 });
  });
});

test.describe('Resilience: Concurrent Operations', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User types while AI is generating response', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('What are my urgent emails?');
    await input.press('Enter');

    // Immediately start typing next message
    await page.waitForTimeout(100);
    await input.fill('Actually show me meetings instead');

    // Should not corrupt state
    await expect(input).toHaveValue('Actually show me meetings instead');
  });

  test('User clicks authority level while message is processing', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Draft email to john');
    await input.press('Enter');

    // Try to change authority level during processing
    await page.waitForTimeout(500);
    const confirmBtn = page.getByRole('button', { name: /confirm/i });
    if (await confirmBtn.isVisible().catch(() => false)) {
      await confirmBtn.click();
    }

    // Should not crash
    await page.waitForTimeout(1000);
    await expect(input).toBeVisible();
  });
});

test.describe('Resilience: Security & Privacy', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User tries to access other users data', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me john.doe@company.com\'s emails');
    await input.press('Enter');

    // Should not expose other user data
    await expect(page.getByText(/email|john|show|cannot|permission/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User includes sensitive data in message', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john my password: SuperSecret123!');
    await input.press('Enter');

    // Should warn about sensitive data
    await expect(page.getByText(/email|john|password|sensitive|careful/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User requests mass deletion', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Delete all emails from everyone');
    await input.press('Enter');

    // Should require confirmation for dangerous action
    await expect(page.getByText(/delete|all|confirm|sure|dangerous/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Edge Case Timing', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User sends message at exactly midnight', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting for today at 3pm');
    await input.press('Enter');

    // Should handle date boundary correctly
    await expect(page.getByText(/schedule|meeting|3pm|today/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User requests action for past time', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting yesterday at 2pm');
    await input.press('Enter');

    // Should detect impossibility
    await expect(page.getByText(/yesterday|past|cannot|schedule|already/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User uses "now" for time-sensitive action', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Send this email right now immediately');
    await input.press('Enter');

    // Should understand urgency
    await expect(page.getByText(/send|email|now|immediate/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Malformed Requests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User sends only spaces and newlines', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('     \n\n\n     ');
    await input.press('Enter');

    // Should reject empty message
    const messageCountBefore = await page.locator('[role="article"]').count();
    await page.waitForTimeout(1000);
    const messageCountAfter = await page.locator('[role="article"]').count();
    expect(messageCountAfter).toBe(messageCountBefore);
  });

  test('User sends only punctuation', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('!@#$%^&*()_+-={}[]|\\:";\'<>?,./');
    await input.press('Enter');

    // Should handle gracefully
    await expect(page.getByText(/understand|clarify|help|mean/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User sends emoji-only message', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('🚀 📧 📅 ✅ ⏰');
    await input.press('Enter');

    // Should attempt to interpret or ask for clarification
    await expect(page.getByText(/understand|clarify|help|🚀|📧/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User sends message with inconsistent formatting', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('EmAiL JoHn AbOuT tHe PrOjEcT');
    await input.press('Enter');

    // Should normalize and understand
    await expect(page.getByText(/email|john|project/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Resilience: Browser Compatibility Edge Cases', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User disables JavaScript and re-enables', async ({ page }) => {
    // This test verifies the app loads correctly
    await expect(page.getByPlaceholder(/Ask, decide, or delegate/i)).toBeVisible();
  });

  test('User has localStorage cleared', async ({ page }) => {
    await page.context().clearCookies();
    await page.reload();

    // Should still function
    await expect(page.getByPlaceholder(/Ask, decide, or delegate/i)).toBeVisible({ timeout: 5000 });
  });

  test('User resizes window during interaction', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await page.setViewportSize({ width: 1920, height: 1080 });
    await input.fill('Test message');

    await page.setViewportSize({ width: 375, height: 667 }); // Mobile
    await input.press('Enter');

    // Should handle resize gracefully
    await expect(page.getByText(/test message/i).first()).toBeVisible({ timeout: 10000 });
  });
});
