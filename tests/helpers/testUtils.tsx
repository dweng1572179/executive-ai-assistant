/**
 * Custom test utilities for rendering components with providers
 */

import { render, RenderOptions } from '@testing-library/react';
import { ReactElement, createContext } from 'react';

// Mock ToastContext
export const MockToastContext = createContext({
  success: jest.fn(),
  error: jest.fn(),
  info: jest.fn(),
  warning: jest.fn(),
});

interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  toastMock?: {
    success?: jest.Mock;
    error?: jest.Mock;
    info?: jest.Mock;
    warning?: jest.Mock;
  };
}

/**
 * Custom render function that includes all necessary providers
 */
export function renderWithProviders(
  ui: ReactElement,
  {
    toastMock = {
      success: jest.fn(),
      error: jest.fn(),
      info: jest.fn(),
      warning: jest.fn(),
    },
    ...renderOptions
  }: CustomRenderOptions = {}
) {
  function Wrapper({ children }: { children: React.ReactNode }) {
    return (
      <MockToastContext.Provider value={toastMock}>
        {children}
      </MockToastContext.Provider>
    );
  }

  return {
    ...render(ui, { wrapper: Wrapper, ...renderOptions }),
    toastMock,
  };
}

// Re-export everything from React Testing Library
export * from '@testing-library/react';
export { userEvent } from '@testing-library/user-event';
