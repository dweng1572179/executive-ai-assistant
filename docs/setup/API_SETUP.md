# API Setup Guide

Complete guide to setting up API credentials for the Executive AI Assistant HUD.

---

## 📋 Overview

The Executive AI Assistant integrates with multiple third-party services:
- **Google** (Gmail, Calendar)
- **Microsoft** (Outlook, Teams - optional)
- **HubSpot** (CRM - optional)
- **Salesforce** (CRM - optional)

---

## 🔑 Google OAuth Setup (Required)

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Create Project"
3. Name it "Executive AI Assistant"
4. Enable required APIs:
   - Gmail API
   - Google Calendar API
   - Google People API (for contacts)

### Step 2: Configure OAuth Consent Screen

1. Navigate to "APIs & Services" → "OAuth consent screen"
2. Choose "External" user type
3. Fill in application details:
   - App name: "Executive AI Assistant"
   - User support email: your email
   - Developer contact: your email
4. Add scopes:
   - `https://www.googleapis.com/auth/gmail.readonly`
   - `https://www.googleapis.com/auth/gmail.send`
   - `https://www.googleapis.com/auth/gmail.modify`
   - `https://www.googleapis.com/auth/calendar`
   - `https://www.googleapis.com/auth/calendar.readonly`
5. Add test users (your email)

### Step 3: Create OAuth Credentials

1. Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client ID"
2. Application type: "Desktop app"
3. Name: "Executive AI Assistant Desktop"
4. Click "Create"
5. Download JSON credentials

### Step 4: Configure Environment Variables

Create `.env` file in `electron-hud/` directory:

```env
# Google OAuth
GOOGLE_CLIENT_ID=your_client_id_here.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_client_secret_here
```

---

## 📧 Microsoft OAuth Setup (Optional)

### Step 1: Register App in Azure

