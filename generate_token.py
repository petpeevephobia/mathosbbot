"""
Script to generate a proper token.pickle file with refresh_token for auto-refresh capability.
Run this script once locally to create the token, then deploy it to production.
"""

import os
import pickle
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Scopes required for Google Drive and Docs
SCOPES = ['https://www.googleapis.com/auth/drive.file', 'https://www.googleapis.com/auth/documents']

print("=" * 60)
print("Google OAuth2 Token Generator with Refresh Token")
print("=" * 60)
print()

# Load OAuth2 credentials from environment variable
google_creds_json = os.getenv('GOOGLE_CREDENTIALS_FILE')

if not google_creds_json:
    print("❌ Error: GOOGLE_CREDENTIALS_FILE environment variable not found")
    print()
    print("Please set the GOOGLE_CREDENTIALS_FILE environment variable with your")
    print("OAuth2 client credentials JSON (not service account).")
    exit(1)

try:
    print("📝 Loading OAuth2 client credentials...")
    client_config = json.loads(google_creds_json)
    
    print("✅ Credentials loaded successfully")
    print()
    print("🌐 Starting OAuth2 flow...")
    print("   This will open your browser for authentication.")
    print()
    
    # Create flow with offline access to get refresh_token
    flow = InstalledAppFlow.from_client_config(
        client_config,
        SCOPES,
        redirect_uri='http://localhost:8080/'
    )
    
    # CRITICAL: Run with access_type='offline' to get refresh_token
    # prompt='consent' forces the consent screen to ensure we get a refresh_token
    creds = flow.run_local_server(
        port=8080,
        access_type='offline',
        prompt='consent'
    )
    
    print()
    print("✅ Authentication successful!")
    print()
    
    # Verify the credentials have all required fields
    print("🔍 Verifying credentials...")
    has_refresh = hasattr(creds, 'refresh_token') and creds.refresh_token
    has_client_id = hasattr(creds, 'client_id') and creds.client_id
    has_client_secret = hasattr(creds, 'client_secret') and creds.client_secret
    has_token_uri = hasattr(creds, 'token_uri') and creds.token_uri
    
    print(f"   Refresh Token: {'✓' if has_refresh else '✗'}")
    print(f"   Client ID: {'✓' if has_client_id else '✗'}")
    print(f"   Client Secret: {'✓' if has_client_secret else '✗'}")
    print(f"   Token URI: {'✓' if has_token_uri else '✗'}")
    print()
    
    if not all([has_refresh, has_client_id, has_client_secret, has_token_uri]):
        print("⚠️  Warning: Some required fields are missing!")
        print("   Auto-refresh may not work properly.")
        print()
    
    # Save to token.pickle
    print("💾 Saving credentials to token.pickle...")
    with open('token.pickle', 'wb') as token:
        pickle.dump(creds, token)
    
    print("✅ token.pickle created successfully!")
    print()
    print("=" * 60)
    print("SUCCESS!")
    print("=" * 60)
    print()
    print("Your token.pickle file is ready with auto-refresh capability.")
    print("You can now:")
    print("  1. Test it locally with: python main.py")
    print("  2. Deploy it to production (Fly.io)")
    print()
    print("The token will auto-refresh daily at 12:00 AM Singapore time.")
    print("=" * 60)
    
except json.JSONDecodeError as e:
    print(f"❌ Error: Invalid JSON in GOOGLE_CREDENTIALS_FILE")
    print(f"   {e}")
    exit(1)
except Exception as e:
    print(f"❌ Error during OAuth flow: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

