# OAuth Production Setup - Never Expire Tokens Again

## Problem: Tokens Expire Every 7 Days

If your OAuth app is in **"Testing" mode**, Google expires refresh tokens after **7 days**. This causes the system to fail with:
```
google.auth.exceptions.RefreshError: invalid_grant: Token has been expired or revoked
```

## Solution: Set OAuth App to Production Mode

### Step 1: Publish OAuth Consent Screen to Production

1. Go to [Google Cloud Console - OAuth Consent Screen](https://console.cloud.google.com/apis/credentials/consent)
2. Select your project
3. Look for **"Publishing status"** - if it says **"Testing"**, you need to publish
4. Click **"PUBLISH APP"** button
5. Confirm the publication

### Step 2: Verify Publishing Status

After publishing:
- **Testing** = Tokens expire every 7 days ❌
- **Production** = Tokens NEVER expire (unless revoked) ✅

### Important Notes

**Do I need verification?**
- If your app is for **personal use only** or **internal organization use**, you do NOT need Google verification
- You can publish to Production without verification
- Google may show a warning to users, but that's acceptable for internal tools

**What if Google requires verification?**
- This only applies if you're distributing the app to external users
- For personal/internal use, you can safely ignore verification requirements
- The warning screen users see is acceptable for internal tools

### Step 3: Regenerate Tokens

After publishing to Production, regenerate your tokens:

```bash
# Run the token generator
python3 scripts/get_google_tokens.py

# Follow the OAuth flow
# Copy the new tokens to your .env file
```

### Step 4: Verify Token Expiration

New tokens from Production mode:
- **Access token**: Expires in 1 hour (auto-refreshed)
- **Refresh token**: NEVER expires (unless explicitly revoked)

## Alternative: Keep Testing Mode with Auto-Refresh

If you can't publish to Production, the system will now:
1. Detect expired refresh tokens on startup
2. Alert you with clear instructions
3. Provide a simple re-authentication command

But **Production mode is strongly recommended** to avoid weekly re-authentication.

## Monitoring Token Health

The system now monitors token health:
- Checks on startup
- Validates every 6 hours
- Alerts if tokens will expire soon
- Auto-refreshes access tokens

## Common Issues

### "Testing" mode tokens still expiring
- Make sure you clicked "PUBLISH APP", not just "Save"
- Regenerate tokens AFTER publishing
- Old tokens from Testing mode will still expire - you need new ones

### Refresh token is null
- This happens if you decline permissions during OAuth flow
- Re-run `scripts/get_google_tokens.py` and accept all permissions

### "Access blocked" error
- Add your email as a Test User in OAuth consent screen
- Or publish to Production mode

## Reference

- [Google OAuth Token Expiration Policy](https://developers.google.com/identity/protocols/oauth2#expiration)
- [Publishing OAuth Apps](https://support.google.com/cloud/answer/10311615)
