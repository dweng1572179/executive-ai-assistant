/**
 * COMPREHENSIVE ChatConsole Component Tests
 *
 * Tests EVERY user behavior and technical case to ensure PERFECT functionality
 */

import React from 'react';
import { render as rtlRender, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';
import ChatConsole from '../../electron-hud/src/renderer/components/Dashboard/ChatConsole';
import type { AuthorityLevel } from '../../electron-hud/src/renderer/components/Dashboard/Dashboard';
import { mockEmails } from '../fixtures/mockEmails';
import { ToastContext } from '../../electron-hud/src/renderer/App';

// Mock modules that use import.meta or have complex dependencies
jest.mock('../../electron-hud/src/renderer/services/auth/OAuthManager', () => ({
  oauthManager: {
    isAuthenticated: jest.fn(() => true),
    getAccessToken: jest.fn(() => 'mock-token'),
  },
}));
jest.mock('../../electron-hud/src/renderer/hooks/useExecutiveAssistant', () => ({
  useExecutiveAssistant: () => ({}),
}));
jest.mock('../../electron-hud/src/renderer/contexts/EmailContext', () => ({
  EmailProvider: ({ children }: any) => children,
  useEmails: () => ({ emails: [], refreshEmails: jest.fn() }),
}));

// Mock framer-motion to avoid animation issues in tests
jest.mock('framer-motion', () => ({
  motion: {
    div: ({ children, ...props }: any) => <div {...props}>{children}</div>,
    button: ({ children, ...props }: any) => <button {...props}>{children}</button>,
  },
  AnimatePresence: ({ children }: any) => <>{children}</>,
}));

// Mock lucide-react icons
jest.mock('lucide-react', () => ({
  Send: () => <svg data-testid="send-icon" />,
  Sparkles: () => <svg data-testid="sparkles-icon" />,
  Undo: () => <svg data-testid="undo-icon" />,
  Eye: () => <svg data-testid="eye-icon" />,
  Loader2: () => <svg data-testid="loader-icon" />,
}));

// Mock fetch globally
global.fetch = jest.fn();

// Create mockToast for assertions - matching the actual useToast return type
const mockToast = {
  toasts: [],
  showToast: jest.fn(() => 'mock-toast-id'),
  dismissToast: jest.fn(),
  success: jest.fn(() => 'mock-toast-id'),
  error: jest.fn(() => 'mock-toast-id'),
  info: jest.fn(() => 'mock-toast-id'),
};

// Custom render function that provides ToastContext
function render(ui: React.ReactElement): ReturnType<typeof rtlRender> {
  return rtlRender(
    <ToastContext.Provider value={mockToast}>
      {ui as any}
    </ToastContext.Provider>
  );
}

const defaultProps = {
  emails: mockEmails,
  authorityLevel: 'CONFIRM' as AuthorityLevel,
  selectedEmail: null,
  selectedEvent: null,
};

describe('ChatConsole - User Input & Submission', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockClear();
  });

  test('renders with welcome message', () => {
    render(<ChatConsole {...defaultProps} />);
    expect(screen.getByText(/Hello! I'm your executive assistant/i)).toBeInTheDocument();
  });

  test('auto-focuses input field on mount', () => {
    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);
    expect(document.activeElement).toBe(input);
  });

  test('updates input value when user types', async () => {
    const user = userEvent.setup();
    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i) as HTMLTextAreaElement;

    await user.type(input, 'test message');
    expect(input.value).toBe('test message');
  });

  test('submits on Enter key', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'email john@company.com');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:5001/api/chat',
        expect.objectContaining({
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
        })
      );
    });
  });

  test('adds newline on Shift+Enter', async () => {
    const user = userEvent.setup();
    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i) as HTMLTextAreaElement;

    await user.type(input, 'line 1');
    await user.keyboard('{Shift>}{Enter}{/Shift}');
    await user.type(input, 'line 2');

    expect(input.value).toContain('\n');
  });

  test('clears input after successful submission', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i) as HTMLTextAreaElement;

    await user.type(input, 'test message');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(input.value).toBe('');
    });
  });

  test('prevents submission with empty input', async () => {
    const user = userEvent.setup();
    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.keyboard('{Enter}');

    expect(global.fetch).not.toHaveBeenCalled();
  });

  test('disables input during processing', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockImplementation(() => new Promise(resolve => setTimeout(resolve, 1000)));

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(input).toBeDisabled();
    });
  });

  test('handles very long input (>1000 characters)', async () => {
    const user = userEvent.setup();
    const longMessage = 'a'.repeat(1500);
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, longMessage);
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalled();
    });
  });

  test('handles special characters in input', async () => {
    const user = userEvent.setup();
    const specialChars = '!@#$%^&*()_+-=[]{}|;:",.<>?/~`';
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, specialChars);
    await user.keyboard('{Enter}');

    await waitFor(() => {
      const call = (global.fetch as jest.Mock).mock.calls[0];
      const body = JSON.parse(call[1].body);
      expect(body.message).toBe(specialChars);
    });
  });
});

