/**
 * Service Initialization
 * Sets up demo adapters and default configurations
 */

import { adapterFactory, ShopifyAdapter, StripeAdapter } from './business/BusinessAdapter';
import { jwtAuth } from './auth/JWTAuthService';

/**
 * Initialize all services with demo data
 */
export async function initializeServices() {
  console.log('🚀 Initializing Executive Assistant services...');

  // Initialize JWT authentication session FIRST (CRITICAL - must complete before anything else)
  // Use demo/default email for development
  // In production, this would be set after OAuth flow
  if (!jwtAuth.isAuthenticated()) {
    console.log('[Init] Creating JWT session...');
    const success = await jwtAuth.createSession('user@executive-ai.com');
    if (success) {
      console.log('✅ JWT session created');
      console.log('[Init] Token available:', jwtAuth.getToken()?.substring(0, 30) + '...');
    } else {
      // Don't throw error - app can run in demo mode without auth
      console.log('ℹ️  Running without authentication (OAuth not configured)');
      console.log('   To enable email/calendar features, configure OAuth credentials in .env');
    }
  } else {
    console.log('✅ JWT session already exists');
    console.log('[Init] Token available:', jwtAuth.getToken()?.substring(0, 30) + '...');
  }

  // CRITICAL: Wait a bit to ensure token is fully stored
  await new Promise(resolve => setTimeout(resolve, 100));

  // M4: Register business adapters (demo mode)
  const shopify = new ShopifyAdapter({
    apiKey: 'demo-key',
    shopDomain: 'demo-shop.myshopify.com',
  });

  const stripe = new StripeAdapter({
    apiKey: 'demo-key',
  });

  // Connect adapters
  await shopify.connect();
  await stripe.connect();

  // Register with factory
  adapterFactory.register(shopify);
  adapterFactory.register(stripe);

  console.log('✅ Business adapters registered:', {
    shopify: shopify.isConnected(),
    stripe: stripe.isConnected(),
  });

  // M3: Start meeting detection
  // (Meeting detector is initialized in useExecutiveAssistant hook)

  console.log('✅ Executive Assistant services initialized');
}

/**
 * Cleanup services on app shutdown
 */
export function cleanupServices() {
  console.log('🧹 Cleaning up Executive Assistant services...');

  // Disconnect all adapters
  const adapters = adapterFactory.getAll();
  adapters.forEach(adapter => {
    adapter.disconnect();
  });

  console.log('✅ Services cleaned up');
}
