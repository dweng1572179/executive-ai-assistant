# Feature Flags System

Comprehensive guide to the feature flags system for safe gradual rollout.

---

## Overview

The feature flags system enables you to:
- **Toggle features on/off** without code changes
- **Roll out features gradually** to users
- **A/B test** different implementations
- **Manage dependencies** between features
- **Import/export** configurations for backup

---

## Quick Start

### 1. Check if a Feature is Enabled

```tsx
import { useFeatureFlag } from '../hooks/useFeatureFlags';

function MyComponent() {
  const enhancedMode = useFeatureFlag('morning_brief_enhanced');

  return (
    <div>
      {enhancedMode && <EnhancedFeatures />}
      <StandardFeatures />
    </div>
  );
}
```

### 2. Access All Flags

```tsx
import { useFeatureFlags } from '../hooks/useFeatureFlags';

function SettingsPanel() {
  const { flags, toggleFlag } = useFeatureFlags();

  return (
    <div>
      {flags.calendar_fast_path && <FastPathIndicator />}
      <button onClick={() => toggleFlag('demo_mode')}>
        Toggle Demo Mode
      </button>
    </div>
  );
}
```

### 3. Conditionally Render Entire Components

```tsx
import { withFeatureFlag } from '../hooks/useFeatureFlags';

const EnhancedMorningBrief = withFeatureFlag(
  MorningBrief,
  'morning_brief_enhanced'
);

// Component only renders if flag is enabled
<EnhancedMorningBrief {...props} />
```

---

## Available Feature Flags

### 📅 Scheduling & Calendar (M1)

| Flag | Default | Description |
|------|---------|-------------|
| `calendar_fast_path` | `false` | Auto-send reschedules in <60s for trusted contacts |
| `calendar_weekly_audit` | `false` | Weekly calendar hygiene checks |
| `multi_calendar_support` | `false` | Manage work + personal calendars ⚠️ Requires restart |

### 📧 Inbox Command (M2)

| Flag | Default | Description |
|------|---------|-------------|
| `inbox_action_extraction` | `true` | Extract tasks from emails automatically |
| `inbox_draft_in_voice` | `false` | Compose drafts using voice input (requires `on_device_speech`) |
| `inbox_relationship_memory` | `false` | Learn per-contact preferences |

### 🎥 Meeting Intelligence (M3)

| Flag | Default | Description |
|------|---------|-------------|
| `meeting_overlay_live_prompts` | `false` | AI "what to say" suggestions during meetings 🔶 Beta |
| `meeting_live_transcription` | `false` | Real-time speech-to-text (requires `on_device_speech`) 🔶 Beta |
| `meeting_pre_briefs` | `true` | Context and attendee bios before meetings |
| `meeting_post_notes` | `false` | Structured meeting summaries with action items |

### 📊 Business Data Hub (M4)

| Flag | Default | Description |
|------|---------|-------------|
| `business_data_kpi_dashboard` | `true` | Live metrics from Shopify, Stripe, HubSpot |
| `business_data_crm_integration` | `false` | HubSpot/Salesforce deal/contact data ⚠️ Requires restart |
| `business_data_docs_search` | `false` | Search Notion, Google Drive, Dropbox |
| `business_data_comms_integration` | `false` | Pull mentions from Slack/Teams/Discord ⚠️ Requires restart |

### 🎯 Priority & Planning (M5)

| Flag | Default | Description |
|------|---------|-------------|
| `autoschedule_tasks_to_calendar` | `false` | Auto-block calendar time for tasks |
| `priority_engine_advanced` | `false` | 6-signal priority engine with ML 🔶 Beta |
| `morning_brief_enhanced` | `true` | CRM updates, market data, timebox plans |
| `end_of_day_rollover` | `false` | Daily review and tomorrow planning at 5:30 PM |

### 🔒 Safety & Trust (F)

