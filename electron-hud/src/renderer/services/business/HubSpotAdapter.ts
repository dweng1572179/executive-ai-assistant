/**
 * HubSpot CRM Adapter
 *
 * Integrates with HubSpot API to fetch:
 * - Contacts and companies
 * - Deals and pipeline data
 * - Recent activities
 * - KPIs and metrics
 *
 * Part of Phase 4: Business Data Hub
 */

import type { KPI, BusinessDelta, CRMContact, SuggestedAction } from '../types';
import type { CRMAdapter } from './BusinessAdapter';

/**
 * HubSpot API configuration
 */
interface HubSpotConfig {
  apiKey: string;
  portalId?: string;
}

/**
 * HubSpot deal
 */
interface HubSpotDeal {
  id: string;
  properties: {
    dealname: string;
    amount: string;
    dealstage: string;
    closedate: string;
    pipeline: string;
  };
}

/**
 * HubSpot contact
 */
interface HubSpotContactProperties {
  email: string;
  firstname?: string;
  lastname?: string;
  company?: string;
  jobtitle?: string;
  hs_lead_status?: string;
  lifecyclestage?: string;
}

class HubSpotAdapter implements CRMAdapter {
  readonly name = 'HubSpot';
  readonly type = 'crm' as const;

  private config: HubSpotConfig;
  private connected = false;
  private baseUrl = 'https://api.hubapi.com';

  constructor(config: HubSpotConfig) {
    this.config = config;
  }

  /**
   * Connect to HubSpot
   */
  async connect(): Promise<boolean> {
    try {
      // Test API key by fetching account info
      const response = await this.makeRequest('/integrations/v1/me');

      if (response.ok) {
        this.connected = true;
        console.log('[HubSpotAdapter] Connected successfully');
        return true;
      } else {
        console.error('[HubSpotAdapter] Connection failed:', await response.text());
        return false;
      }
    } catch (error) {
      console.error('[HubSpotAdapter] Connection error:', error);
      return false;
    }
  }

  /**
   * Disconnect
   */
  disconnect(): void {
    this.connected = false;
    console.log('[HubSpotAdapter] Disconnected');
  }

  /**
   * Check if connected
   */
  isConnected(): boolean {
    return this.connected;
  }

  /**
   * Health check
   */
  async healthCheck(): Promise<boolean> {
    if (!this.connected) return false;

    try {
      const response = await this.makeRequest('/integrations/v1/me');
      return response.ok;
    } catch {
      return false;
    }
  }

  /**
   * Get KPIs
   */
  async getKPIs(): Promise<KPI[]> {
    if (!this.connected) {
      throw new Error('Not connected to HubSpot');
    }

    const kpis: KPI[] = [];

    try {
      // Fetch deals
      const deals = await this.getDeals();

      // Calculate total pipeline value
      const totalValue = deals.reduce(
        (sum, deal) => sum + parseFloat(deal.properties.amount || '0'),
        0
      );

      kpis.push({
        id: 'pipeline-value',
        name: 'Total Pipeline Value',
        value: totalValue,
        unit: 'USD',
        change: 0, // Would need historical data
        trend: 'stable',
        lastUpdated: new Date(),
      });

      // Count open deals
      const openDeals = deals.filter(
        (d) => d.properties.dealstage !== 'closedwon' && d.properties.dealstage !== 'closedlost'
      );

      kpis.push({
        id: 'open-deals',
        name: 'Open Deals',
        value: openDeals.length,
        unit: 'deals',
        change: 0,
        trend: 'stable',
        lastUpdated: new Date(),
      });

      // Fetch contacts
      const contacts = await this.getContacts(100);

      kpis.push({
        id: 'total-contacts',
        name: 'Total Contacts',
        value: contacts.length,
        unit: 'contacts',
        change: 0,
        trend: 'stable',
        lastUpdated: new Date(),
      });

      return kpis;
    } catch (error) {
      console.error('[HubSpotAdapter] Error fetching KPIs:', error);
      return [];
    }
  }

  /**
   * Get business deltas (anomalies, risks)
   */
  async getDeltas(): Promise<BusinessDelta[]> {
    if (!this.connected) {
      throw new Error('Not connected to HubSpot');
    }

    const deltas: BusinessDelta[] = [];

    try {
      const deals = await this.getDeals();

      // Check for stalled deals (no activity in 30 days)
      const stalledDeals = deals.filter((deal) => {
        // Would need to fetch deal engagement data
        // For now, mock the check
        return false;
      });

      if (stalledDeals.length > 0) {
        deltas.push({
          id: 'pipeline-stall',
          type: 'pipeline_stall',
          severity: 'high',
          title: 'Pipeline Stall Detected',
          description: `${stalledDeals.length} deals have had no activity in 30+ days`,
          affectedCount: stalledDeals.length,
          suggestedActions: [
            {
              id: 'review-stalled',
              type: 'task',
              title: 'Review Stalled Deals',
              description: 'Reach out to re-engage stalled opportunities',
              priority: 'high',
              estimatedMinutes: 30,
              rationale: 'Prevent deal decay',
              actions: [],
            },
          ],
          detectedAt: new Date(),
        });
      }

      return deltas;
    } catch (error) {
      console.error('[HubSpotAdapter] Error detecting deltas:', error);
      return [];
    }
  }