describe('ChatConsole - Message Management', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockClear();
  });

  test('displays user message in conversation', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'Hello AI');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText('Hello AI')).toBeInTheDocument();
    });
  });

  test('sends correct payload to /api/chat', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test message');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      const call = (global.fetch as jest.Mock).mock.calls[0];
      const body = JSON.parse(call[1].body);

      expect(body.message).toBe('test message');
      expect(body.context).toBeDefined();
      expect(body.context.emails).toBeDefined();
      expect(body.context.authority_level).toBe('CONFIRM');
    });
  });

  test('includes conversation history in request', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ response: 'First response', actions: [] }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ response: 'Second response', actions: [] }),
      });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    // First message
    await user.type(input, 'First message');
    await user.keyboard('{Enter}');

    await waitFor(() => screen.getByText('First response'));

    // Second message
    await user.type(input, 'Second message');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      const secondCall = (global.fetch as jest.Mock).mock.calls[1];
      const body = JSON.parse(secondCall[1].body);

      expect(body.conversation_history).toBeDefined();
      expect(body.conversation_history.length).toBeGreaterThan(0);
    });
  });

  test('includes email context (max 15 emails)', async () => {
    const user = userEvent.setup();
    const manyEmails = Array(20).fill(null).map((_, i) => ({
      ...mockEmails[0],
      id: `email-${i}`,
    }));

    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'AI response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} emails={manyEmails} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      const call = (global.fetch as jest.Mock).mock.calls[0];
      const body = JSON.parse(call[1].body);

      expect(body.context.emails.length).toBeLessThanOrEqual(15);
    });
  });

  test('displays AI thinking indicator during processing', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockImplementation(() =>
      new Promise(resolve => setTimeout(() => resolve({
        ok: true,
        json: async () => ({ response: 'AI response', actions: [] }),
      }), 100))
    );

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/AI is thinking/i)).toBeInTheDocument();
    });
  });

  test('displays assistant response after API returns', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ response: 'Here is my response', actions: [] }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText('Here is my response')).toBeInTheDocument();
    });
  });
});

describe('ChatConsole - Email Drafting Actions', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockClear();
  });

  test('shows action preview for draft_email action', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        response: 'I\'ll help you compose an email',
        actions: [{
          type: 'draft_email',
          params: ['john@company.com', 'Project Update'],
        }],
      }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'email john@company.com about project');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/Preview:/i)).toBeInTheDocument();
      expect(screen.getByText(/Send email to john@company.com/i)).toBeInTheDocument();
    });
  });

  test('shows confidence score in action preview', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        response: 'I\'ll help you',
        actions: [{
          type: 'draft_email',
          params: ['test@test.com', 'Subject'],
        }],
      }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'email test@test.com');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/confident/i)).toBeInTheDocument();
    });
  });

  test('executes draft_email action and opens modal', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          response: 'I\'ll compose the email',
          actions: [{
            type: 'draft_email',
            params: ['john@company.com', 'Meeting Request'],
          }],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          response: 'Dear John,\n\nI would like to schedule a meeting...',
        }),
      });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'email john@company.com about meeting');
    await user.keyboard('{Enter}');

    await waitFor(() => screen.getByText(/Execute/i));

    const executeButton = screen.getByText(/Execute/i);
    await user.click(executeButton);

    await waitFor(() => {
      expect(mockToast.info).toHaveBeenCalledWith('Composing email...', expect.any(String));
    });
  });
});

