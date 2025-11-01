/**
 * OAuth and Authentication Type Definitions
 */

export type Provider = 'google' | 'microsoft';

export type Scope =
  | 'email.read'
  | 'email.send'
  | 'email.modify'
  | 'calendar.read'
  | 'calendar.write'
  | 'drive.read'
  | 'crm.read'
  | 'crm.write';

export interface OAuthCredentials {
  clientId: string;
  clientSecret: string;
  redirectUri: string;
}

export interface OAuthToken {
  accessToken: string;
  refreshToken?: string;
  expiresAt: Date;
  scope: string[];
  tokenType: 'Bearer';
}

export interface Account {
  id: string;
  provider: Provider;
  email: string;
  displayName: string;
  avatarUrl?: string;
  token: OAuthToken;
  scopes: Scope[];
  isDefault: boolean;
  addedAt: Date;
  lastUsed?: Date;
}

export interface OAuthConfig {
  provider: Provider;
  credentials: OAuthCredentials;
  scopes: Scope[];
  authUrl: string;
  tokenUrl: string;
}
