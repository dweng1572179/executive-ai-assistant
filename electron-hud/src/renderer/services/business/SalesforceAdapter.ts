/**
 * Salesforce CRM Adapter
 *
 * Integrates with Salesforce API for CRM data.
 * Part of Phase 4: Business Data Hub
 */

import type { KPI, BusinessDelta, CRMContact } from '../types';
import type { CRMAdapter } from './BusinessAdapter';

interface SalesforceConfig {
  instanceUrl: string;
  accessToken: string;
  clientId?: string;
  clientSecret?: string;
}

class SalesforceAdapter implements CRMAdapter {
  readonly name = 'Salesforce';
  readonly type = 'crm' as const;

  private config: SalesforceConfig;
  private connected = false;

  constructor(config: SalesforceConfig) {
    this.config = config;
  }

  async connect(): Promise<boolean> {
    try {
      const response = await this.makeRequest('/services/data/v57.0/');
      this.connected = response.ok;
      return this.connected;
    } catch {
      return false;
    }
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
    const kpis: KPI[] = [
      {
        id: 'sf-opportunities',
        name: 'Open Opportunities',
        value: 0,
        unit: 'opps',
        change: 0,
        trend: 'stable',
        lastUpdated: new Date(),
      },
    ];
    return kpis;
  }

  async getDeltas(): Promise<BusinessDelta[]> {
    return [];
  }

  async getContacts(limit: number = 100): Promise<CRMContact[]> {
    try {
      const query = `SELECT Id, Email, FirstName, LastName, Title, Account.Name FROM Contact LIMIT ${limit}`;
      const response = await this.makeRequest(
        `/services/data/v57.0/query?q=${encodeURIComponent(query)}`
      );
      const data = await response.json();

      return (data.records || []).map((record: any) => ({
        id: record.Id,
        email: record.Email,
        name: `${record.FirstName || ''} ${record.LastName || ''}`.trim(),
        company: record.Account?.Name,
        role: record.Title,
      }));
    } catch {
      return [];
    }
  }

  async getContact(id: string): Promise<CRMContact> {
    const query = `SELECT Id, Email, FirstName, LastName, Title FROM Contact WHERE Id='${id}'`;
    const response = await this.makeRequest(
      `/services/data/v57.0/query?q=${encodeURIComponent(query)}`
    );
    const data = await response.json();
    const record = data.records[0];

    return {
      id: record.Id,
      email: record.Email,
      name: `${record.FirstName || ''} ${record.LastName || ''}`.trim(),
      role: record.Title,
    };
  }

  async searchContacts(query: string): Promise<CRMContact[]> {
    const sosl = `FIND {${query}} IN EMAIL FIELDS RETURNING Contact(Id, Email, FirstName, LastName, Title)`;
    const response = await this.makeRequest(
      `/services/data/v57.0/search?q=${encodeURIComponent(sosl)}`
    );
    const data = await response.json();

    return (data.searchRecords || []).map((record: any) => ({
      id: record.Id,
      email: record.Email,
      name: `${record.FirstName || ''} ${record.LastName || ''}`.trim(),
      role: record.Title,
    }));
  }

  async updateContact(id: string, data: Partial<CRMContact>): Promise<CRMContact> {
    const body: Record<string, string> = {};
    if (data.email) body.Email = data.email;
    if (data.name) {
      const [firstname, ...lastname] = data.name.split(' ');
      body.FirstName = firstname;
      body.LastName = lastname.join(' ');
    }
    if (data.role) body.Title = data.role;

    await this.makeRequest(`/services/data/v57.0/sobjects/Contact/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(body),
    });

    return this.getContact(id);
  }

  private async makeRequest(endpoint: string, options?: RequestInit): Promise<Response> {
    const url = `${this.config.instanceUrl}${endpoint}`;
    return fetch(url, {
      ...options,
      headers: {
        Authorization: `Bearer ${this.config.accessToken}`,
        'Content-Type': 'application/json',
        ...options?.headers,
      },
    });
  }
}

export { SalesforceAdapter };
