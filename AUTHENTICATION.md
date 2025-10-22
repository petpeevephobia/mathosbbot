# MathOS Bot - Google Authentication Flow

## Overview
The MathOS bot requires Google authentication to create practice worksheets in Google Drive. **Authentication is only required once** - after the initial authentication, the bot automatically refreshes the token as needed.

## When Authentication is Required
- **First time use**: No token exists
- **Token expired and can't be refreshed**: Refresh token is invalid or expired
- **Token corrupted**: The stored token is invalid

## When Authentication is NOT Required
- **Token is valid**: No action needed, proceeds directly to worksheet generation
- **Token expired but refreshable**: Bot automatically refreshes in the background

## Authentication Flows

### Local Development
**First time or when token needs re-authentication:**
1. User sends `/practice` command
2. Bot detects authentication is needed
3. Browser opens automatically to Google sign-in page
4. User authenticates and grants permissions
5. Credentials are saved to `token.pickle`
6. Bot proceeds with worksheet generation

**Subsequent uses:**
1. User sends `/practice` command
2. Bot checks existing token - if valid, proceeds immediately
3. If expired, bot silently refreshes token in background
4. Bot proceeds with worksheet generation

### Production (Fly.io)
**First time or when token needs re-authentication:**
1. User sends `/practice` command
2. Bot detects authentication is needed
3. Bot generates OAuth URL with OOB (out-of-band) redirect
4. Sends authentication link to user via Telegram
5. User clicks link and authenticates with Google
6. Google displays an authorization code
7. User copies the code and sends it to bot: `/auth <code>`
8. Bot exchanges code for credentials
9. Credentials are saved to `token.pickle`
10. User can now use `/practice` to generate worksheets

**Subsequent uses:**
1. User sends `/practice` command
2. Bot checks existing token - if valid, proceeds immediately
3. If expired, bot silently refreshes token and notifies user
4. Bot proceeds with worksheet generation

## Commands

### `/practice`
- Initiates worksheet generation
- **Only triggers authentication if:**
  - No existing token found
  - Token is invalid or can't be refreshed
- **Automatic token refresh** if expired but still refreshable
- In production, sends OAuth link if full authentication required

### `/auth <code>`
- (Production only) Submits Google authorization code
- Completes the OAuth flow
- Saves credentials for future use
- Only needed during initial authentication or re-authentication

### Token Management
- **Valid token**: Used immediately, no user action needed
- **Expired token with refresh capability**: Automatically refreshed silently
- **Invalid/non-refreshable token**: User must re-authenticate
- Tokens are checked on every `/practice` command
- No background refresh jobs - all on-demand when user triggers `/practice`

## Configuration

### Environment Variables
- `GOOGLE_CREDENTIALS_FILE`: JSON string containing OAuth client credentials
- `PORT`: If set, indicates production mode (Fly.io)

### Files
- `token.pickle`: Stores OAuth2 credentials (access & refresh tokens)

## Security Notes
- Each `/practice` command checks and refreshes credentials as needed
- Credentials are stored locally in `token.pickle`
- Authorization codes are single-use and expire quickly
- OAuth flow uses standard Google security practices

## Troubleshooting

### "Missing required parameter: redirect_uri"
- Fixed by using OOB flow in production with explicit redirect_uri
- Requires user to manually copy authorization code

### "No pending authentication found"
- User tried `/auth` without first running `/practice`
- Solution: Run `/practice` first to initiate OAuth flow

### "Failed to process authorization code"
- Authorization code may be expired or invalid
- Ensure entire code is copied correctly
- Try running `/practice` again for a fresh link

