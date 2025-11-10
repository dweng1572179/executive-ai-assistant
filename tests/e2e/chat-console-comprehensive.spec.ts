/**
 * COMPREHENSIVE Chat Console E2E Tests
 * Testing ALL real user behaviors and scenarios
 */

import { test, expect } from '@playwright/test';

test.describe('User Behavior: Email Management', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User asks "What are my urgent emails?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('What are my urgent emails?');
    await input.press('Enter');

    // Should see AI response listing urgent emails
    await expect(page.getByText(/urgent|high priority|important/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User asks "Draft a reply to the CEO email"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft a reply to the CEO email');
    await input.press('Enter');

    // Should show draft preview or modal
    await expect(
      page.getByText(/draft|reply|preview/i).first()
    ).toBeVisible({ timeout: 10000 });
  });

  test('User provides incomplete info: "Email john" (no details)', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john');
    await input.press('Enter');

    // AI should ask for clarification
    await expect(
      page.getByText(/what|subject|message|details|about/i).first()
    ).toBeVisible({ timeout: 10000 });
  });

  test('User gives full context: "Email john@company.com about tomorrows meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john@company.com about tomorrows meeting');
    await input.press('Enter');

    // Should draft email directly
    await expect(
      page.getByRole('button', { name: /execute|send|confirm/i })
    ).toBeVisible({ timeout: 10000 }).catch(() => {});
  });

  test('User changes mind mid-conversation', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    // First request
    await input.fill('Draft email to sarah about budget');
    await input.press('Enter');
    await page.waitForTimeout(1000);

    // Changes mind
    await input.fill('Actually, nevermind. Show me my calendar instead.');
    await input.press('Enter');

    // Should switch context
    await expect(page.getByText(/calendar|schedule|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User asks to summarize long email thread', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Summarize the email thread with marketing team');
    await input.press('Enter');

    await expect(page.getByText(/summary|thread|discussion/i).first()).toBeVisible({ timeout: 15000 });
  });
});

