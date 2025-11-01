/**
 * LLM Service - OpenAI Integration for Email Classification
 *
 * Provides intelligent email understanding using GPT-4
 */

import OpenAI from 'openai';

export interface EmailClassification {
  category: 'meeting_request' | 'about_meetings' | 'spam' | 'newsletter' | 'action_required' | 'fyi' | 'personal';
  is_actual_meeting_request: boolean;
  urgency: 'urgent' | 'high' | 'medium' | 'low';
  requires_response: boolean;
  sentiment: 'positive' | 'neutral' | 'negative' | 'urgent';
  key_entities: string[];
  summary: string;
  confidence: number;
  should_archive: boolean;
  rationale: string;
}

export interface MeetingDetails {
  is_meeting_request: boolean;
  proposed_times: string[];
  duration_minutes: number | null;
  location: string | null;
  attendees: string[];
  purpose: string;
  urgency: 'urgent' | 'normal';
  booking_link: string | null;
  confidence: number;
  rationale: string;
}

const CLASSIFICATION_SYSTEM_PROMPT = `You are an expert executive assistant with deep understanding of business communication, priorities, and context.

CORE PHILOSOPHY:
- Understand INTENT, not just keywords
- Recognize RELATIONSHIPS (colleague vs vendor vs recruiter)
- Assess BUSINESS IMPACT (revenue, deadlines, reputation)
- Detect EMOTIONAL TONE (frustrated, excited, formal, casual)

CLASSIFICATION CATEGORIES:
1. meeting_request: Actual requests to schedule/meet (NOT meeting notes/updates)
2. action_required: Needs decision/approval/signature/input
3. spam: Unsolicited commercial, mass marketing, clickbait
4. newsletter: Subscribed updates/digests (LinkedIn, stock alerts, job boards)
5. fyi: Informational only, no action needed
6. personal: Friends/family/non-work communication

SPAM vs NEWSLETTER DISTINCTION:
- Spam: Unsolicited, unknown sender, manipulative language, shady offers
- Newsletter: Subscribed content, known services, regular updates, unsubscribe link
- Example: LinkedIn job alerts = newsletter (subscribed service)
- Example: "Make $10K from home!" = spam (unsolicited scam)

URGENCY ASSESSMENT (Consider ALL context):
- urgent: Deadlines < 24hrs, client escalations, time-sensitive opportunities
- high: Deadlines 1-3 days, important requests from key contacts
- medium: Normal business correspondence, 1-week timeframe
- low: General updates, newsletters, informational content

REQUIRES_RESPONSE Logic:
- Direct questions requiring answers → YES
- Requests for feedback/approval → YES
- Meeting invitations → YES (if not spam)
- Newsletters/notifications → NO
- FYI updates → NO

SHOULD_ARCHIVE Logic (BE CONSERVATIVE):
- Only archive if confidence > 0.9 AND clearly spam
- Keep newsletters (user subscribed for a reason)
- Keep job alerts (user is job hunting)
- When in doubt, DON'T archive

Return JSON with rich context and reasoning.`;

const MEETING_DETECTION_SYSTEM_PROMPT = `You are an expert scheduling assistant with deep understanding of meeting-related communication.

CRITICAL: Only mark as is_meeting_request: true if someone is ACTIVELY asking to schedule/meet.

MEETING REQUEST (is_meeting_request: true):
✅ Direct requests: "Can we meet?", "Let's schedule a call", "Coffee next week?"
✅ Availability questions: "Are you free Thursday?", "When works for you?"
✅ Specific proposals: "How about 2pm tomorrow?", "Available for lunch?"
✅ Calendar invites with request intent (not just notifications)

NOT MEETING REQUESTS (is_meeting_request: false):
❌ Past meetings: "Yesterday's meeting notes", "Thanks for meeting", "Meeting recap"
❌ Meeting updates: "Meeting moved to 3pm", "Agenda for tomorrow's call"
❌ Meeting content: "Action items from standup", "Decisions from board meeting"
❌ Event notifications: "Meeting starting in 10min", "Zoom link for scheduled call"
❌ Job postings mentioning meetings: "Role involves client meetings"
❌ Newsletter articles: "5 tips for better meetings"

CONFIDENCE SCORING:
- 0.9-1.0: Clear meeting request with specific ask
- 0.7-0.8: Likely meeting request but vague
- 0.5-0.6: Possible meeting mention, not a request
- <0.5: Definitely not a meeting request

PROPOSED TIMES:
- Extract ONLY if explicitly stated: "2pm Thursday", "Next Monday at 10am"
- Return empty array if times are vague: "sometime next week", "later"
- Parse ISO format or natural language: "2025-01-15 14:00" or "tomorrow at 2pm"

Return JSON with conservative confidence - when in doubt, mark as NOT a meeting request.`;

class LLMService {
  private openai: OpenAI | null = null;
  private model: string;
  private enabled: boolean = false;

  constructor() {
    // DISABLED: Backend handles all AI operations (classification, drafts, meeting detection)
    // This prevents frontend from making redundant OpenAI API calls and hitting rate limits
    this.model = 'gpt-4o-mini';  // Upgraded from gpt-4-turbo-preview (if ever re-enabled)
    this.enabled = false;  // Force disabled - use backend API instead
    console.log('[LLMService] DISABLED - all AI operations handled by backend');
  }

  isEnabled(): boolean {
    return this.enabled && this.openai !== null;
  }

