/**
 * Business Data Adapter Interface
 * Generic interface for CRM, commerce, and docs integrations
 * Part of M4: Business data hub
 */

import type { KPI, BusinessDelta, CRMContact } from '../types';

/**
 * Base adapter interface that all business integrations must implement
 */
export interface BusinessAdapter {
  readonly name: string;
  readonly type: 'crm' | 'commerce' | 'docs' | 'communication';

  // Connection management
  connect(): Promise<boolean>;
  disconnect(): void;
  isConnected(): boolean;

  // Data fetching
  getKPIs(): Promise<KPI[]>;
  getDeltas(): Promise<BusinessDelta[]>;

  // Health check
  healthCheck(): Promise<boolean>;
}

/**
 * CRM Adapter Interface
 */
export interface CRMAdapter extends BusinessAdapter {
  type: 'crm';

  getContacts(limit?: number): Promise<CRMContact[]>;
  getContact(id: string): Promise<CRMContact>;
  searchContacts(query: string): Promise<CRMContact[]>;
  updateContact(id: string, data: Partial<CRMContact>): Promise<CRMContact>;
}

/**
 * Commerce Adapter Interface
 */
export interface CommerceAdapter extends BusinessAdapter {
  type: 'commerce';

  getOrders(params?: OrderQueryParams): Promise<Order[]>;
  getRevenue(period: 'day' | 'week' | 'month'): Promise<number>;
  getRefunds(days?: number): Promise<Refund[]>;
  getInventory(): Promise<InventoryItem[]>;
}

export interface OrderQueryParams {
  status?: 'pending' | 'processing' | 'shipped' | 'delivered' | 'cancelled';
  from?: Date;
  to?: Date;
  limit?: number;
}

export interface Order {
  id: string;
  customerId: string;
  customerEmail: string;
  total: number;
  status: string;
  createdAt: Date;
  items: OrderItem[];
}

export interface OrderItem {
  id: string;
  name: string;
  quantity: number;
  price: number;
}

export interface Refund {
  id: string;
  orderId: string;
  amount: number;
  reason?: string;
  createdAt: Date;
}

export interface InventoryItem {
  id: string;
  sku: string;
  name: string;
  quantity: number;
  lowStockThreshold: number;
}

/**
 * Mock Shopify Adapter
 */
export class ShopifyAdapter implements CommerceAdapter {
  readonly name = 'Shopify';
  readonly type = 'commerce' as const;

  private connected = false;
  private apiKey?: string;
  private shopDomain?: string;

  constructor(config: { apiKey: string; shopDomain: string }) {
    this.apiKey = config.apiKey;
    this.shopDomain = config.shopDomain;
  }

  async connect(): Promise<boolean> {
    // Mock connection
    this.connected = true;
    return true;
  }

  disconnect(): void {
    this.connected = false;
  }

  isConnected(): boolean {
    return this.connected;
  }

  async healthCheck(): Promise<boolean> {
    return this.connected;
  }

  async getKPIs(): Promise<KPI[]> {
    return [
      {
        id: 'revenue-today',
        name: 'Revenue Today',
        value: 12450,
        unit: 'USD',
        change: 15.3,
        trend: 'up',
        lastUpdated: new Date(),
      },
      {
        id: 'orders-today',
        name: 'Orders Today',
        value: 87,
        unit: 'orders',
        change: -5.2,
        trend: 'down',
        lastUpdated: new Date(),
      },
      {
        id: 'avg-order-value',
        name: 'Avg Order Value',
        value: 143,
        unit: 'USD',
        change: 8.1,
        trend: 'up',
        lastUpdated: new Date(),
      },
    ];
  }

