/**
 * usePolicy Hook
 *
 * React hook for accessing policy service and managing consent requests.
 */

import { useState, useEffect, useCallback } from 'react';
import {
  policyService,
  PolicyService,
} from '../services/policy/PolicyService';
import type {
  ConsentPolicy,
  TrustedContact,
  PrivacyMode,
  ConsentRequest,
  ConsentResponse,
  Action,
} from '../services/policy/types';

interface UsePolicyReturn {
  policy: ConsentPolicy;
  setPolicy: (policy: Partial<ConsentPolicy>) => void;
  trustedContacts: TrustedContact[];
  addTrustedContact: (contact: TrustedContact) => void;
  removeTrustedContact: (email: string) => void;
  privacyMode: PrivacyMode;
  setPrivacyMode: (mode: Partial<PrivacyMode>) => void;
  requestConfirmation: (action: Action) => Promise<boolean>;
  respondToConsent: (response: ConsentResponse) => Promise<void>;
  pendingRequests: ConsentRequest[];
  redactPII: (text: string) => string;
}

export function usePolicy(): UsePolicyReturn {
  const [policy, setPolicyState] = useState<ConsentPolicy>(
    policyService.getPolicy()
  );
  const [trustedContacts, setTrustedContactsState] = useState<TrustedContact[]>(
    policyService.getTrustedContacts()
  );
  const [privacyMode, setPrivacyModeState] = useState<PrivacyMode>(
    policyService.getPrivacyMode()
  );
  const [pendingRequests, setPendingRequests] = useState<ConsentRequest[]>([]);

  // Subscribe to consent requests
  useEffect(() => {
    const unsubscribe = policyService.subscribe((request) => {
      setPendingRequests((prev) => [...prev, request]);
    });

    return unsubscribe;
  }, []);

  // Set policy
  const setPolicy = useCallback((newPolicy: Partial<ConsentPolicy>) => {
    policyService.setPolicy(newPolicy);
    setPolicyState(policyService.getPolicy());
  }, []);

  // Add trusted contact
  const addTrustedContact = useCallback((contact: TrustedContact) => {
    policyService.addTrustedContact(contact);
    setTrustedContactsState(policyService.getTrustedContacts());
  }, []);

  // Remove trusted contact
  const removeTrustedContact = useCallback((email: string) => {
    policyService.removeTrustedContact(email);
    setTrustedContactsState(policyService.getTrustedContacts());
  }, []);

  // Set privacy mode
  const setPrivacyMode = useCallback((mode: Partial<PrivacyMode>) => {
    policyService.setPrivacyMode(mode);
    setPrivacyModeState(policyService.getPrivacyMode());
  }, []);

  // Request confirmation
  const requestConfirmation = useCallback(
    async (action: Action): Promise<boolean> => {
      return policyService.requestConfirmation(action);
    },
    []
  );

  // Respond to consent
  const respondToConsent = useCallback(
    async (response: ConsentResponse): Promise<void> => {
      await policyService.respondToConsent(response);
      // Remove from pending
      setPendingRequests((prev) =>
        prev.filter((req) => req.id !== response.requestId)
      );
    },
    []
  );

  // Redact PII
  const redactPII = useCallback((text: string): string => {
    return policyService.redactPII(text);
  }, []);

  return {
    policy,
    setPolicy,
    trustedContacts,
    addTrustedContact,
    removeTrustedContact,
    privacyMode,
    setPrivacyMode,
    requestConfirmation,
    respondToConsent,
    pendingRequests,
    redactPII,
  };
}
