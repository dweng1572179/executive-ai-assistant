# Development Roadmap - Optimal Build Order

## Overview

This roadmap outlines the optimal order for building the Executive AI Assistant features, ensuring each phase builds upon the previous one.

---

## ✅ Phase 0: Foundation (COMPLETED)

**Status**: ✓ Complete

**What We Built:**
- Project structure and scaffolding
- Gmail OAuth integration
- GmailAdapter with full email operations
- Rules Engine for email categorization
- Unit tests (10/10 passing)
- Inbox categorization script

**Key Files:**
- `src/adapters/email_adapter.py` - GmailAdapter
- `src/core/rules_engine.py` - Categorization logic
- `scripts/categorize_inbox.py` - Demo categorization
- `scripts/test_gmail_connection.py` - Connection testing

---

## 🎯 Phase 1: Auto-Labeling (Current)

**Goal**: Automatically label emails in Gmail based on categories

**Why This Order?**
- Extends existing Gmail integration
- Provides immediate, visible value (organized inbox)
- Simple to implement (we already have categorization)
- Foundation for automation workflows

**Features to Build:**
1. Auto-labeling script that:
   - Fetches unread emails
   - Categorizes them
   - Applies Gmail labels (Urgent, Time-Sensitive, Approval, etc.)
   - Optionally archives spam

2. Continuous monitoring mode:
   - Run in background
   - Check for new emails every N minutes
   - Auto-label and organize

3. Testing:
   - Verify labels are created correctly
   - Test with various email types
   - Ensure no data loss

**Deliverables:**
- `scripts/auto_label_inbox.py` - Auto-labeling script
- `src/core/email_monitor.py` - Background monitoring
- Documentation for usage

**Estimated Time**: 1-2 hours

---

## ✅ Phase 2: Google Calendar Integration (COMPLETED)

**Status**: ✓ Complete

**Goal**: Connect to Google Calendar for event management and conflict detection

**Why This Order?**
- Similar OAuth pattern to Gmail (reuse learnings)
- Essential for time-sensitive email detection
- Needed for meeting reschedule workflows
- Completes core data sources

**Features to Build:**
1. Calendar OAuth setup:
   - Already configured in Phase 0!
   - Just need to implement adapter

2. GoogleCalendarAdapter:
   - Fetch events
   - Create/modify events
   - Check for conflicts
   - Propose reschedule times

3. Integrate with email categorization:
   - Detect meeting reschedule requests
   - Check calendar for conflicts
   - Mark as urgent if < 60 min away

4. Testing:
   - Fetch user's calendar
   - Create test event
   - Modify event
   - Delete test event

**Deliverables:**
- `src/adapters/calendar_adapter.py` - GoogleCalendarAdapter
- `scripts/test_calendar_connection.py` - Connection test
- `scripts/check_calendar_conflicts.py` - Conflict checker
- Integration with email categorization

**Estimated Time**: 2-3 hours

---

## ✅ Phase 3: AI Email Drafting (COMPLETED)

**Status**: ✓ Complete

**Goal**: Use AI to draft email replies and handle common requests

**Why This Order?**
- Requires both email and calendar data
- Can draft replies based on email content
- Can suggest meeting times using calendar availability
- More complex, needs foundation pieces

**What We Built:**
1. AI integration:
   - OpenAI API connection (GPT-4)
   - Intent detection (question, meeting_request, approval, information)
   - Context-aware prompt engineering
   - Multiple tone options (professional, friendly, concise)

2. Draft generation:
   - Analyzes incoming email content
   - Determines intent automatically
   - Generates contextual replies
   - Includes calendar availability for meeting requests
   - 90% confidence on quality drafts

3. Reply templates:
   - Quick responses (approve, decline, acknowledge, need_info)
   - Meeting reschedule templates
   - Approval templates with reasoning
   - Out-of-office templates
   - Delegation templates

4. Interactive workflow:
   - Email selection interface
   - Draft preview with intent and confidence
   - Edit mode for refinements
   - Regenerate with custom instructions
   - Send or save as draft
   - Quick response alternatives

**Key Files:**
- `src/core/ai_drafter.py` - AI drafting engine with OpenAI integration
- `src/core/prompt_templates.py` - Comprehensive email templates
- `scripts/draft_reply.py` - Interactive drafting tool
- `scripts/test_ai_drafter.py` - Test suite for AI functionality

**Test Results:**
- ✅ Intent detection: 100% accuracy on test cases
- ✅ Quick responses: All templates working
- ✅ AI draft generation: Professional, contextual replies
- ✅ Calendar integration: Suggests available times correctly

**Estimated Time**: 3-4 hours (Actual: ~3 hours)

---