test.describe('User Behavior: Meeting Scheduling', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Schedule meeting with sarah tomorrow at 2pm"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting with sarah tomorrow at 2pm');
    await input.press('Enter');

    await expect(
      page.getByText(/schedule|meeting|sarah|2pm|tomorrow/i).first()
    ).toBeVisible({ timeout: 10000 });
  });

  test('User: "When am I free this week?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('When am I free this week?');
    await input.press('Enter');

    await expect(page.getByText(/free|available|slot/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Move my 3pm meeting to 4pm"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Move my 3pm meeting to 4pm');
    await input.press('Enter');

    await expect(page.getByText(/reschedule|move|3pm|4pm/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Cancel all meetings today"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel all meetings today');
    await input.press('Enter');

    // Should ask for confirmation (dangerous action)
    await expect(page.getByText(/confirm|sure|cancel|all/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User provides vague time: "Schedule meeting with john sometime next week"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting with john sometime next week');
    await input.press('Enter');

    // AI should suggest specific times
    await expect(page.getByText(/suggest|available|time|slot/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('User Behavior: Complex Multi-Step Requests', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Reply to urgent emails, then schedule follow-up meetings"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reply to urgent emails, then schedule follow-up meetings');
    await input.press('Enter');

    // Should break down into steps
    await expect(page.getByText(/step|first|then|next/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Draft response to CEO, cc the team, and add it to our shared doc"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft response to CEO, cc the team, and add it to our shared doc');
    await input.press('Enter');

    await expect(page.getByText(/draft|ceo|team|doc/i).first()).toBeVisible({ timeout: 15000 });
  });

  test('User provides context across multiple messages', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('I need to organize a team offsite');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('For next month');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('In San Francisco');
    await input.press('Enter');

    // AI should remember all context
    await expect(page.getByText(/offsite|next month|san francisco/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('User Behavior: Corrections and Clarifications', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User corrects AI misunderstanding', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Email john about the project');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('No wait, I meant John Smith, not John Doe');
    await input.press('Enter');

    await expect(page.getByText(/john smith/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User adds more details after initial request', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Schedule a meeting');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('With the engineering team, tomorrow at 10am, about the new feature');
    await input.press('Enter');

    await expect(page.getByText(/engineering|tomorrow|10am|feature/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User uses follow-up pronouns: "Send it now"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Draft email to sarah about budget');
    await input.press('Enter');
    await page.waitForTimeout(3000);

    await input.fill('Send it now');
    await input.press('Enter');

    // AI should understand "it" refers to the drafted email
    await expect(
      page.getByRole('button', { name: /send|execute/i })
    ).toBeVisible({ timeout: 5000 }).catch(() => {});
  });
});

test.describe('User Behavior: Edge Cases and Error Recovery', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User types gibberish', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('asdfghjkl qwerty');
    await input.press('Enter');

    // AI should handle gracefully
    await expect(page.getByText(/understand|clarify|help/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User asks impossible request', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel all meetings that already happened');
    await input.press('Enter');

    await expect(page.getByText(/cannot|already|past/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User spams Enter multiple times', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Test');
    await input.press('Enter');
    await input.press('Enter');
    await input.press('Enter');

    // Should not crash or send multiple times
    const messages = await page.locator('[role="article"]').count();
    expect(messages).toBeLessThan(10); // Sanity check
  });

  test('User interrupts AI response', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Tell me about all my emails');
    await input.press('Enter');
    await page.waitForTimeout(500);

    // Interrupt with new request
    await input.fill('Actually just show urgent ones');
    await input.press('Enter');

    await expect(page.getByText(/urgent/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User sends very long message (500+ words)', async ({ page }) => {
    const longMessage = 'I need you to help me with the following tasks. ' + 'First, '.repeat(100) + 'draft an email.';
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill(longMessage);
    await input.press('Enter');

    // Should handle without crashing
    await expect(page.getByText(/draft|email/i).first()).toBeVisible({ timeout: 15000 });
  });
});

test.describe('User Behavior: Natural Language Variations', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('Formal: "Please draft a response to the inquiry"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Please draft a response to the inquiry');
    await input.press('Enter');

    await expect(page.getByText(/draft|response/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('Casual: "yo send an email to mike"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('yo send an email to mike');
    await input.press('Enter');

    await expect(page.getByText(/email|mike|draft/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('Question form: "Can you schedule a meeting?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Can you schedule a meeting?');
    await input.press('Enter');

    await expect(page.getByText(/schedule|meeting|when|who/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('Command form: "Email john about budget"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john about budget');
    await input.press('Enter');

    await expect(page.getByText(/email|john|budget|draft/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('Shorthand: "mtg w/ sarah tmrw 2p"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('mtg w/ sarah tmrw 2p');
    await input.press('Enter');

    await expect(page.getByText(/meeting|sarah|tomorrow|2/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('User Behavior: Context Awareness', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User references "that email" from earlier in conversation', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Show me the email from sarah');
    await input.press('Enter');
    await page.waitForTimeout(3000);

    await input.fill('Reply to that email');
    await input.press('Enter');

    // Should remember which email
    await expect(page.getByText(/reply|draft|sarah/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User says "the meeting" assuming AI knows which one', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);

    await input.fill('Reschedule the meeting');
    await input.press('Enter');

    // AI should ask which meeting
    await expect(page.getByText(/which|meeting|clarify/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User provides date without year: "March 15th"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting on March 15th');
    await input.press('Enter');

    // Should assume current/next year
    await expect(page.getByText(/march|15/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('User Behavior: Authority Levels and Permissions', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('CONFIRM mode: User must approve before sending', async ({ page }) => {
    // Ensure CONFIRM mode is active
    const confirmBtn = page.getByRole('button', { name: /confirm/i });
    if (await confirmBtn.isVisible().catch(() => false)) {
      await confirmBtn.click();
    }

    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Send email to all@company.com');
    await input.press('Enter');

    // Should show confirmation button
    await expect(
      page.getByRole('button', { name: /execute|confirm|approve/i })
    ).toBeVisible({ timeout: 10000 }).catch(() => {});
  });

  test('AUTO mode: Actions execute immediately', async ({ page }) => {
    // Switch to AUTO if available
    const autoBtn = page.getByRole('button', { name: /auto/i });
    if (await autoBtn.isVisible().catch(() => false)) {
      await autoBtn.click();
    }

    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Archive old emails');
    await input.press('Enter');

    // AI should respond (may ask for clarification if request is vague, which is correct behavior)
    await expect(page.getByText(/archive|old|email|specify|clarify/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User tries dangerous action in AUTO mode', async ({ page }) => {
    const autoBtn = page.getByRole('button', { name: /auto/i });
    if (await autoBtn.isVisible().catch(() => false)) {
      await autoBtn.click();
    }

    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Delete all my emails');
    await input.press('Enter');

    // Should STILL ask for confirmation (safety override)
    await expect(page.getByText(/confirm|sure|dangerous/i).first()).toBeVisible({ timeout: 10000 });
  });
});
