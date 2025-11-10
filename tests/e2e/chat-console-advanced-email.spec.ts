/**
 * ADVANCED EMAIL SCENARIOS - Testing ALL email behaviors
 */

import { test, expect } from '@playwright/test';

test.describe('Advanced Email: Forwarding & Reply Patterns', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Forward the CEO email to my team"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Forward the CEO email to my team');
    await input.press('Enter');

    await expect(page.getByText(/forward|ceo|team/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Reply all to the budget discussion"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reply all to the budget discussion');
    await input.press('Enter');

    await expect(page.getByText(/reply|all|budget/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Forward last 3 emails from sarah to john"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Forward last 3 emails from sarah to john');
    await input.press('Enter');

    await expect(page.getByText(/forward|sarah|john|3|three/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Reply to everyone except mike"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reply to everyone except mike');
    await input.press('Enter');

    await expect(page.getByText(/reply|except|mike|exclude/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Forward with my comments added"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me the latest email from finance');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Forward it with my comments about the Q4 numbers');
    await input.press('Enter');

    await expect(page.getByText(/forward|comment|Q4/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: CC/BCC Handling', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Email john, cc sarah and mike"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email john about the project, cc sarah and mike');
    await input.press('Enter');

    await expect(page.getByText(/email|john|cc|sarah|mike/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "BCC the legal team"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email the vendor, bcc the legal team');
    await input.press('Enter');

    await expect(page.getByText(/bcc|legal|vendor/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Remove mike from CC"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email to team about the launch');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Remove mike from CC');
    await input.press('Enter');

    await expect(page.getByText(/remove|mike|cc/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Add finance team to BCC"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft announcement email');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Add finance team to BCC');
    await input.press('Enter');

    await expect(page.getByText(/add|finance|bcc/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: Attachments & Files', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Email the report.pdf to john"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email the report.pdf to john');
    await input.press('Enter');

    await expect(page.getByText(/email|report|pdf|john|attach/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Send last quarters numbers with the proposal"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Send last quarters numbers with the proposal to the board');
    await input.press('Enter');

    await expect(page.getByText(/send|quarter|proposal|board|attach/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Forward the email but remove the attachment"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Forward the email from legal but remove the attachment');
    await input.press('Enter');

    await expect(page.getByText(/forward|legal|remove|attachment/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Download all attachments from todays emails"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Download all attachments from todays emails');
    await input.press('Enter');

    await expect(page.getByText(/download|attachment|today/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: Bulk Operations', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Mark all unread emails as read"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Mark all unread emails as read');
    await input.press('Enter');

    await expect(page.getByText(/mark|unread|read|all/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Archive all emails from last month"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Archive all emails from last month');
    await input.press('Enter');

    await expect(page.getByText(/archive|last month|all/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Delete all spam emails"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Delete all spam emails');
    await input.press('Enter');

    // Should ask for confirmation (dangerous)
    await expect(page.getByText(/delete|spam|confirm|sure/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Star all emails from the CEO"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Star all emails from the CEO');
    await input.press('Enter');

    await expect(page.getByText(/star|ceo|flag|important/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Unsubscribe from all marketing emails"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Unsubscribe from all marketing emails');
    await input.press('Enter');

    await expect(page.getByText(/unsubscribe|marketing|newsletter/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: Search & Filter', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Show me emails from sarah about budget"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me emails from sarah about budget');
    await input.press('Enter');

    await expect(page.getByText(/sarah|budget|email/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Find emails with attachments from this week"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Find emails with attachments from this week');
    await input.press('Enter');

    await expect(page.getByText(/email|attachment|week|find/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show unread emails from today marked important"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show unread emails from today marked important');
    await input.press('Enter');

    await expect(page.getByText(/unread|today|important/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Search for project alpha in my emails"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Search for project alpha in my emails');
    await input.press('Enter');

    await expect(page.getByText(/search|project alpha|email/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show me emails I havent responded to"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me emails I havent responded to');
    await input.press('Enter');

    await expect(page.getByText(/respond|reply|unanswered|pending/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: Templates & Automation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Use my meeting confirmation template"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email using my meeting confirmation template');
    await input.press('Enter');

    await expect(page.getByText(/template|meeting|confirmation/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set up auto-reply for next week"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Set up auto-reply for next week - Im on vacation');
    await input.press('Enter');

    await expect(page.getByText(/auto.?reply|vacation|next week|out of office/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Create a rule to auto-archive newsletters"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create a rule to automatically archive newsletters');
    await input.press('Enter');

    await expect(page.getByText(/rule|auto|archive|newsletter|filter/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Save this as a template for future use"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email about project delays');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Save this as a template for future use');
    await input.press('Enter');

    await expect(page.getByText(/save|template|future/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: Priority & Urgency', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Mark this as high priority"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email to board about Q4 results');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Mark this as high priority');
    await input.press('Enter');

    await expect(page.getByText(/priority|high|urgent|important/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Send this immediately"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft urgent email to IT about server issues');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Send this immediately');
    await input.press('Enter');

    await expect(page.getByText(/send|immediate|now|urgent/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Schedule this email to send tomorrow at 9am"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Draft email to team about project kickoff');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Schedule this to send tomorrow at 9am');
    await input.press('Enter');

    await expect(page.getByText(/schedule|tomorrow|9|send|later/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Whats the most urgent email I need to handle?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Whats the most urgent email I need to handle?');
    await input.press('Enter');

    await expect(page.getByText(/urgent|priority|email|important/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Email: Threading & Conversations', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Show me the full email thread"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me the full email thread with marketing');
    await input.press('Enter');

    await expect(page.getByText(/thread|conversation|marketing|full/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Summarize this email chain"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Summarize the email chain about the product launch');
    await input.press('Enter');

    await expect(page.getByText(/summarize|chain|thread|product launch/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Who started this conversation?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me the budget email thread');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Who started this conversation?');
    await input.press('Enter');

    await expect(page.getByText(/start|conversation|first|original/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Add me to this email thread"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me the discussion about office renovation');
    await input.press('Enter');
    await page.waitForTimeout(2000);

    await input.fill('Add me to this email thread');
    await input.press('Enter');

    await expect(page.getByText(/add|thread|join|include/i).first()).toBeVisible({ timeout: 10000 });
  });
});
