/**
 * Jest setup file
 * Runs before each test suite
 */

require('@testing-library/jest-dom');

// Polyfill TextEncoder/TextDecoder for jsdom
const { TextEncoder, TextDecoder } = require('util');
global.TextEncoder = TextEncoder;
global.TextDecoder = TextDecoder;

// TODO: Re-enable MSW when dependencies are properly configured
// const { server } = require('../mocks/server');

// Establish API mocking before all tests
// beforeAll(() => server.listen({ onUnhandledRequest: 'warn' }));

// Reset handlers after each test (important for test isolation)
// afterEach(() => server.resetHandlers());

// Clean up after all tests
// afterAll(() => server.close());

// Mock window.electron for Electron IPC
global.window.electron = {
  invoke: jest.fn(),
  on: jest.fn(),
  send: jest.fn(),
};

// Mock console methods to reduce noise in tests
global.console = {
  ...console,
  error: jest.fn(),
  warn: jest.fn(),
};

// Mock performance.now() for consistent timing in tests
global.performance.now = jest.fn(() => Date.now());