1. Go to [Azure Portal](https://portal.azure.com/)
2. Navigate to "Azure Active Directory" → "App registrations"
3. Click "New registration"
4. Name: "Executive AI Assistant"
5. Supported account types: "Accounts in any organizational directory and personal Microsoft accounts"
6. Redirect URI: `http://localhost:5173/oauth/callback`
7. Click "Register"

### Step 2: Configure API Permissions

1. Go to "API permissions"
2. Click "Add a permission" → "Microsoft Graph"
3. Select "Delegated permissions"
4. Add permissions:
   - `Mail.Read`
   - `Mail.Send`
   - `Mail.ReadWrite`
   - `Calendars.Read`
   - `Calendars.ReadWrite`
5. Click "Grant admin consent"

### Step 3: Create Client Secret

1. Go to "Certificates & secrets"
2. Click "New client secret"
3. Description: "Executive AI Assistant"
4. Expires: 24 months
5. Copy the secret value (won't be shown again!)

### Step 4: Add to Environment Variables

Update `.env` file:

```env
# Microsoft OAuth
MICROSOFT_CLIENT_ID=your_application_id_here
MICROSOFT_CLIENT_SECRET=your_client_secret_here
```

---

## 🏢 HubSpot API Setup (Optional)

### Step 1: Create Private App

1. Log in to [HubSpot](https://app.hubspot.com/)
2. Go to "Settings" → "Integrations" → "Private Apps"
3. Click "Create private app"
4. Name: "Executive AI Assistant"

### Step 2: Configure Scopes

Select the following scopes:
- **CRM**: `crm.objects.contacts.read`, `crm.objects.contacts.write`
- **CRM**: `crm.objects.companies.read`
- **CRM**: `crm.objects.deals.read`

### Step 3: Generate Token

1. Click "Create app"
2. Copy the access token
3. Store securely

### Step 4: Add to Environment Variables

Update `.env` file:

```env
# HubSpot
HUBSPOT_API_KEY=your_access_token_here
HUBSPOT_PORTAL_ID=your_portal_id_here
```

---

## ⚡ Salesforce API Setup (Optional)

### Step 1: Create Connected App

1. Log in to [Salesforce](https://login.salesforce.com/)
2. Go to "Setup" → "App Manager"
3. Click "New Connected App"
4. Basic Information:
   - Connected App Name: "Executive AI Assistant"
   - API Name: `Executive_AI_Assistant`
   - Contact Email: your email

### Step 2: Enable OAuth Settings

1. Check "Enable OAuth Settings"
2. Callback URL: `http://localhost:5173/oauth/callback`
3. Selected OAuth Scopes:
   - Full access (full)
   - Perform requests at any time (refresh_token, offline_access)
4. Save

### Step 3: Get Consumer Key and Secret

1. Click "Manage Consumer Details"
2. Verify your identity
3. Copy Consumer Key and Consumer Secret

### Step 4: Generate Access Token

Use Salesforce OAuth flow or use the Web Server OAuth Authentication Flow.

For testing, you can use Username-Password flow:

```bash
curl -X POST https://login.salesforce.com/services/oauth2/token \
  -d "grant_type=password" \
  -d "client_id=YOUR_CONSUMER_KEY" \
  -d "client_secret=YOUR_CONSUMER_SECRET" \
  -d "username=YOUR_USERNAME" \
  -d "password=YOUR_PASSWORD+SECURITY_TOKEN"
```

### Step 5: Add to Environment Variables

Update `.env` file:

```env
# Salesforce
SALESFORCE_INSTANCE_URL=https://your-instance.salesforce.com
SALESFORCE_ACCESS_TOKEN=your_access_token_here
SALESFORCE_CLIENT_ID=your_consumer_key_here
SALESFORCE_CLIENT_SECRET=your_consumer_secret_here
```

---

## 🔐 Security Best Practices

### 1. Never Commit Credentials

Add `.env` to `.gitignore`:

```gitignore
.env
.env.local
.env.production
*.key
*.pem
```

### 2. Use Environment-Specific Files

- Development: `.env.development`
- Production: `.env.production`
- Testing: `.env.test`

### 3. Rotate Keys Regularly

- Google/Microsoft: Every 90 days
- HubSpot/Salesforce: Every 6 months

### 4. Limit Scopes

Only request the minimum permissions needed for functionality.

### 5. Monitor Usage

Check API usage in respective dashboards:
- Google Cloud Console → API Usage
- Azure Portal → API Permissions
- HubSpot → Settings → Usage
- Salesforce → Setup → API Usage

---

## ✅ Verification

### Test Google Integration

1. Start the app
2. Go to Settings → Feature Flags
3. Ensure `gmail_integration` is enabled
4. Click "Connect Gmail"
5. Complete OAuth flow
6. Check if emails load in Inbox view

### Test Calendar Integration

1. Enable `calendar_fast_path` feature flag
2. Navigate to Calendar view
3. Verify events load
4. Try creating a test event

### Test CRM Integration

1. Enable `business_data_kpi_dashboard` feature flag
2. Navigate to Business Data view
3. Verify KPIs load from HubSpot/Salesforce

---

## 🐛 Troubleshooting

### "Invalid Client" Error

**Cause**: Client ID or secret is incorrect
**Fix**: Double-check `.env` file and ensure no extra spaces

### "Redirect URI Mismatch"

**Cause**: OAuth redirect URI doesn't match configuration
**Fix**: Ensure `http://localhost:5173/oauth/callback` is added to allowed redirect URIs

### "Insufficient Permissions"

**Cause**: Required API scopes not granted
**Fix**: Review and re-grant permissions in OAuth consent screen

### "Token Expired"

**Cause**: Access token has expired
**Fix**: The app should auto-refresh. If not, reconnect the account.

### "Rate Limit Exceeded"

**Cause**: Too many API requests
**Fix**:
- Google: Default 10,000 requests/day
- HubSpot: 100 requests/10 seconds
- Salesforce: Based on license type

---

## 📚 Additional Resources

- [Google OAuth Documentation](https://developers.google.com/identity/protocols/oauth2)
- [Microsoft Graph Documentation](https://docs.microsoft.com/en-us/graph/auth/)
- [HubSpot API Documentation](https://developers.hubspot.com/docs/api/overview)
- [Salesforce API Documentation](https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/)

---

## 🆘 Support

If you encounter issues:

1. Check feature flag settings
2. Review console logs (Cmd+Option+I)
3. Verify API credentials
4. Check network tab for API errors
5. Review this guide

For bugs or feature requests, open an issue on GitHub.

---

**Last Updated**: October 27, 2025
**Version**: 1.0.0
