# Troubleshooting redirect_uri_mismatch Error

## Possible Reasons for the Mismatch

### 1. **OAuth Client Type Issue**
**Problem**: Your OAuth client might be the wrong type.

**What to check**:
- Go to Google Cloud Console → APIs & Services → Credentials
- Check your OAuth 2.0 Client ID type

**Expected**:
- Should be **"Desktop app"** (also called "Installed app")
- NOT "Web application"

**Why**: Desktop apps have different redirect URI requirements than web apps.

---

### 2. **No Redirect URI Configured**
**Problem**: Your OAuth client has no redirect URIs set.

**What to check**:
- In Google Cloud Console, open your OAuth client
- Look for "Authorized redirect URIs" section

**Fix**:
- For Desktop app: Add `http://localhost`
- Or: Add `http://localhost:8080`
- Save changes

---

### 3. **Wrong Redirect URI Format**
**Problem**: The redirect URI in your config doesn't match Google's format.

**Common mismatches**:
```
Your config has:    http://localhost:8080/
Google expects:     http://localhost:8080

Your config has:    http://127.0.0.1
Google expects:     http://localhost

Your config has:    urn:ietf:wg:oauth:2.0:oob (deprecated!)
Google expects:     http://localhost
```

---

### 4. **Client Config JSON is Outdated**
**Problem**: The JSON in your `GOOGLE_CREDENTIALS_FILE` environment variable doesn't match what's in Google Cloud Console.

**What happened**:
1. You updated redirect URIs in Google Cloud Console
2. But didn't download the new JSON file
3. Bot is using old redirect URIs from old JSON

**Fix**:
1. In Google Cloud Console, download fresh JSON
2. Update your `GOOGLE_CREDENTIALS_FILE` environment variable
3. Redeploy: `fly deploy`

---

### 5. **Multiple Redirect URIs - Wrong One Selected**
**Problem**: Your OAuth client has multiple redirect URIs, and the code is picking the wrong one.

**Example**:
```
Available: ["http://localhost:8080/", "http://localhost"]
Using: http://localhost:8080/  (first one)
But Google wants: http://localhost
```

**Check the debug info** the bot sends you:
```
🔍 Debug Info:
• Available redirects: ['http://localhost:8080/', 'http://localhost']
• Using redirect: http://localhost:8080/
• Actual in URL: http://localhost:8080/
```

**Fix**: Reorder the redirect URIs in Google Cloud Console so the correct one is first, or modify the code to pick a specific one.

---

### 6. **Port Number Mismatch**
**Problem**: The redirect URI has a port number that doesn't match.

**Examples**:
- Config: `http://localhost:8080`
- Google expects: `http://localhost` (no port)

Or vice versa.

**Fix**: Make sure the port numbers match exactly (or remove ports entirely).

---

### 7. **Trailing Slash Issue**
**Problem**: One has trailing slash, the other doesn't.

**Examples**:
- Your config: `http://localhost/`
- Google expects: `http://localhost`

**Fix**: Match the format exactly, including or excluding the trailing slash.

---

### 8. **Using Web Application Instead of Desktop App**
**Problem**: If your OAuth client is type "Web application", it requires an actual domain.

**What happens**:
- Web apps don't accept `http://localhost` without additional setup
- Need to register your actual domain

**Fix**:
- Option A: Change to "Desktop app" type (RECOMMENDED for bots)
- Option B: Set up proper web redirect with your actual domain

---

## How to Debug

### Step 1: Run `/practice` command
The bot will now send you debug info:
```
🔍 Debug Info:
• Client type: installed
• Available redirects: ['http://localhost']
• Using redirect: http://localhost
• Actual in URL: http://localhost
```

### Step 2: Compare with Google Cloud Console
1. Go to your OAuth client in Google Cloud Console
2. Check "Authorized redirect URIs"
3. Compare with what the bot shows

### Step 3: Check Fly.io Logs
```bash
fly logs
```

Look for these log lines:
```
Available redirect URIs (installed): [...]
Using redirect URI: ...
Actual redirect_uri in URL: ...
```

### Step 4: Match Them Up
The redirect URI must match EXACTLY:
- Same protocol (http vs https)
- Same domain (localhost vs 127.0.0.1)
- Same port (or both no port)
- Same path (or both no path)
- Same trailing slash (or both none)

---

## Recommended Setup for Bots

### Google Cloud Console:
1. **Application type**: Desktop app
2. **Authorized redirect URIs**: `http://localhost`
3. Download the JSON file

### Environment Variable:
```bash
fly secrets set GOOGLE_CREDENTIALS_FILE="$(cat credentials.json)"
```

### Expected Debug Output:
```
• Client type: installed
• Available redirects: ['http://localhost']
• Using redirect: http://localhost
• Actual in URL: http://localhost
```

---

## Alternative Solution: Generate Token Locally

If OAuth in production is too complicated:

1. **Run locally**:
   ```bash
   python generate_token.py
   ```

2. **Upload token.pickle to Fly.io**:
   ```bash
   # Convert to base64
   base64 token.pickle > token.txt
   
   # Set as secret
   fly secrets set GOOGLE_TOKEN="$(cat token.txt)"
   ```

3. **Modify code to load token from secret** (startup code)

This way you only need to authenticate once locally, then deploy the token.

