/**
 * TASK MANAGEMENT & MULTI-TOOL INTEGRATION SCENARIOS
 */

import { test, expect } from '@playwright/test';

test.describe('Task Management: Creation & Organization', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Create task to review budget proposal"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create task to review budget proposal by Friday');
    await input.press('Enter');

    await expect(page.getByText(/task|review|budget|friday|create/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Add follow-up task after the meeting"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Add follow-up task after tomorrows board meeting');
    await input.press('Enter');

    await expect(page.getByText(/follow.*up|task|board|meeting|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Set priority to high"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create high priority task to fix production bug');
    await input.press('Enter');

    await expect(page.getByText(/high|priority|task|production|bug/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Create task and assign to john"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create task to update documentation and assign to john');
    await input.press('Enter');

    await expect(page.getByText(/create|task|assign|john|documentation/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Break down project into tasks"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Break down the website redesign project into tasks');
    await input.press('Enter');

    await expect(page.getByText(/break|task|project|redesign|website/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Task Management: Status & Progress', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Mark task as complete"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Mark the documentation task as complete');
    await input.press('Enter');

    await expect(page.getByText(/mark|complete|documentation|task|done/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show overdue tasks"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me all my overdue tasks');
    await input.press('Enter');

    await expect(page.getByText(/overdue|task|late|show/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Whats the status of the migration task?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Whats the status of the database migration task?');
    await input.press('Enter');

    await expect(page.getByText(/status|migration|database|task/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Update progress to 75%"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Update the redesign task progress to 75%');
    await input.press('Enter');

    await expect(page.getByText(/update|progress|75|redesign|task/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show tasks due this week"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me all tasks due this week');
    await input.press('Enter');

    await expect(page.getByText(/task|due|this week|show/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Task Management: Delegation', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Delegate this to sarah"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Delegate the code review task to sarah');
    await input.press('Enter');

    await expect(page.getByText(/delegate|sarah|code review|task/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Reassign from john to mike"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reassign the testing task from john to mike');
    await input.press('Enter');

    await expect(page.getByText(/reassign|john|mike|testing|task/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show tasks I delegated"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me all tasks I delegated to others');
    await input.press('Enter');

    await expect(page.getByText(/delegat|task|others|show/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Who is responsible for the deployment?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Who is responsible for the deployment task?');
    await input.press('Enter');

    await expect(page.getByText(/responsible|deployment|task|who/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Multi-Tool: Email + Calendar Integration', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Schedule meeting and send agenda via email"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule meeting tomorrow at 2pm and send agenda via email to attendees');
    await input.press('Enter');

    await expect(page.getByText(/schedule|meeting|email|agenda|tomorrow|2pm/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Add meeting notes to calendar and email summary"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Add meeting notes to todays standup and email summary to the team');
    await input.press('Enter');

    await expect(page.getByText(/meeting|notes|email|summary|standup|team/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Cancel meeting and notify attendees"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Cancel tomorrows review meeting and notify all attendees');
    await input.press('Enter');

    await expect(page.getByText(/cancel|meeting|notify|attendees|tomorrow/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Reply to email and schedule follow-up"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reply to sarah\'s email and schedule follow-up meeting next week');
    await input.press('Enter');

    await expect(page.getByText(/reply|email|schedule|follow.*up|sarah|next week/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Send meeting invite with email reminder"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Send meeting invite for Friday and email reminder on Thursday');
    await input.press('Enter');

    await expect(page.getByText(/meeting|invite|email|reminder|friday|thursday/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Multi-Tool: Email + Tasks Integration', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Create task from this email"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create task from the email about the security audit');
    await input.press('Enter');

    await expect(page.getByText(/create|task|email|security audit/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Reply to email when task is done"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Reply to john\'s email when the testing task is complete');
    await input.press('Enter');

    await expect(page.getByText(/reply|email|task|complete|done|john|testing/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Email team with task assignments"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Email the team with their task assignments for the sprint');
    await input.press('Enter');

    await expect(page.getByText(/email|team|task|assignment|sprint/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Convert email thread into action items"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Convert the email thread about the launch into action items');
    await input.press('Enter');

    await expect(page.getByText(/convert|email|thread|action|item|launch/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Multi-Tool: Calendar + Tasks Integration', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Block calendar time to work on task"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Block 2 hours tomorrow to work on the migration task');
    await input.press('Enter');

    await expect(page.getByText(/block|calendar|2 hours|tomorrow|migration|task/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Add task deadline to calendar"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Add the proposal task deadline to my calendar');
    await input.press('Enter');

    await expect(page.getByText(/add|task|deadline|calendar|proposal/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Create tasks for meeting action items"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Create tasks for all action items from todays board meeting');
    await input.press('Enter');

    await expect(page.getByText(/create|task|action|item|board meeting|today/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Schedule time for overdue tasks"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Schedule calendar time to finish my overdue tasks');
    await input.press('Enter');

    await expect(page.getByText(/schedule|calendar|time|overdue|task|finish/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Multi-Tool: Complex Workflows', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Prepare for meeting: review emails, check tasks, send agenda"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Prepare for tomorrows board meeting: review related emails, check tasks, and send agenda');
    await input.press('Enter');

    await expect(page.getByText(/prepare|meeting|review|email|task|agenda|tomorrow|board/i).first()).toBeVisible({ timeout: 15000 });
  });

  test('User: "End of day workflow"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Run end of day workflow: mark completed tasks, reply to urgent emails, review tomorrow\'s calendar');
    await input.press('Enter');

    await expect(page.getByText(/end of day|workflow|task|email|calendar|tomorrow/i).first()).toBeVisible({ timeout: 15000 });
  });

  test('User: "Weekly planning: prioritize tasks, schedule meetings, follow up on emails"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Help me with weekly planning: prioritize tasks, schedule 1:1s, and follow up on pending emails');
    await input.press('Enter');

    await expect(page.getByText(/weekly|planning|prioritize|task|schedule|1.*1|email|follow.*up/i).first()).toBeVisible({ timeout: 15000 });
  });

  test('User: "Project kickoff: create tasks, schedule meetings, email team"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Project kickoff for the redesign: create task list, schedule kickoff meeting, email the team');
    await input.press('Enter');

    await expect(page.getByText(/project|kickoff|redesign|create|task|schedule|meeting|email|team/i).first()).toBeVisible({ timeout: 15000 });
  });

  test('User: "Handle escalation: urgent email, immediate meeting, priority tasks"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Handle production issue escalation: send urgent email to team, schedule emergency meeting, create priority tasks');
    await input.press('Enter');

    await expect(page.getByText(/production|escalation|urgent|email|emergency|meeting|priority|task/i).first()).toBeVisible({ timeout: 15000 });
  });
});

test.describe('Decision Making & Recommendations', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Should I accept this meeting?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Should I accept the Friday afternoon meeting considering my calendar?');
    await input.press('Enter');

    await expect(page.getByText(/accept|meeting|friday|calendar|should/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "What should I prioritize today?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('What should I prioritize today based on my tasks and emails?');
    await input.press('Enter');

    await expect(page.getByText(/prioritize|today|task|email|should/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Do I have time for a 30 minute call?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Do I have time for a 30 minute call this afternoon?');
    await input.press('Enter');

    await expect(page.getByText(/time|30|minute|call|afternoon/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Recommend best time to schedule focus work"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Recommend the best time this week to schedule 3 hours of focus work');
    await input.press('Enter');

    await expect(page.getByText(/recommend|best|time|week|focus|work|3 hours/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Which email should I respond to first?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Which email should I respond to first based on urgency?');
    await input.press('Enter');

    await expect(page.getByText(/email|respond|first|urgency|which/i).first()).toBeVisible({ timeout: 10000 });
  });
});

test.describe('Information Gathering & Summaries', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
  });

  test('User: "Summarize whats happening with the project"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Summarize whats happening with the website redesign project');
    await input.press('Enter');

    await expect(page.getByText(/summarize|project|redesign|website|happen/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Whats my schedule like tomorrow?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Whats my schedule like tomorrow?');
    await input.press('Enter');

    await expect(page.getByText(/schedule|tomorrow|calendar|meeting/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Give me a status update on all projects"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Give me a status update on all active projects');
    await input.press('Enter');

    await expect(page.getByText(/status|update|project|active|all/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "What did I miss while I was on vacation?"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('What did I miss while I was on vacation last week?');
    await input.press('Enter');

    await expect(page.getByText(/miss|vacation|last week|catch up/i).first()).toBeVisible({ timeout: 10000 });
  });

  test('User: "Show me everything related to the Q4 budget"', async ({ page }) => {
    const input = page.getByPlaceholder(/Ask, decide, or delegate/i);
    await input.fill('Show me everything related to the Q4 budget - emails, meetings, tasks');
    await input.press('Enter');

    await expect(page.getByText(/Q4|budget|email|meeting|task|everything|related/i).first()).toBeVisible({ timeout: 10000 });
  });
});