| Flag | Default | Description |
|------|---------|-------------|
| `zero_retention_mode` | `false` | Never store raw data; on-device only ⚠️ Requires restart |
| `on_device_speech` | `false` | Local Whisper for speech-to-text ⚠️ Requires restart |
| `audit_logging` | `true` | Log all actions to local database |
| `pii_redaction` | `true` | Redact SSN, credit cards, API keys from logs |

### 🛠️ Developer Tools

| Flag | Default | Description |
|------|---------|-------------|
| `demo_mode` | `true` | Use mock data instead of real APIs |
| `debug_logging` | `false` | Verbose console logging |

---

## Flag Metadata

Each flag has metadata:

```typescript
interface FeatureFlagMetadata {
  name: string;              // Display name
  description: string;       // User-friendly description
  category: string;          // Grouping category
  requiresRestart?: boolean; // Needs app restart to apply
  dependencies?: string[];   // Other flags that must be enabled
  betaWarning?: string;      // Warning message for beta features
}
```

---

## Managing Flags

### UI (Recommended)

1. Click **Settings** (⚙️) in the HUD header
2. Toggle flags in the Feature Flags Panel
3. Flags are saved to localStorage automatically

### Programmatically

```typescript
import { featureFlagsService } from '../services/config/FeatureFlagsService';

// Get all flags
const flags = featureFlagsService.getFlags();

// Check specific flag
if (featureFlagsService.isEnabled('calendar_fast_path')) {
  // ...
}

// Toggle a flag
featureFlagsService.toggleFlag('demo_mode');

// Set multiple flags
featureFlagsService.setFlags({
  demo_mode: false,
  debug_logging: true,
});

// Reset to defaults
featureFlagsService.resetToDefaults();
```

### Export/Import

**Export** (for backup):
```typescript
const json = featureFlagsService.export();
// Save to file or share with team
```

**Import** (from backup):
```typescript
featureFlagsService.import(jsonString);
```

Or use the UI:
1. Settings → Feature Flags
2. Click **Export** → saves JSON file
3. Click **Import** → paste JSON → Import

---

## Dependencies

Some flags depend on others and will auto-enable them:

| Flag | Requires |
|------|----------|
| `inbox_draft_in_voice` | `on_device_speech` |
| `meeting_live_transcription` | `on_device_speech` |

Example: Enabling `meeting_live_transcription` automatically enables `on_device_speech`.

---

## Restart Required Flags

These flags modify core services and need app restart:

- `multi_calendar_support`
- `business_data_crm_integration`
- `business_data_comms_integration`
- `zero_retention_mode`
- `on_device_speech`

**Warning**: You'll see a notification when toggling these flags.

---

## Beta Warnings

Beta features show warnings in the UI:

- `meeting_overlay_live_prompts` - May require meeting window permissions
- `meeting_live_transcription` - Requires explicit consent from participants
- `priority_engine_advanced` - Learning from your behavior
- `zero_retention_mode` - May reduce AI quality; no cloud fallback

---

## Storage

Flags are stored in **localStorage** at key:
```
executive_assistant_feature_flags
```

Data structure:
```json
{
  "calendar_fast_path": false,
  "inbox_action_extraction": true,
  "demo_mode": true,
  ...
}
```

---

## Best Practices

### For Developers

1. **Always check flags** before rendering new features
2. **Use `useFeatureFlag`** for single flag checks (optimized)
3. **Use `useFeatureFlags`** when toggling or accessing multiple flags
4. **Add metadata** for new flags in `FeatureFlagsService.ts`
5. **Default to `false`** for new features (opt-in)
6. **Set `demo_mode: true`** for safe defaults

### For Users

1. **Start with defaults** - carefully curated for safety
2. **Enable one flag at a time** - easier to troubleshoot
3. **Read beta warnings** - understand risks
4. **Export configs** - backup before changes
5. **Restart when required** - some flags need it

---

## Examples

### Example 1: Conditional UI Section

```tsx
import { useFeatureFlag } from '../hooks/useFeatureFlags';

function Dashboard() {
  const showKPIs = useFeatureFlag('business_data_kpi_dashboard');

  return (
    <div>
      <Header />
      {showKPIs && <KPIDashboard />}
      <MainContent />
    </div>
  );
}
```

