/**
 * useScheduling Hook
 * Manages scheduling requests and actions
 */

import { useState, useEffect, useCallback } from 'react';
import { schedulingDetector } from '../services/calendar/SchedulingDetector';
import { createFastPathEngine } from '../services/policy/FastPathEngine';
import type { Email, SchedulingRequest, SchedulingAction, ConsentSettings } from '../services/types';
import { jwtAuth } from '../services/auth/JWTAuthService';

// Helper to get auth headers
function getAuthHeaders(): HeadersInit {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
  };
  const authHeader = jwtAuth.getAuthHeader();
  if (authHeader) {
    headers['Authorization'] = authHeader;
  }
  return headers;
}

const DEFAULT_CONSENT: ConsentSettings = {
  emailAutoSend: 'never',
  meetingRecording: 'ask',
  dataRetention: '30days',
  onDeviceSpeech: false,
  shareAnalytics: false,
};

export function useScheduling(emails: Email[] | undefined) {
  const [schedulingRequests, setSchedulingRequests] = useState<SchedulingRequest[]>([]);
  const [consentSettings] = useState<ConsentSettings>(DEFAULT_CONSENT);
  const [fastPathEngine] = useState(() => createFastPathEngine(consentSettings));

  // Detect scheduling requests from emails (async for LLM)
  useEffect(() => {
    if (!emails || emails.length === 0) return;

    const detectRequests = async () => {
      const requests = await schedulingDetector.detectBatch(emails);
      setSchedulingRequests(requests);
    };

    detectRequests();
  }, [emails]);

  // Handle scheduling action
  const handleSchedulingAction = useCallback(async (
    request: SchedulingRequest,
    action: SchedulingAction
  ) => {
    try {
      // Find the original email
      const email = emails?.find(e => e.id === request.emailId);
      if (!email) {
        throw new Error('Email not found');
      }

      // Evaluate fast-path eligibility
      const decision = fastPathEngine.evaluateSchedulingAction(request, action, email);

      // Log the decision
      fastPathEngine.logAction({
        id: `action-${Date.now()}`,
        timestamp: new Date(),
        actor: decision.approved ? 'ai-assistant' : 'user',
        action: `scheduling_${action.type}`,
        targets: [request.emailId],
        rationale: decision.reason,
        result: 'pending',
        userConfirmed: !decision.approved,
        confidence: request.confidence,
      });

      // Execute the action based on type
      if (action.type === 'accept' && action.selectedTime) {
        await acceptSchedulingRequest(request, action.selectedTime, action.sendEmail);
      } else if (action.type === 'propose_alternative' && action.alternativeTimes) {
        await proposeAlternativeTimes(request, action.alternativeTimes, action.sendEmail);
      } else if (action.type === 'decline') {
        await declineSchedulingRequest(request, action.message, action.sendEmail);
      }

      // Update trust score
      fastPathEngine.updateTrustScore(email.from, true, false);

      // Remove request from list
      setSchedulingRequests(prev => prev.filter(r => r.id !== request.id));
    } catch (error) {
      console.error('Scheduling action failed:', error);
      throw error;
    }
  }, [emails, fastPathEngine]);

  const dismissRequest = useCallback((requestId: string) => {
    setSchedulingRequests(prev => prev.filter(r => r.id !== requestId));
  }, []);

  return {
    schedulingRequests,
    handleSchedulingAction,
    dismissRequest,
  };
}

// Helper functions for scheduling actions

async function acceptSchedulingRequest(
  request: SchedulingRequest,
  timeSlot: any,
  sendEmail: boolean
): Promise<void> {
  const response = await fetch('http://localhost:5002/api/calendar/event', {
    method: 'POST',
    headers: getAuthHeaders(),
    body: JSON.stringify({
      title: `Meeting with ${request.requester.name || request.requester.email}`,
      start: timeSlot.start.toISOString(),
      end: timeSlot.end.toISOString(),
      description: request.context || '',
      location: request.location,
    }),
  });

  if (!response.ok) {
    throw new Error('Failed to create calendar event');
  }

  if (sendEmail) {
    // Send confirmation email
    const confirmationBody = `I've confirmed our meeting for ${timeSlot.start.toLocaleString()}. Looking forward to it!`;

    await fetch('http://localhost:5002/api/email/send', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        to: request.requester.email,
        subject: `Re: Meeting Confirmed`,
        body: confirmationBody,
      }),
    });
  }
}

async function proposeAlternativeTimes(
  request: SchedulingRequest,
  alternativeTimes: any[],
  sendEmail: boolean
): Promise<void> {
  if (sendEmail) {
    const timesText = alternativeTimes
      .map((slot, i) => `${i + 1}. ${slot.start.toLocaleString()}`)
      .join('\n');

    const body = `Thank you for reaching out. I'm not available at the proposed times, but I'm free at:\n\n${timesText}\n\nDo any of these work for you?`;

    await fetch('http://localhost:5002/api/email/send', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        to: request.requester.email,
        subject: `Re: Alternative Meeting Times`,
        body,
      }),
    });
  }
}

async function declineSchedulingRequest(
  request: SchedulingRequest,
  message: string | undefined,
  sendEmail: boolean
): Promise<void> {
  if (sendEmail) {
    await fetch('http://localhost:5002/api/email/send', {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify({
        to: request.requester.email,
        subject: `Re: Meeting Request`,
        body: message || 'Thank you for the invitation, but I won\'t be able to make it.',
      }),
    });
  }
}