describe('ChatConsole - Meeting Scheduling Actions', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockClear();
  });

  test('shows action preview for schedule_meeting action', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        response: 'I\'ll schedule that meeting',
        actions: [{
          type: 'schedule_meeting',
          params: ['Team Sync', 'sarah@company.com', 'tomorrow at 3pm', '1hr'],
        }],
      }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'schedule meeting with sarah tomorrow at 3pm');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/Schedule meeting/i)).toBeInTheDocument();
    });
  });

  test('executes schedule_meeting and calls calendar API', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          response: 'Scheduling meeting',
          actions: [{
            type: 'schedule_meeting',
            params: ['Team Sync', 'sarah@company.com', '2025-10-30T15:00:00', '1hr'],
          }],
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          success: true,
          meet_link: 'https://meet.google.com/abc-defg-hij',
        }),
      });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'schedule meeting tomorrow at 3pm');
    await user.keyboard('{Enter}');

    await waitFor(() => screen.getByText(/Execute/i));

    const executeButton = screen.getByText(/Execute/i);
    await user.click(executeButton);

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:5001/api/calendar/event',
        expect.objectContaining({
          method: 'POST',
        })
      );
    });
  });
});

describe('ChatConsole - Error Handling', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockClear();
  });

  test('handles network error gracefully', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockRejectedValueOnce(new Error('Network error'));

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(mockToast.error).toHaveBeenCalled();
    });
  });

  test('handles API 500 error', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: false,
      status: 500,
      json: async () => ({ error: 'Internal server error' }),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/Sorry, I encountered an error/i)).toBeInTheDocument();
    });
  });

  test('handles malformed JSON response', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => { throw new Error('Invalid JSON'); },
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(mockToast.error).toHaveBeenCalled();
    });
  });

  test('does not crash on undefined response', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({}),
    });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/I understand/i)).toBeInTheDocument();
    });
  });

  test('allows user to retry after error', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock)
      .mockRejectedValueOnce(new Error('Network error'))
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ response: 'Success!', actions: [] }),
      });

    render(<ChatConsole {...defaultProps} />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    // First attempt - fails
    await user.type(input, 'test');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(mockToast.error).toHaveBeenCalled();
    });

    // Second attempt - succeeds
    await user.type(input, 'test again');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText('Success!')).toBeInTheDocument();
    });
  });
});

describe('ChatConsole - Authority Levels', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (global.fetch as jest.Mock).mockClear();
  });

  test('CONFIRM level requires confirmation before execution', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        response: 'Ready to execute',
        actions: [{ type: 'draft_email', params: ['test@test.com', 'Subject'] }],
      }),
    });

    render(<ChatConsole {...defaultProps} authorityLevel="CONFIRM" />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'email test@test.com');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      expect(screen.getByText(/Confirm & Execute/i)).toBeInTheDocument();
    });
  });

  test('AUTO level shows Execute without Confirm', async () => {
    const user = userEvent.setup();
    (global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        response: 'Ready to execute',
        actions: [{ type: 'draft_email', params: ['test@test.com', 'Subject'] }],
      }),
    });

    render(<ChatConsole {...defaultProps} authorityLevel="AUTO" />);
    const input = screen.getByPlaceholderText(/Ask, decide, or delegate/i);

    await user.type(input, 'email test@test.com');
    await user.keyboard('{Enter}');

    await waitFor(() => {
      const executeButton = screen.getByText(/Execute/i);
      expect(executeButton).not.toHaveTextContent('Confirm');
    });
  });
});
