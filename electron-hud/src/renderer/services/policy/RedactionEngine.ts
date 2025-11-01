/**
 * Redaction Engine
 *
 * Detects and redacts PII from text (SSN, credit cards, API keys, etc.)
 * Used in audit logs, previews, and error messages.
 */

import type { PIIPattern } from './types';

// PII Detection Patterns
const PII_PATTERNS: PIIPattern[] = [
  // Social Security Number (US)
  {
    name: 'SSN',
    pattern: /\b\d{3}-\d{2}-\d{4}\b/g,
    replacement: '***-**-****',
    category: 'ssn',
  },
  {
    name: 'SSN (no dashes)',
    pattern: /\b\d{9}\b/g,
    replacement: '*********',
    category: 'ssn',
  },

  // Credit Card Numbers (Visa, MasterCard, Amex, Discover)
  {
    name: 'Credit Card',
    pattern: /\b(?:\d{4}[-\s]?){3}\d{4}\b/g,
    replacement: '****-****-****-****',
    category: 'credit_card',
  },

  // API Keys (common patterns)
  {
    name: 'API Key (generic)',
    pattern: /\b[A-Za-z0-9_-]{32,}\b/g,
    replacement: 'API_KEY_REDACTED',
    category: 'api_key',
  },
  {
    name: 'Bearer Token',
    pattern: /Bearer\s+[A-Za-z0-9_-]+/gi,
    replacement: 'Bearer TOKEN_REDACTED',
    category: 'api_key',
  },
  {
    name: 'AWS Access Key',
    pattern: /AKIA[0-9A-Z]{16}/g,
    replacement: 'AKIA****************',
    category: 'api_key',
  },

  // Password in URLs or code
  {
    name: 'Password in URL',
    pattern: /password=\S+/gi,
    replacement: 'password=REDACTED',
    category: 'password',
  },
  {
    name: 'Password assignment',
    pattern: /password\s*[:=]\s*["']?[^"'\s]+["']?/gi,
    replacement: 'password=REDACTED',
    category: 'password',
  },

  // Email addresses (optional - may want to keep for audit)
  // Commented out by default; uncomment if full email redaction needed
  // {
  //   name: 'Email',
  //   pattern: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b/g,
  //   replacement: 'EMAIL_REDACTED@example.com',
  //   category: 'email',
  // },

  // Phone Numbers (US)
  {
    name: 'Phone (US)',
    pattern: /\b(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b/g,
    replacement: '***-***-****',
    category: 'phone',
  },

  // OAuth/JWT Tokens
  {
    name: 'JWT Token',
    pattern: /eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/g,
    replacement: 'JWT_TOKEN_REDACTED',
    category: 'api_key',
  },
];

class RedactionEngine {
  private patterns: PIIPattern[];
  private customPatterns: PIIPattern[] = [];

  constructor() {
    this.patterns = [...PII_PATTERNS];
  }

  /**
   * Redact PII from text using all registered patterns
   */
  redact(text: string): string {
    if (!text) return text;

    let redacted = text;

    // Apply all patterns
    const allPatterns = [...this.patterns, ...this.customPatterns];
    for (const pattern of allPatterns) {
      redacted = redacted.replace(pattern.pattern, pattern.replacement);
    }

    return redacted;
  }

  /**
   * Redact PII from an object (recursively)
   */
  redactObject<T>(obj: T): T {
    if (!obj) return obj;

    if (typeof obj === 'string') {
      return this.redact(obj) as T;
    }

    if (Array.isArray(obj)) {
      return obj.map((item) => this.redactObject(item)) as T;
    }

    if (typeof obj === 'object' && obj !== null) {
      const redacted: Record<string, unknown> = {};
      for (const [key, value] of Object.entries(obj)) {
        // Redact keys that might contain PII
        if (this.isSensitiveKey(key)) {
          redacted[key] = 'REDACTED';
        } else {
          redacted[key] = this.redactObject(value);
        }
      }
      return redacted as T;
    }

    return obj;
  }

  /**
   * Check if a key name suggests sensitive data
   */
  private isSensitiveKey(key: string): boolean {
    const sensitiveKeys = [
      'password',
      'passwd',
      'pwd',
      'secret',
      'token',
      'apikey',
      'api_key',
      'accesskey',
      'access_key',
      'privatekey',
      'private_key',
      'ssn',
      'creditcard',
      'credit_card',
      'cvv',
      'pin',
    ];

    const lowerKey = key.toLowerCase();
    return sensitiveKeys.some((sensitive) => lowerKey.includes(sensitive));
  }

  /**
   * Add a custom PII pattern
   */
  addCustomPattern(pattern: PIIPattern): void {
    this.customPatterns.push(pattern);
  }

  /**
   * Remove a custom PII pattern by name
   */
  removeCustomPattern(name: string): void {
    this.customPatterns = this.customPatterns.filter((p) => p.name !== name);
  }

  /**
   * Get all registered patterns (built-in + custom)
   */
  getPatterns(): PIIPattern[] {
    return [...this.patterns, ...this.customPatterns];
  }

  /**
   * Check if text contains any PII
   */
  containsPII(text: string): boolean {
    if (!text) return false;

    const allPatterns = [...this.patterns, ...this.customPatterns];
    return allPatterns.some((pattern) => pattern.pattern.test(text));
  }

  /**
   * Find all PII matches in text (for debugging/analysis)
   */
  findPII(text: string): Array<{ pattern: string; matches: string[] }> {
    if (!text) return [];

    const results: Array<{ pattern: string; matches: string[] }> = [];

    const allPatterns = [...this.patterns, ...this.customPatterns];
    for (const pattern of allPatterns) {
      const matches = text.match(pattern.pattern);
      if (matches && matches.length > 0) {
        results.push({
          pattern: pattern.name,
          matches: [...new Set(matches)], // Deduplicate
        });
      }
    }

    return results;
  }

  /**
   * Redact specific categories only
   */
  redactByCategory(text: string, categories: PIIPattern['category'][]): string {
    if (!text) return text;

    let redacted = text;

    const allPatterns = [...this.patterns, ...this.customPatterns];
    const filtered = allPatterns.filter((p) => categories.includes(p.category));

    for (const pattern of filtered) {
      redacted = redacted.replace(pattern.pattern, pattern.replacement);
    }

    return redacted;
  }

  /**
   * Reset to default patterns (remove all custom patterns)
   */
  resetToDefaults(): void {
    this.customPatterns = [];
  }
}

// Singleton instance
export const redactionEngine = new RedactionEngine();

// Export the class for testing
export { RedactionEngine };
