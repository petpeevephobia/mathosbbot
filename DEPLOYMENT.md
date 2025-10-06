# Fly.io Deployment Guide for MathOS Bot

This guide will help you deploy your MathOS Telegram bot to Fly.io.

## Prerequisites

1. **Fly.io CLI installed**: Install from [fly.io/docs/hands-on/install-flyctl/](https://fly.io/docs/hands-on/install-flyctl/)
2. **Fly.io account**: Sign up at [fly.io](https://fly.io)
3. **Docker installed**: For local testing (optional)

## Pre-Deployment Setup

### 1. Google Service Account Setup (Required for Production)

Since the bot uses Google Drive API, you need to set up a Service Account for production:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Google Drive API and Google Docs API
4. Create a Service Account:
   - Go to "IAM & Admin" > "Service Accounts"
   - Click "Create Service Account"
   - Give it a name (e.g., "mathos-bot")
   - Grant it "Editor" role
5. Create and download a JSON key file
6. Rename it to `credentials.json` and place it in your project root

### 2. Environment Variables

Create a `.env` file with your secrets:

```env
BOT_TOKEN=your_telegram_bot_token_here
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_CREDENTIALS_FILE=credentials.json
```

## Deployment Steps

### 1. Login to Fly.io

```bash
fly auth login
```

### 2. Initialize Fly.io App

```bash
fly launch --no-deploy
```

This will create a `fly.toml` file (already created in this project).

### 3. Set Environment Variables

Set your secrets in Fly.io:

```bash
fly secrets set BOT_TOKEN=your_telegram_bot_token_here
fly secrets set OPENAI_API_KEY=your_openai_api_key_here
```

### 4. Deploy the Application

```bash
fly deploy
```

### 5. Verify Deployment

Check the status:

```bash
fly status
```

View logs:

```bash
fly logs
```

## Important Notes

### Google Drive Integration

- **Development**: Uses OAuth2 flow (requires browser interaction)
- **Production**: Uses Service Account (no browser interaction needed)
- The bot automatically detects the environment and uses the appropriate authentication method

### File Storage

- The `credentials.json` file will be included in the Docker image
- The `token.pickle` file is not needed in production (only for OAuth2 development)
- Prompt files in the `prompts/` directory are included in the deployment

### Scaling

The bot is configured to:
- Auto-stop machines when not in use
- Auto-start machines when needed
- Start with 0 machines running (cost-effective)
- Use 256MB RAM and 1 shared CPU

## Troubleshooting

### Common Issues

1. **Google API Errors**: Ensure your Service Account has proper permissions
2. **Memory Issues**: The bot is configured for 256MB RAM - if you need more, update `fly.toml`
3. **Bot Not Responding**: Check logs with `fly logs`

### Useful Commands

```bash
# View app status
fly status

# View logs
fly logs

# SSH into the container
fly ssh console

# Scale the app
fly scale count 1

# Deploy updates
fly deploy

# View secrets
fly secrets list
```

## Cost Optimization

The current configuration is optimized for cost:
- Machines auto-stop when idle
- Minimal resource allocation (256MB RAM, 1 CPU)
- Only runs when needed

## Security Notes

- Never commit `credentials.json` or `.env` files to version control
- Use Fly.io secrets for sensitive environment variables
- The Service Account should have minimal required permissions

## Monitoring

Monitor your bot's health:
- Check logs regularly: `fly logs`
- Monitor resource usage in Fly.io dashboard
- Set up alerts for errors if needed

## Updates

To update your bot:
1. Make your changes locally
2. Test locally if possible
3. Run `fly deploy` to deploy updates
4. Monitor logs for any issues

## Support

If you encounter issues:
1. Check the logs: `fly logs`
2. Verify your environment variables: `fly secrets list`
3. Ensure your Google Service Account is properly configured
4. Check Fly.io status page for any service issues
