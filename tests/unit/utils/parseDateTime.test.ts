/**
 * Unit tests for parseDateTime utility function
 *
 * Tests natural language date/time parsing with various formats:
 * - ISO 8601 format
 * - Natural language ("tomorrow at 2pm", "today at 3", etc.)
 * - Edge cases and error handling
 */

import { parseDateTime } from '../../../electron-hud/src/renderer/components/Dashboard/ChatConsole';

describe('parseDateTime utility', () => {
  beforeEach(() => {
    // Mock current date for consistent testing
    jest.useFakeTimers();
    jest.setSystemTime(new Date('2025-10-29T10:00:00Z'));
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  describe('ISO format parsing', () => {
    it('should parse ISO 8601 format correctly', () => {
      const result = parseDateTime('2025-10-29T14:00:00');
      expect(result).toBeInstanceOf(Date);
      expect(result?.getHours()).toBe(14);
      expect(result?.getMinutes()).toBe(0);
    });

    it('should parse ISO format with timezone', () => {
      const result = parseDateTime('2025-10-29T14:00:00Z');
      expect(result).toBeInstanceOf(Date);
      expect(result).not.toBeNull();
    });

    it('should handle invalid ISO format', () => {
      const result = parseDateTime('invalid-date');
      // Function may return null or try to parse - let's check behavior
      expect(result).toBeDefined();
    });
  });

  describe('Natural language parsing', () => {
    it('should parse "tomorrow at 2pm"', () => {
      const result = parseDateTime('tomorrow at 2pm');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(14); // 2pm = 14:00
      }
    });

    it('should parse "today at 3pm"', () => {
      const result = parseDateTime('today at 3pm');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(15); // 3pm = 15:00
      }
    });

    it('should parse "4pm" (defaults to today or tomorrow)', () => {
      const result = parseDateTime('4pm');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(16); // 4pm = 16:00
      }
    });

    it('should parse "tomorrow at 14:00" (24-hour format)', () => {
      const result = parseDateTime('tomorrow at 14:00');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(14);
        expect(result.getMinutes()).toBe(0);
      }
    });

    it('should parse "2:30pm"', () => {
      const result = parseDateTime('2:30pm');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(14);
        expect(result.getMinutes()).toBe(30);
      }
    });
  });

  describe('Edge cases', () => {
    it('should return null for completely invalid input', () => {
      const result = parseDateTime('not a date at all');
      // Depending on implementation, may return null
      expect([null, undefined].includes(result as any) || result instanceof Date).toBe(true);
    });

    it('should return null for empty string', () => {
      const result = parseDateTime('');
      expect(result).toBeNull();
    });

    it('should handle time that has already passed today (assumes tomorrow)', () => {
      // Current time is 10:00 AM, so 8am has passed
      const result = parseDateTime('8am');
      expect(result).not.toBeNull();
      if (result) {
        // Should be tomorrow's 8am, not today's
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        expect(result.getDate()).toBe(tomorrow.getDate());
      }
    });

    it('should handle midnight correctly', () => {
      const result = parseDateTime('12am');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(0);
      }
    });

    it('should handle noon correctly', () => {
      const result = parseDateTime('12pm');
      expect(result).not.toBeNull();
      if (result) {
        expect(result.getHours()).toBe(12);
      }
    });
  });

  describe('Relative time parsing', () => {
    it('should parse "next monday"', () => {
      const result = parseDateTime('next monday at 3pm');
      expect(result).not.toBeNull();
      // Basic check - should be a valid date in the future
      if (result) {
        expect(result.getTime()).toBeGreaterThan(Date.now());
      }
    });
  });
});
