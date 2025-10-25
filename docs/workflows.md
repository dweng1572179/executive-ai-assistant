# Workflows

Detailed workflow descriptions for common scenarios.

## 1. Time-Pressing Reschedule

**Trigger**: Incoming email proposes moving a meeting, received shortly before the original time.

**Steps**:

1. **Email Arrives**
   - From: ceo@company.com
   - Subject: "Can we move our 4:00 PM meeting to 4:30 PM?"
   - Received: 3:35 PM (25 minutes before original meeting)

2. **Email Adapter** fetches the email
   - Parses sender, subject, body, timestamp

3. **Rules Engine** processes
   - Categorizes as "time_sensitive" (deadline threshold: 60 min)
   - Extracts meeting time change (4:00 → 4:30)
   - Flags for immediate user attention

4. **Calendar Adapter** checks conflicts
   - Query: events between 4:30 PM - 5:30 PM
   - Result: No conflicts found

5. **UI Displays Notification**
   - Message: "Acme sync moved 4:00 → 4:30 (in 25 mins). No conflicts. OK to reschedule?"
   - Quick Actions: [Approve] [Suggest Alt] [Decline]

6. **User Action**: Clicks "Approve"

7. **Calendar Adapter** updates event
   - Modify event time: 4:00 PM → 4:30 PM
   - Send update to attendees

8. **Email Adapter** sends confirmation
   - Draft: "Thanks, 4:30 PM works. Updated the calendar."
   - Applies executive signature
   - Sends to ceo@company.com

9. **Audit Trail** logs
   - Timestamp, action, rationale, before/after state

10. **UI Confirmation**
    - "✓ Meeting rescheduled and confirmed"

---

## 2. Triage Incoming Email

**Trigger**: New email arrives (continuous monitoring).

**Steps**:

1. **Email Adapter** polls/receives webhook
   - Fetches unread emails every 1-5 minutes

2. **Rules Engine** classifies each email
   - Apply categorization logic:
     - Urgent: high-priority sender, urgent keywords
     - Time-Sensitive: deadlines, meeting changes
     - Approval Needed: approval keywords
     - FYI: updates, digests
     - Later: everything else
     - Spam/Trash: marketing, unsubscribe links

3. **Learning Module** adjusts score
   - Check user history: has user opened similar emails?
   - Adjust category confidence based on past behavior

4. **Decision: Notify or Queue**
   - If category in user's `notify_for` list → notify
   - Else → queue for daily digest

5. **UI Action**
   - **Notify**: display alert with summary + quick actions
   - **Queue**: add to digest, no immediate alert

6. **User Interaction** (if notified)
   - Opens email → Learning Module: increase importance
   - Archives → Learning Module: reduce importance
   - Deletes → Learning Module: mark as spam-like

7. **Adapter Executes Action**
   - Archive, delete, label, or draft reply as directed

---

## 3. Daily Digest

**Trigger**: Scheduled (e.g., every weekday morning at 8:00 AM).

**Steps**:

1. **Rules Engine** gathers digest content
   - Top urgent threads (from yesterday)
   - Pending approvals (unanswered)
   - Upcoming deadlines (today + next 3 days)
   - Today's calendar risks/conflicts

2. **UI Displays Digest**
   - Section 1: Urgent Threads (3-5 items)
   - Section 2: Pending Approvals (2-4 items)
   - Section 3: Deadlines (upcoming)
   - Section 4: Calendar Summary (conflicts, important meetings)

3. **Quick Replies**
   - AI drafts 1-tap replies for common emails
   - "Approve", "Decline", "Need more info", etc.

4. **User Reviews**
   - Tap quick actions or expand for details

5. **Learning Module** tracks
   - Which digest items were opened
   - Which were acted upon
   - Adjust future digest priorities

---

## 4. Draft and Send Email

**Trigger**: User or system determines a reply is needed.

**Steps**:

1. **AI Drafting**
   - Analyze incoming email context
   - Generate reply in executive's tone
   - Propose 1-2 options if decision needed
   - Include executive signature

2. **Rules Engine Checks Confirmation Policy**
   - If recipient in `trusted_contacts` → auto-send (if policy allows)
   - Else → ask for confirmation

3. **UI Displays Draft**
   - "Draft reply to ceo@company.com:"
   - [Preview text]
   - Actions: [Send] [Edit] [Discard]

4. **User Action**: Clicks "Send"

5. **Email Adapter** sends
   - Deliver email via Gmail/O365 API

6. **Audit Trail** logs
   - Timestamp, recipient, action, draft content

7. **UI Confirmation**
   - "✓ Email sent to ceo@company.com"

---

## 5. Learning from Overrides

**Trigger**: User overrides assistant's categorization or action.

**Steps**:

1. **Assistant Action**
   - Categorized email as "Later"
   - Did not notify user

2. **User Action**
   - Manually opens email
   - Marks as "Urgent"

3. **Learning Module Detects Override**
   - Compare assistant category ("Later") vs. user category ("Urgent")
   - Record: sender, keywords, time of day, user action

4. **Update Model**
   - Increase weight for this sender
   - Add keywords to "urgent" signals
   - Adjust time-of-day importance if relevant

5. **Future Behavior**
   - Next email from this sender → higher urgency score
   - Similar keywords → more likely to notify

6. **Privacy**
   - PII redacted in logs
   - Only patterns stored, not content

---

## 6. Quiet Hours

**Trigger**: Current time enters quiet hours window (e.g., 10:00 PM - 7:00 AM).

**Steps**:

1. **Rules Engine** checks time
   - Current time: 10:15 PM
   - Quiet hours: 10:00 PM - 7:00 AM

2. **Suppress Non-Critical Notifications**
   - Urgent/Emergency: still notify
   - Everything else: queue for morning

3. **UI Behavior**
   - No pop-up notifications
   - Badge count only (if enabled)
   - Morning digest will include queued items

4. **Override for Emergencies**
   - Keywords: "emergency", "critical", "ASAP"
   - High-priority senders: still notify

---

## 7. Calendar Conflict Detection

**Trigger**: New meeting invite arrives or assistant proposes a time.

**Steps**:

1. **Calendar Adapter** fetches events
   - Query: events during proposed time window

2. **Rules Engine** analyzes conflicts
   - Check for overlapping events
   - Check for back-to-back meetings (no buffer)
   - Check for timezone mismatches

3. **UI Displays Conflict Warning**
   - "⚠️ Conflict: New meeting overlaps with Team Sync at 2:00 PM"
   - Actions: [Decline New] [Reschedule Existing] [Accept Anyway]

4. **User Action**: Selects "Reschedule Existing"

5. **Calendar Adapter** proposes alternatives
   - Find next available slot
   - Check attendee availability (if API supports)

6. **UI Displays Alternatives**
   - "Suggested times: 3:00 PM, 3:30 PM, 4:00 PM"
   - User selects 3:30 PM

7. **Calendar Adapter** updates
   - Move Team Sync to 3:30 PM
   - Accept new meeting at 2:00 PM
   - Notify attendees of changes

8. **Audit Trail** logs
   - Conflict detected, actions taken, rationale

---

## Summary

These workflows demonstrate the assistant's ability to:
- Handle time-sensitive decisions proactively
- Learn and adapt from user behavior
- Enforce user preferences and policies
- Maintain transparency via audit trails
- Operate continuously with minimal user intervention
