/**
 * MSW server setup for API mocking
 */

const { setupServer } = require('msw/node');
const { chatHandlers } = require('./handlers/chatHandlers');
const { emailHandlers } = require('./handlers/emailHandlers');
const { calendarHandlers } = require('./handlers/calendarHandlers');

// Combine all handlers
const handlers = [
  ...chatHandlers,
  ...emailHandlers,
  ...calendarHandlers,
];

// Create MSW server
const server = setupServer(...handlers);

module.exports = { server, handlers };
