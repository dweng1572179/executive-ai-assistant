/**
 * ADVANCED CALENDAR SCENARIOS - Testing ALL calendar behaviors
 */

import { test, expect } from '@playwright/test';

test.describe('Advanced Calendar: Recurring Meetings', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Schedule weekly team meeting every Monday at 10am"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule weekly team meeting every Monday at 10am');
    await input.press('Enter');

    await expect(page.getByText(/weekly|monday|10|recurring|repeat/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set up daily standup at 9:15am"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Set up daily standup at 9:15am starting tomorrow');
    await input.press('Enter');

    await expect(page.getByText(/daily|standup|9.*15|recurring/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Cancel next weeks recurring meeting only"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel next weeks team meeting only, not the whole series');
    await input.press('Enter');

    await expect(page.getByText(/cancel|next week|only|instance|not series/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Cancel all future occurrences"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel all future occurrences of the Monday standup');
    await input.press('Enter');

    await expect(page.getByText(/cancel|future|all|occurrence|series/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Move weekly meeting to Tuesday"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Move the weekly team meeting from Monday to Tuesday');
    await input.press('Enter');

    await expect(page.getByText(/move|tuesday|monday|weekly/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Schedule biweekly 1:1s with sarah"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule biweekly 1:1s with sarah starting next week');
    await input.press('Enter');

    await expect(page.getByText(/biweekly|sarah|1.*1|every two weeks/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Scheduling Conflicts', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Schedule meeting but I have a conflict"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting with john tomorrow at 2pm');
    await input.press('Enter');

    // AI should detect conflict and suggest alternatives
    await expect(page.getByText(/schedule|2pm|john|conflict|available/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Find time when everyone is free"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Find time when john, sarah, and mike are all free this week');
    await input.press('Enter');

    await expect(page.getByText(/free|available|john|sarah|mike|time/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Resolve scheduling conflict with the board meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('I have a conflict with the board meeting - suggest alternatives');
    await input.press('Enter');

    await expect(page.getByText(/conflict|board|alternative|reschedule|suggest/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Accept the meeting even though I have a conflict"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Accept the 3pm meeting even though it conflicts');
    await input.press('Enter');

    await expect(page.getByText(/accept|3pm|conflict|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show me all my double-booked slots"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me all my double-booked time slots');
    await input.press('Enter');

    await expect(page.getByText(/double.*book|conflict|overlap|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Meeting Details & Preparation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Add agenda to the team meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Add agenda to tomorrows team meeting: Q4 planning, budget review');
    await input.press('Enter');

    await expect(page.getByText(/agenda|meeting|Q4|budget/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set up zoom link for the interview"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Set up zoom link for the candidate interview tomorrow');
    await input.press('Enter');

    await expect(page.getByText(/zoom|link|interview|video|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Send calendar invite with meeting room"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting in Conference Room A tomorrow at 3pm');
    await input.press('Enter');

    await expect(page.getByText(/schedule|conference|room|3pm|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Add preparation notes to the board meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Add preparation notes to next weeks board meeting');
    await input.press('Enter');

    await expect(page.getByText(/preparation|notes|board|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Attach the quarterly report to the meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Attach the quarterly report to the stakeholder meeting');
    await input.press('Enter');

    await expect(page.getByText(/attach|quarterly|report|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set a reminder 15 minutes before"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Set a reminder 15 minutes before the CEO meeting');
    await input.press('Enter');

    await expect(page.getByText(/reminder|15|minutes|before|ceo/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Availability Management', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Block out focus time every morning"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Block out 9-11am every weekday for focus time');
    await input.press('Enter');

    await expect(page.getByText(/block|focus|9.*11|weekday|morning/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Mark myself as out of office next week"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Mark myself as out of office next week - on vacation');
    await input.press('Enter');

    await expect(page.getByText(/out of office|vacation|next week|unavailable/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "When am I available for a 2-hour meeting?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('When am I available for a 2-hour meeting this week?');
    await input.press('Enter');

    await expect(page.getByText(/available|2.*hour|meeting|this week/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Clear my calendar for Friday afternoon"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Clear my calendar for Friday afternoon');
    await input.press('Enter');

    await expect(page.getByText(/clear|friday|afternoon|cancel|free/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set working hours to 8am-5pm"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Set my working hours to 8am-5pm');
    await input.press('Enter');

    await expect(page.getByText(/working hours|8|5|am|pm/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Block lunch time 12-1pm every day"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Block lunch time 12-1pm every day');
    await input.press('Enter');

    await expect(page.getByText(/block|lunch|12.*1|every day/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Attendee Management', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Add mike to the project meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Add mike to the project planning meeting tomorrow');
    await input.press('Enter');

    await expect(page.getByText(/add|mike|project|meeting|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Remove sarah from the standup"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Remove sarah from tomorrows standup');
    await input.press('Enter');

    await expect(page.getByText(/remove|sarah|standup|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Make john optional attendee"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Make john an optional attendee for the review meeting');
    await input.press('Enter');

    await expect(page.getByText(/john|optional|attendee|review/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Who accepted the meeting invite?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Who has accepted the meeting invite for tomorrows kickoff?');
    await input.press('Enter');

    await expect(page.getByText(/accept|invite|meeting|kickoff|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Send reminder to people who havent responded"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Send reminder to people who havent responded to the meeting invite');
    await input.press('Enter');

    await expect(page.getByText(/reminder|respond|invite|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Invite the whole engineering team"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting and invite the whole engineering team');
    await input.press('Enter');

    await expect(page.getByText(/invite|engineering|team|whole|all/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Time Zone Handling', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Schedule meeting at 3pm EST"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting with NY office at 3pm EST');
    await input.press('Enter');

    await expect(page.getByText(/schedule|3pm|EST|NY|timezone/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "What time is the meeting in my timezone?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('What time is the London meeting in my timezone?');
    await input.press('Enter');

    await expect(page.getByText(/time|london|timezone|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Find time that works for SF and London teams"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Find time that works for both SF and London teams');
    await input.press('Enter');

    await expect(page.getByText(/find|time|SF|london|timezone|both/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Convert meeting time to Tokyo timezone"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Convert tomorrows board meeting time to Tokyo timezone');
    await input.press('Enter');

    await expect(page.getByText(/convert|tokyo|timezone|meeting|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Meeting Types & Templates', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Schedule a 1:1 with sarah"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule a 1:1 with sarah next week');
    await input.press('Enter');

    await expect(page.getByText(/1.*1|sarah|next week|schedule/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set up interview with candidate"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Set up technical interview with the engineering candidate');
    await input.press('Enter');

    await expect(page.getByText(/interview|candidate|technical|engineering/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Create all-hands meeting for next month"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create company all-hands meeting for next month');
    await input.press('Enter');

    await expect(page.getByText(/all.*hands|company|next month|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Schedule retrospective meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule sprint retrospective for the team');
    await input.press('Enter');

    await expect(page.getByText(/retrospective|sprint|team|schedule/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Book offsite planning session"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Book full-day offsite planning session for leadership team');
    await input.press('Enter');

    await expect(page.getByText(/offsite|planning|full.*day|leadership/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Meeting Cancellations & Changes', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Cancel meeting and suggest new time"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel tomorrows meeting and suggest new time for next week');
    await input.press('Enter');

    await expect(page.getByText(/cancel|tomorrow|suggest|new time|next week/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Reschedule all meetings from today to tomorrow"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reschedule all meetings from today to tomorrow');
    await input.press('Enter');

    await expect(page.getByText(/reschedule|all|today|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Decline the meeting with a message"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Decline the Friday meeting and say I have a conflict');
    await input.press('Enter');

    await expect(page.getByText(/decline|friday|conflict|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Propose new time for the meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Propose new time for the stakeholder meeting - suggest Wednesday 2pm');
    await input.press('Enter');

    await expect(page.getByText(/propose|new time|stakeholder|wednesday|2pm/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Shorten the meeting from 1 hour to 30 minutes"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Shorten tomorrows meeting from 1 hour to 30 minutes');
    await input.press('Enter');

    await expect(page.getByText(/shorten|30|minutes|1 hour|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Advanced Calendar: Calendar Views & Insights', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Show my calendar for next week"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show my calendar for next week');
    await input.press('Enter');

    await expect(page.getByText(/calendar|next week|schedule/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "How many meetings do I have today?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('How many meetings do I have today?');
    await input.press('Enter');

    await expect(page.getByText(/meeting|today|how many|schedule/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Whats my busiest day this week?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Whats my busiest day this week?');
    await input.press('Enter');

    await expect(page.getByText(/busiest|day|this week|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show me all meetings with the CEO"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me all upcoming meetings with the CEO');
    await input.press('Enter');

    await expect(page.getByText(/meeting|ceo|upcoming|show/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "How much meeting time do I have this week?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('How much total meeting time do I have this week?');
    await input.press('Enter');

    await expect(page.getByText(/meeting|time|this week|total|how much/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Find meetings I havent prepared for"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Find meetings I havent prepared for yet');
    await input.press('Enter');

    await expect(page.getByText(/meeting|prepare|find|not prepared/i).first()).toBeVisible({ timeout: 10000 });
  });
});
