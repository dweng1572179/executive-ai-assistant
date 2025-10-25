# Google Workspace/Gmail API Setup Guide

Complete guide for setting up Google APIs for the Executive AI Assistant.

## Overview

You need to:
1. Enable Gmail and Calendar APIs
2. Configure OAuth consent screen
3. Create OAuth credentials
4. Generate refresh tokens

## Step 1: Create Google Cloud Project (✅ You've done this!)

- Project name: **Donna**
- User type: **External** (test mode)

## Step 2: Enable Required APIs

1. Go to: https://console.cloud.google.com/apis/library
2. Make sure **"Donna"** is selected in the project dropdown (top of page)
3. Enable these APIs:

### Gmail API
- Search for: **"Gmail API"**
- Click on it
- Click **"Enable"**

### Google Calendar API
- Search for: **"Google Calendar API"**
- Click on it
- Click **"Enable"**

## Step 3: Configure OAuth Consent Screen

1. Go to: https://console.cloud.google.com/apis/credentials/consent
2. You should see **User type: External** ✅
3. Click **"EDIT APP"**

### App Information
- **App name**: Donna
- **User support email**: (your email)
- **App logo**: (optional, skip for now)
- **App domain**: (leave empty)
- **Authorized domains**: (leave empty for testing)
- **Developer contact information**: (your email)
- Click **"Save and Continue"**

### Scopes
1. Click **"Add or Remove Scopes"**
2. Add these scopes by searching and checking the boxes:
   ```
   https://www.googleapis.com/auth/gmail.readonly
   https://www.googleapis.com/auth/gmail.send
   https://www.googleapis.com/auth/gmail.modify
   https://www.googleapis.com/auth/calendar
   https://www.googleapis.com/auth/calendar.events
   ```
3. Click **"Update"**
4. Click **"Save and Continue"**

### Test Users
1. Click **"Add Users"**
2. Enter **YOUR Gmail/Workspace email** (the account you'll use with the assistant)
3. Click **"Add"**
4. Click **"Save and Continue"**

### Summary
- Review and click **"Back to Dashboard"**

## Step 4: Create OAuth 2.0 Credentials

1. Go to: https://console.cloud.google.com/apis/credentials
2. Click **"+ Create Credentials"** → **"OAuth client ID"**
3. **Application type**: Select **"Desktop app"**
4. **Name**: Donna Desktop Client
5. Click **"Create"**

### Download Credentials
You'll see a popup with your credentials:
- **Client ID**: `xxxxxxxxxxxx.apps.googleusercontent.com`
- **Client Secret**: `xxxxxxxxxxxxxxx`

**Important:**
1. Click **"Download JSON"** button
2. Save the file as `credentials.json` in your project root:
   ```
   /Users/darrylweng/executive-ai-assistant/credentials.json
   ```
3. Click **"OK"**

## Step 5: Generate Refresh Token

Now use the helper script to generate your refresh token:

```bash
# Make sure you're in the project directory
cd /Users/darrylweng/executive-ai-assistant

# Run the token generator
python scripts/get_google_tokens.py
```

### What happens:
1. The script will open your browser
2. You'll be asked to log in with your Google account (use the test user you added!)
3. Google will warn "Google hasn't verified this app" - Click **"Advanced"** → **"Go to Donna (unsafe)"**
4. Grant the requested permissions
5. The script will display your tokens!

### Copy the output
The script will show something like:

```bash
# Gmail/Google Workspace Configuration
EMAIL_PROVIDER=gmail
GMAIL_CLIENT_ID=xxxxx.apps.googleusercontent.com
GMAIL_CLIENT_SECRET=xxxxx
GMAIL_REFRESH_TOKEN=xxxxx

# Google Calendar Configuration
CALENDAR_PROVIDER=google
GOOGLE_CALENDAR_CLIENT_ID=xxxxx.apps.googleusercontent.com
GOOGLE_CALENDAR_CLIENT_SECRET=xxxxx
GOOGLE_CALENDAR_REFRESH_TOKEN=xxxxx
```

Copy these lines to your `config/.env` file!

## Step 6: Update config/.env

1. Open `config/.env` in your editor
2. Replace the placeholder values with the tokens from Step 5
3. Save the file

## Troubleshooting

### "Error 400: redirect_uri_mismatch"
- Make sure you selected **"Desktop app"** (not "Web application")
- Desktop apps don't need redirect URIs configured

### "Access blocked: This app's request is invalid"
- Check that you added your email as a **test user** in OAuth consent screen
- Make sure the scopes are configured correctly

### "Gmail API has not been enabled"
- Go back to Step 2 and enable the APIs

### "The user did not grant your application the requested scopes"
- You must approve all requested permissions
- Try running the script again: `python scripts/get_google_tokens.py`

### "invalid_client" error
- Your `credentials.json` file might be incorrect
- Re-download it from Google Cloud Console

## Security Notes

- Keep `credentials.json` and your refresh tokens **private**
- Never commit them to git (they're in `.gitignore`)
- The app is in "Testing" mode - only test users can use it
- For production use, you'd need to verify your app with Google

## Publishing Your App (Optional - For Later)

If you want to remove the "unverified app" warning:

1. Go to OAuth consent screen
2. Click **"Publish App"**
3. Submit for verification (requires verification process)

**For now, testing mode is fine!** You just need to add yourself as a test user.

## Next Steps

Once you have your tokens in `config/.env`:
1. Test the connection: `python src/main.py`
2. The assistant will connect to your Gmail and Calendar!

## Files to Keep Private

These files contain secrets - **never share or commit**:
- `credentials.json` (OAuth client credentials)
- `config/.env` (your refresh tokens)
- `google_tokens.txt` (if you saved it)

All are already in `.gitignore` ✅
