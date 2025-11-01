# Phase 2: Core Assistant Features

## 🎯 Goal
Transform the HUD from "beautiful UI" to "functional assistant" by connecting real data and implementing actions.

---

## 📋 Sprint 1: Connect Real Data (Starting Now)

### Task 1: Update Suggestions Component ⏳
**File**: `src/renderer/components/Suggestions/Suggestions.tsx`

**Changes**:
```tsx
// Before: Mock data
const mockSuggestions = [...]

// After: Real data from API
const { data, loading } = useEmails();
const urgentEmails = data?.emails?.urgent || [];
```

**Output**: Show real urgent emails as suggestions

---

### Task 2: Update Notifications Component ⏳
**File**: `src/renderer/components/Notifications/Notifications.tsx`

**Changes**:
```tsx
// Before: Mock notifications
const mockNotifications = [...]

// After: Real data from API
const { data, loading } = useEmails();
const notifications = [
  ...data?.emails?.urgent || [],
  ...data?.emails?.time_sensitive || [],
  ...data?.emails?.approval || []
]
```

**Output**: Show real email notifications with priority badges

---

### Task 3: Update Header "Now/Next" ⏳
**File**: `src/renderer/components/Header/Header.tsx`

**Changes**:
```tsx
// Before: Static "No urgent items"
<span>Now: No urgent items</span>

// After: Real calendar data
const { data } = useCalendarEvents(1);
const nextEvent = data?.events?.[0];
<span>Next: {nextEvent?.title} at {time}</span>
```

**Output**: Show next calendar event in header

---

### Task 4: Add Loading States ⏳
**All Components**

Add skeleton loaders:
```tsx
if (loading) {
  return <SkeletonCard />;
}
```

---

### Task 5: Add Error States ⏳
**All Components**

Add error handling:
```tsx
if (error) {
  return <ErrorMessage error={error} onRetry={refetch} />;
}
```

---

## 🎬 Sprint 2: Implement Email Actions

### Backend Requirements First

Need these Flask endpoints:
```python
POST /api/actions
{
  "type": "archive" | "label" | "send" | "delete",
  "target": "email_id",
  "params": {...}
}
```

### UI Components Needed

1. **Confirmation Dialog** (Headless UI)
2. **Toast Notifications** (for success/error)
3. **Draft Preview Modal**

### Implementation Order

1. Archive action (simplest)
2. Label action
3. Draft reply (with preview)
4. Send reply (with confirmation)
5. Delete (with always-ask)

---

## 🎬 Sprint 3: Implement Calendar Operations

### Backend Requirements

```python
POST /api/calendar/reschedule
POST /api/calendar/create
GET  /api/calendar/conflicts
```

### UI Components Needed

1. **Time Picker** (Headless UI Combobox)
2. **Date Picker**
3. **Conflict Warning Component**

---

## 🎬 Sprint 4: Wire AI Chat

### Backend Integration

```python
POST /api/chat
{
  "message": "Summarize urgent emails",
  "context": ["gmail", "calendar"]
}

Response:
{
  "response": "You have 3 urgent emails...",
  "actions": [
    {"label": "View all", "type": "navigate", "target": "/emails/urgent"}
  ]
}
```

### UI Updates

1. Connect sendChatMessage to real API
2. Parse action buttons from response
3. Add streaming support (optional)
4. Add suggested prompts

---

## ✅ Definition of Done

### Sprint 1 (Connect Data)
- [ ] Suggestions show real Gmail data
- [ ] Notifications show real Gmail data
- [ ] Header shows real calendar data
- [ ] Loading skeletons work
- [ ] Error states work with retry

### Sprint 2 (Email Actions)
- [ ] Archive works end-to-end
- [ ] Label works
- [ ] Draft works with preview
- [ ] Send works with confirmation
- [ ] Delete works with confirmation
- [ ] Toast notifications show success/error

### Sprint 3 (Calendar)
- [ ] Reschedule works
- [ ] Create event works
- [ ] Conflicts are detected
- [ ] Timezone handling works

### Sprint 4 (AI Chat)
- [ ] Chat sends to backend API
- [ ] Responses render correctly
- [ ] Action buttons work
- [ ] Suggested prompts show

---

## 🚀 Let's Start!

**First task**: Update Suggestions component to use real data.

Ready to implement?
