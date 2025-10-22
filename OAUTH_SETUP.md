# Google OAuth Client Setup for MathOS Bot

## The Problem

The bot is getting a `redirect_uri_mismatch` error because the redirect URI we're trying to use doesn't match what's configured in your Google Cloud OAuth client.

## Solution: Update Your Google OAuth Client

### Step 1: Check Your OAuth Client Type

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project
3. Go to **APIs & Services** → **Credentials**
4. Click on your OAuth 2.0 Client ID

### Step 2: Configure Redirect URIs

You should see an "Application type". Based on the type:

#### If Application Type is "Desktop app":
1. Under "Authorized redirect URIs", add: `http://localhost`
2. Click **Save**

#### If Application Type is "Web application":
You'll need to either:
- **Option A**: Change the application type to "Desktop app" (recommended for bots)
- **Option B**: Add `http://localhost` to "Authorized redirect URIs"

### Step 3: Download Updated Credentials

1. After saving changes, download the updated JSON file
2. Copy the entire JSON content
3. Update your `GOOGLE_CREDENTIALS_FILE` environment variable with the new JSON

### Step 4: Redeploy

After updating the credentials:
```bash
fly deploy
```

## Alternative: Manual Token Generation (Recommended for Production)

Instead of authenticating through the Telegram bot in production, you can:

1. **Generate token locally**:
   ```bash
   python generate_token.py
   ```
   This will create `token.pickle` with your credentials

2. **Upload token to Fly.io**:
   ```bash
   fly ssh console
   # Then upload token.pickle to the server
   ```

3. **Or use Fly Secrets** to store the base64-encoded token:
   ```bash
   # Encode token
   base64 token.pickle > token.txt
   
   # Set as Fly secret
   fly secrets set GOOGLE_TOKEN_BASE64="$(cat token.txt)"
   ```

4. **Update code to load from secret** (if using this approach)

## Why This Happens

- Google OAuth requires redirect URIs to match exactly
- For bots/scripts, "Desktop app" type with `http://localhost` is standard
- The deprecated OOB flow (`urn:ietf:wg:oauth:2.0:oob`) no longer works for new OAuth clients
- In production, it's often easier to generate tokens locally and deploy them

## Check Current Configuration

When you run `/practice` in production now, check the logs for:
```
Available redirect URIs (installed): [...]
Using redirect URI: ...
```

This will tell you what redirect URIs are configured in your OAuth client.