### Example 2: Feature Gate with Message

```tsx
import { useFeatureFlag } from '../hooks/useFeatureFlags';

function VoiceInput() {
  const voiceEnabled = useFeatureFlag('inbox_draft_in_voice');

  if (!voiceEnabled) {
    return (
      <div className="p-4 bg-gray-100 rounded">
        <p>Voice input is disabled.</p>
        <p className="text-sm text-gray-600">
          Enable in Settings → Feature Flags → "Draft-in-Voice"
        </p>
      </div>
    );
  }

  return <VoiceRecorder />;
}
```

### Example 3: Progressive Enhancement

```tsx
import { useFeatureFlags } from '../hooks/useFeatureFlags';

function EmailList() {
  const { flags } = useFeatureFlags();

  return (
    <div>
      {emails.map(email => (
        <EmailCard
          key={email.id}
          email={email}
          showActions={flags.inbox_action_extraction}
          voiceReply={flags.inbox_draft_in_voice}
          relationshipData={
            flags.inbox_relationship_memory
              ? getContactMemory(email.from)
              : undefined
          }
        />
      ))}
    </div>
  );
}
```

### Example 4: Service-Level Gating

```tsx
// src/renderer/services/email/EmailService.ts
import { featureFlagsService } from '../config/FeatureFlagsService';

class EmailService {
  async sendEmail(draft: EmailDraft) {
    // Check fast-path eligibility
    if (featureFlagsService.isEnabled('calendar_fast_path')) {
      const contact = await this.getContact(draft.to);
      if (contact.trustScore > 70) {
        // Auto-send in fast-path mode
        return this.autoSend(draft);
      }
    }

    // Default: require confirmation
    return this.sendWithConfirmation(draft);
  }
}
```

---

## Troubleshooting

### Flags Not Persisting

**Cause**: localStorage quota exceeded or disabled
**Fix**: Check browser/Electron settings; clear old data

### Flag Enabled But Feature Not Working

**Cause**: Dependencies not met or restart required
**Fix**:
1. Check metadata for dependencies
2. Enable required flags
3. Restart app if needed

### Can't Import Config

**Cause**: Invalid JSON format
**Fix**: Validate JSON syntax; ensure it matches schema

---

## Testing

### Unit Tests

```typescript
import { featureFlagsService } from '../services/config/FeatureFlagsService';

describe('FeatureFlags', () => {
  beforeEach(() => {
    featureFlagsService.resetToDefaults();
  });

  it('should enable flag', () => {
    featureFlagsService.setFlag('demo_mode', true);
    expect(featureFlagsService.isEnabled('demo_mode')).toBe(true);
  });

  it('should auto-enable dependencies', () => {
    featureFlagsService.toggleFlag('inbox_draft_in_voice');
    expect(featureFlagsService.isEnabled('on_device_speech')).toBe(true);
  });
});
```

### Integration Tests

```typescript
import { render, screen } from '@testing-library/react';
import { featureFlagsService } from '../services/config/FeatureFlagsService';

it('shows enhanced section when flag enabled', () => {
  featureFlagsService.setFlag('morning_brief_enhanced', true);

  render(<MorningBrief />);

  expect(screen.getByText(/Enhanced Insights/i)).toBeInTheDocument();
});
```

---

## Roadmap

Future enhancements:

- [ ] Remote flag management (admin dashboard)
- [ ] A/B testing with analytics
- [ ] User segments (beta testers, power users)
- [ ] Scheduled flag changes (enable at specific times)
- [ ] Flag usage metrics (which flags are popular)

---

## Support

For issues or questions:
- Check this guide first
- Review examples in `MorningBrief.tsx`
- Open GitHub issue with "feature-flags" label
- Tag @darrylweng for urgent matters

---

**Last Updated**: October 27, 2025
**Version**: 1.0.0
**Maintainer**: Executive AI Assistant Team