## 🖥️ Phase 4: Web Dashboard (Next)

**Goal**: Visual interface to view categorized emails and manage workflows

**Why This Order?**
- All core features are working
- Can visualize everything we've built
- Good for testing and demos
- Easier than persistent overlay

**Features to Build:**
1. Flask web server:
   - Backend API for email/calendar data
   - RESTful endpoints

2. Dashboard UI:
   - View categorized emails by bucket
   - See calendar for today/week
   - Preview AI-drafted replies
   - Quick action buttons (Archive, Delete, Reply)

3. Real-time updates:
   - WebSocket for live email notifications
   - Auto-refresh on new emails

4. Responsive design:
   - Works on desktop and mobile
   - Clean, minimal interface

**Deliverables:**
- `src/api/server.py` - Flask backend
- `src/ui/dashboard/` - React/Vue frontend (or simple HTML/JS)
- `src/api/routes/` - API endpoints
- WebSocket integration for live updates

**Estimated Time**: 4-6 hours

---

## 📌 Phase 5: Persistent UI Overlay

**Goal**: Always-on-top notification panel (final production interface)

**Why Last?**
- Most complex (OS integration)
- Requires all features working
- Different approach per OS (Electron vs native)
- This is the "production" interface

**Features to Build:**
1. Cross-platform overlay:
   - Electron app for cross-platform support
   - OR: Native macOS/Windows widgets

2. Minimal, non-intrusive design:
   - Small banner at top/corner
   - Expandable on hover
   - Status indicators (OK, Needs Review, Urgent)

3. Quick actions:
   - Approve/Decline buttons
   - Reschedule meeting
   - Mark as read
   - Snooze notification

4. Preferences:
   - Position (top-left, top-right, etc.)
   - Size
   - Quiet hours
   - Notification sounds

5. System integration:
   - Auto-start on login
   - System tray icon
   - Native notifications

**Deliverables:**
- `src/ui/overlay/` - Electron app or native widgets
- System tray integration
- Auto-start configuration
- Settings panel

**Estimated Time**: 6-8 hours

---

## 🎓 Learning Module (Parallel Development)

**Goal**: Track user behavior and improve categorization over time

**When to Build**: Can be developed in parallel starting Phase 2

**Features:**
- Track user actions (open, archive, delete, override)
- Store preferences in SQLite database
- Update rules engine weights
- Export learned preferences

**Deliverables:**
- `src/core/learning.py` - Learning engine
- `src/core/database.py` - SQLite integration
- Preference export/import

**Estimated Time**: 3-4 hours

---

## 📊 Summary Timeline

| Phase | Feature | Time | Dependencies | Status |
|-------|---------|------|--------------|--------|
| 0 | Foundation | 2-3h | - | ✅ Complete |
| 1 | Auto-labeling | 1-2h | Phase 0 | ✅ Complete |
| 2 | Calendar integration | 2-3h | Phase 0 | ✅ Complete |
| 3 | AI drafting | 3-4h | Phase 1, 2 | ✅ Complete |
| 4 | Web dashboard | 4-6h | Phase 1, 2, 3 | 🎯 Next |
| 5 | UI overlay | 6-8h | All previous | Pending |
| - | Learning module | 3-4h | Phase 2+ | Pending |

**Total Estimated Time**: 20-27 hours
**Completed**: ~8-10 hours (Phases 0-3)
**Remaining**: ~14-21 hours (Phases 4-5 + Learning)

---

## 🚀 Next Steps

**Completed Phases 0-3:**
- ✅ Foundation (Gmail, Calendar, Rules Engine)
- ✅ Auto-labeling with Gmail labels
- ✅ Calendar integration with conflict detection
- ✅ AI email drafting with OpenAI

**Starting Phase 4 Next: Web Dashboard**
1. Set up Flask backend server
2. Create RESTful API endpoints
3. Build dashboard UI (React or simple HTML/JS)
4. Add real-time WebSocket updates
5. Integrate all Phase 1-3 features

**Checkpoints:**
- End of each phase: commit, push, test
- Document as we go
- User testing between phases

---

## 🎯 Success Criteria

By the end of all phases, the assistant should:
- ✅ Automatically categorize and label incoming emails
- ✅ Detect calendar conflicts and meeting changes
- ✅ Draft contextual email replies using AI
- ✅ Provide visual dashboard for management
- ✅ Run as persistent overlay with quick actions
- ✅ Learn from user behavior over time
- ✅ Handle 100+ emails/day efficiently
- ✅ Reduce executive's email time by 50%+

---

## 📝 Notes

- Each phase is independently useful
- Can deploy incrementally
- User feedback shapes later phases
- Security and privacy maintained throughout