  /**
   * Get contacts
   */
  async getContacts(limit: number = 100): Promise<CRMContact[]> {
    if (!this.connected) {
      throw new Error('Not connected to HubSpot');
    }

    try {
      const response = await this.makeRequest(
        `/crm/v3/objects/contacts?limit=${limit}&properties=email,firstname,lastname,company,jobtitle,hs_lead_status,lifecyclestage`
      );

      if (!response.ok) {
        throw new Error(`Failed to fetch contacts: ${response.statusText}`);
      }

      const data = await response.json();
      const hubspotContacts = data.results || [];

      const contacts: CRMContact[] = hubspotContacts.map((hsc: any) => {
        const props: HubSpotContactProperties = hsc.properties;

        return {
          id: hsc.id,
          email: props.email,
          name: `${props.firstname || ''} ${props.lastname || ''}`.trim() || props.email,
          company: props.company,
          role: props.jobtitle,
          stage: props.lifecyclestage,
          tags: props.hs_lead_status ? [props.hs_lead_status] : undefined,
        };
      });

      return contacts;
    } catch (error) {
      console.error('[HubSpotAdapter] Error fetching contacts:', error);
      throw error;
    }
  }

  /**
   * Get a single contact
   */
  async getContact(id: string): Promise<CRMContact> {
    if (!this.connected) {
      throw new Error('Not connected to HubSpot');
    }

    try {
      const response = await this.makeRequest(
        `/crm/v3/objects/contacts/${id}?properties=email,firstname,lastname,company,jobtitle,hs_lead_status,lifecyclestage`
      );

      if (!response.ok) {
        throw new Error(`Failed to fetch contact: ${response.statusText}`);
      }

      const data = await response.json();
      const props: HubSpotContactProperties = data.properties;

      return {
        id: data.id,
        email: props.email,
        name: `${props.firstname || ''} ${props.lastname || ''}`.trim() || props.email,
        company: props.company,
        role: props.jobtitle,
        stage: props.lifecyclestage,
        tags: props.hs_lead_status ? [props.hs_lead_status] : undefined,
      };
    } catch (error) {
      console.error('[HubSpotAdapter] Error fetching contact:', error);
      throw error;
    }
  }

  /**
   * Search contacts
   */
  async searchContacts(query: string): Promise<CRMContact[]> {
    if (!this.connected) {
      throw new Error('Not connected to HubSpot');
    }

    try {
      const response = await this.makeRequest('/crm/v3/objects/contacts/search', {
        method: 'POST',
        body: JSON.stringify({
          filterGroups: [
            {
              filters: [
                {
                  propertyName: 'email',
                  operator: 'CONTAINS_TOKEN',
                  value: query,
                },
              ],
            },
          ],
          properties: ['email', 'firstname', 'lastname', 'company', 'jobtitle'],
          limit: 20,
        }),
      });

      if (!response.ok) {
        throw new Error(`Search failed: ${response.statusText}`);
      }

      const data = await response.json();
      const hubspotContacts = data.results || [];

      const contacts: CRMContact[] = hubspotContacts.map((hsc: any) => {
        const props = hsc.properties;

        return {
          id: hsc.id,
          email: props.email,
          name: `${props.firstname || ''} ${props.lastname || ''}`.trim() || props.email,
          company: props.company,
          role: props.jobtitle,
        };
      });

      return contacts;
    } catch (error) {
      console.error('[HubSpotAdapter] Error searching contacts:', error);
      throw error;
    }
  }

  /**
   * Update contact
   */
  async updateContact(
    id: string,
    data: Partial<CRMContact>
  ): Promise<CRMContact> {
    if (!this.connected) {
      throw new Error('Not connected to HubSpot');
    }

    try {
      // Map our contact fields to HubSpot properties
      const properties: Record<string, string> = {};

      if (data.email) properties.email = data.email;
      if (data.name) {
        const [firstname, ...lastname] = data.name.split(' ');
        properties.firstname = firstname;
        properties.lastname = lastname.join(' ');
      }
      if (data.company) properties.company = data.company;
      if (data.role) properties.jobtitle = data.role;

      const response = await this.makeRequest(`/crm/v3/objects/contacts/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ properties }),
      });

      if (!response.ok) {
        throw new Error(`Failed to update contact: ${response.statusText}`);
      }

      const result = await response.json();
      const props = result.properties;

      return {
        id: result.id,
        email: props.email,
        name: `${props.firstname || ''} ${props.lastname || ''}`.trim() || props.email,
        company: props.company,
        role: props.jobtitle,
      };
    } catch (error) {
      console.error('[HubSpotAdapter] Error updating contact:', error);
      throw error;
    }
  }

  /**
   * Get deals
   */
  private async getDeals(limit: number = 100): Promise<HubSpotDeal[]> {
    try {
      const response = await this.makeRequest(
        `/crm/v3/objects/deals?limit=${limit}&properties=dealname,amount,dealstage,closedate,pipeline`
      );

      if (!response.ok) {
        throw new Error(`Failed to fetch deals: ${response.statusText}`);
      }

      const data = await response.json();
      return data.results || [];
    } catch (error) {
      console.error('[HubSpotAdapter] Error fetching deals:', error);
      return [];
    }
  }

  /**
   * Make API request to HubSpot
   */
  private async makeRequest(
    endpoint: string,
    options?: RequestInit
  ): Promise<Response> {
    const url = `${this.baseUrl}${endpoint}`;

    const headers = {
      Authorization: `Bearer ${this.config.apiKey}`,
      'Content-Type': 'application/json',
      ...options?.headers,
    };

    return fetch(url, {
      ...options,
      headers,
    });
  }
}

// Export the class
export { HubSpotAdapter };
