/**
 * Custom Jest matchers for domain-specific assertions
 */

import { expect } from '@jest/globals';

declare global {
  namespace jest {
    interface Matchers<R> {
      toHaveExecutionResult(expected: boolean): R;
      toHaveActionPreview(): R;
      toBeWithinTimeRange(start: Date, end: Date): R;
    }
  }
}

expect.extend({
  /**
   * Check if a message has an execution result with the expected success state
   */
  toHaveExecutionResult(received: any, expected: boolean) {
    const result = received.executionResult;
    const pass = result && result.success === expected;

    if (pass) {
      return {
        message: () => `expected message not to have execution result ${expected}`,
        pass: true,
      };
    } else {
      return {
        message: () => `expected message to have execution result ${expected}, but got ${result?.success}`,
        pass: false,
      };
    }
  },

  /**
   * Check if a message has an action preview
   */
  toHaveActionPreview(received: any) {
    const pass = received.actionPreview !== undefined;

    if (pass) {
      return {
        message: () => 'expected message not to have action preview',
        pass: true,
      };
    } else {
      return {
        message: () => 'expected message to have action preview',
        pass: false,
      };
    }
  },

  /**
   * Check if a date is within a specific time range
   */
  toBeWithinTimeRange(received: Date, start: Date, end: Date) {
    const pass = received >= start && received <= end;

    if (pass) {
      return {
        message: () => `expected ${received} not to be within ${start} and ${end}`,
        pass: true,
      };
    } else {
      return {
        message: () => `expected ${received} to be within ${start} and ${end}`,
        pass: false,
      };
    }
  },
});