  /**
   * Classify an email using LLM
   */
  async classifyEmail(email: {
    from: string;
    subject: string;
    body: string;
    snippet?: string;
  }): Promise<EmailClassification | null> {
    if (!this.isEnabled() || !this.openai) {
      console.warn('[LLMService] Not enabled, skipping classification');
      return null;
    }

    try {
      const response = await this.openai.chat.completions.create({
        model: this.model,
        messages: [
          {
            role: 'system',
            content: CLASSIFICATION_SYSTEM_PROMPT
          },
          {
            role: 'user',
            content: JSON.stringify({
              from: email.from,
              subject: email.subject,
              body: email.snippet || email.body.substring(0, 500) // Limit to 500 chars for cost
            })
          }
        ],
        response_format: { type: 'json_object' },
        temperature: 0.3, // Low temperature for consistent classification
        max_tokens: 500
      });

      const content = response.choices[0].message.content;
      if (!content) {
        throw new Error('No response from OpenAI');
      }

      const classification: EmailClassification = JSON.parse(content);

      console.log(`[LLMService] Classified email "${email.subject}":`, {
        category: classification.category,
        is_meeting: classification.is_actual_meeting_request,
        urgency: classification.urgency,
        confidence: classification.confidence
      });

      return classification;
    } catch (error) {
      console.error('[LLMService] Classification error:', error);
      return null;
    }
  }

  /**
   * Extract meeting details from an email using LLM
   */
  async extractMeetingDetails(email: {
    from: string;
    subject: string;
    body: string;
  }): Promise<MeetingDetails | null> {
    if (!this.isEnabled() || !this.openai) {
      console.warn('[LLMService] Not enabled, skipping meeting extraction');
      return null;
    }

    try {
      const response = await this.openai.chat.completions.create({
        model: this.model,
        messages: [
          {
            role: 'system',
            content: MEETING_DETECTION_SYSTEM_PROMPT
          },
          {
            role: 'user',
            content: JSON.stringify({
              from: email.from,
              subject: email.subject,
              body: email.body.substring(0, 1000) // More context for meeting extraction
            })
          }
        ],
        response_format: { type: 'json_object' },
        temperature: 0.2, // Very low temperature for factual extraction
        max_tokens: 600
      });

      const content = response.choices[0].message.content;
      if (!content) {
        throw new Error('No response from OpenAI');
      }

      const details: MeetingDetails = JSON.parse(content);

      console.log(`[LLMService] Meeting extraction for "${email.subject}":`, {
        is_meeting: details.is_meeting_request,
        proposed_times: details.proposed_times?.length || 0,
        confidence: details.confidence
      });

      return details;
    } catch (error) {
      console.error('[LLMService] Meeting extraction error:', error);
      return null;
    }
  }

  /**
   * Generate contextual, intelligent draft reply
   */
  async draftReply(
    email: {
      from: string;
      subject: string;
      body: string;
    },
    userInstructions?: string
  ): Promise<string | null> {
    if (!this.isEnabled() || !this.openai) {
      return null;
    }

    try {
      const response = await this.openai.chat.completions.create({
        model: this.model,
        messages: [
          {
            role: 'system',
            content: `You are a highly skilled executive assistant drafting email replies.

WRITING PRINCIPLES:
1. CONTEXT-AWARE: Understand the relationship, history, and subtext
2. TONE MATCHING: Mirror the sender's formality/casualness
3. VALUE-ADDING: Provide helpful info, not just acknowledgment
4. ACTIONABLE: Be specific about next steps, timelines, decisions
5. HUMAN: Sound natural, not robotic or template-like

STRUCTURE:
- Brief greeting (match their style)
- Direct answer to their question/request
- Additional context or helpful info if relevant
- Clear next steps or closing

TONE GUIDELINES:
- Colleague: Warm, collaborative, specific
- Client: Professional, solution-oriented, responsive
- Vendor: Polite, clear, businesslike
- Recruiter: Grateful but honest about interest
- Meeting request: Specific availability or polite decline with reason

AVOID:
- Generic "Thank you for your email" openers
- Corporate jargon or buzzwords
- Overly long explanations
- Vague "I'll get back to you" without timeline

EXAMPLES:
❌ "Thank you for reaching out. I will review this and circle back."
✅ "Great question! The Q4 report shows [specific data]. I can discuss more on Thursday at 2pm if that works?"

❌ "I acknowledge receipt of your proposal."
✅ "This looks promising - especially the pricing structure. Let's schedule 30min next week to dig into implementation timeline?"

Write the reply body only (no subject line, no signature).`
          },
          {
            role: 'user',
            content: `Email to reply to:
From: ${email.from}
Subject: ${email.subject}
Body: ${email.body}

${userInstructions ? `Additional instructions: ${userInstructions}` : ''}

Draft a contextual, intelligent reply:`
          }
        ],
        temperature: 0.8,  // Higher creativity for natural writing
        max_tokens: 400    // More room for context
      });

      return response.choices[0].message.content;
    } catch (error) {
      console.error('[LLMService] Draft reply error:', error);
      return null;
    }
  }

  /**
   * Batch classify multiple emails (with rate limiting)
   */
  async classifyBatch(
    emails: Array<{
      from: string;
      subject: string;
      body: string;
      snippet?: string;
    }>
  ): Promise<Map<string, EmailClassification>> {
    const results = new Map<string, EmailClassification>();

    // Process in batches of 5 to avoid rate limits
    const batchSize = 5;
    for (let i = 0; i < emails.length; i += batchSize) {
      const batch = emails.slice(i, i + batchSize);

      const promises = batch.map(async (email) => {
        const classification = await this.classifyEmail(email);
        return { email, classification };
      });

      const batchResults = await Promise.all(promises);

      for (const { email, classification } of batchResults) {
        if (classification) {
          results.set(email.subject, classification);
        }
      }

      // Small delay between batches to respect rate limits
      if (i + batchSize < emails.length) {
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
    }

    return results;
  }
}

// Singleton instance
export const llmService = new LLMService();
export { LLMService };