  async getDeltas(): Promise<BusinessDelta[]> {
    const deltas: BusinessDelta[] = [];

    // Mock: Refund spike detection
    const refunds = await this.getRefunds(7);
    if (refunds.length > 10) {
      deltas.push({
        id: 'refund-spike',
        type: 'refund_spike',
        severity: 'high',
        title: 'Unusual Refund Activity',
        description: `${refunds.length} refunds in the last 7 days, 3x normal rate`,
        affectedCount: refunds.length,
        suggestedActions: [],
        detectedAt: new Date(),
      });
    }

    // Mock: Low inventory
    const inventory = await this.getInventory();
    const lowStock = inventory.filter(item => item.quantity < item.lowStockThreshold);
    if (lowStock.length > 0) {
      deltas.push({
        id: 'inventory-low',
        type: 'inventory_low',
        severity: 'medium',
        title: 'Low Stock Alert',
        description: `${lowStock.length} items below reorder threshold`,
        affectedCount: lowStock.length,
        suggestedActions: [],
        detectedAt: new Date(),
      });
    }

    return deltas;
  }

  async getOrders(params?: OrderQueryParams): Promise<Order[]> {
    // Mock data
    return [
      {
        id: 'order-1',
        customerId: 'cust-123',
        customerEmail: 'customer@example.com',
        total: 159.99,
        status: 'processing',
        createdAt: new Date(),
        items: [
          { id: 'item-1', name: 'Product A', quantity: 2, price: 79.99 },
        ],
      },
    ];
  }

  async getRevenue(period: 'day' | 'week' | 'month'): Promise<number> {
    const amounts = {
      day: 12450,
      week: 87150,
      month: 340000,
    };
    return amounts[period];
  }

  async getRefunds(days: number = 30): Promise<Refund[]> {
    // Mock data
    return [
      {
        id: 'refund-1',
        orderId: 'order-123',
        amount: 49.99,
        reason: 'Product defect',
        createdAt: new Date(),
      },
    ];
  }

  async getInventory(): Promise<InventoryItem[]> {
    return [
      {
        id: 'inv-1',
        sku: 'PROD-001',
        name: 'Product A',
        quantity: 45,
        lowStockThreshold: 50,
      },
      {
        id: 'inv-2',
        sku: 'PROD-002',
        name: 'Product B',
        quantity: 120,
        lowStockThreshold: 100,
      },
    ];
  }
}

/**
 * Mock Stripe Adapter
 */
export class StripeAdapter implements CommerceAdapter {
  readonly name = 'Stripe';
  readonly type = 'commerce' as const;

  private connected = false;
  private apiKey?: string;

  constructor(config: { apiKey: string }) {
    this.apiKey = config.apiKey;
  }

  async connect(): Promise<boolean> {
    this.connected = true;
    return true;
  }

  disconnect(): void {
    this.connected = false;
  }

  isConnected(): boolean {
    return this.connected;
  }

  async healthCheck(): Promise<boolean> {
    return this.connected;
  }

  async getKPIs(): Promise<KPI[]> {
    return [
      {
        id: 'payments-today',
        name: 'Payments Today',
        value: 15680,
        unit: 'USD',
        change: 12.4,
        trend: 'up',
        lastUpdated: new Date(),
      },
      {
        id: 'disputes-active',
        name: 'Active Disputes',
        value: 3,
        unit: 'disputes',
        change: -1,
        trend: 'down',
        lastUpdated: new Date(),
      },
    ];
  }

  async getDeltas(): Promise<BusinessDelta[]> {
    // Mock: Check for dispute spike
    return [];
  }

  async getOrders(params?: OrderQueryParams): Promise<Order[]> {
    return [];
  }

  async getRevenue(period: 'day' | 'week' | 'month'): Promise<number> {
    const amounts = {
      day: 15680,
      week: 98500,
      month: 425000,
    };
    return amounts[period];
  }

  async getRefunds(days?: number): Promise<Refund[]> {
    return [];
  }

  async getInventory(): Promise<InventoryItem[]> {
    return [];
  }
}

/**
 * Adapter Factory
 */
export class AdapterFactory {
  private adapters: Map<string, BusinessAdapter> = new Map();

  register(adapter: BusinessAdapter): void {
    this.adapters.set(adapter.name, adapter);
  }

  get(name: string): BusinessAdapter | undefined {
    return this.adapters.get(name);
  }

  getAll(): BusinessAdapter[] {
    return Array.from(this.adapters.values());
  }

  getByType(type: BusinessAdapter['type']): BusinessAdapter[] {
    return this.getAll().filter(adapter => adapter.type === type);
  }
}

export const adapterFactory = new AdapterFactory();
