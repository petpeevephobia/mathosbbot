import pickle
import os

if not os.path.exists('token.pickle'):
    print("❌ token.pickle file not found")
    exit(1)

print("📋 Inspecting token.pickle...\n")

try:
    with open('token.pickle', 'rb') as f:
        creds = pickle.load(f)
    
    print("✅ token.pickle loaded successfully\n")
    print("=" * 50)
    print("CREDENTIAL FIELDS:")
    print("=" * 50)
    
    # Check all important fields
    fields_to_check = [
        ('token', 'Access Token'),
        ('refresh_token', 'Refresh Token'),
        ('client_id', 'Client ID'),
        ('client_secret', 'Client Secret'),
        ('token_uri', 'Token URI'),
        ('scopes', 'Scopes'),
        ('expiry', 'Expiry Time')
    ]
    
    for field, display_name in fields_to_check:
        has_field = hasattr(creds, field)
        field_value = getattr(creds, field, None) if has_field else None
        
        if field_value:
            if field in ['token', 'refresh_token', 'client_secret']:
                # Mask sensitive data
                masked = field_value[:10] + "..." if len(str(field_value)) > 10 else "***"
                print(f"✓ {display_name:20} : {masked}")
            else:
                print(f"✓ {display_name:20} : {field_value}")
        else:
            print(f"✗ {display_name:20} : MISSING")
    
    print("\n" + "=" * 50)
    print("TOKEN STATUS:")
    print("=" * 50)
    
    if hasattr(creds, 'valid'):
        print(f"Valid: {creds.valid}")
    if hasattr(creds, 'expired'):
        print(f"Expired: {creds.expired}")
    
    print("\n" + "=" * 50)
    print("AUTO-REFRESH CAPABILITY:")
    print("=" * 50)
    
    can_refresh = all([
        hasattr(creds, 'refresh_token') and creds.refresh_token,
        hasattr(creds, 'client_id') and creds.client_id,
        hasattr(creds, 'client_secret') and creds.client_secret,
        hasattr(creds, 'token_uri') and creds.token_uri
    ])
    
    if can_refresh:
        print("✅ Token CAN auto-refresh (all required fields present)")
    else:
        print("❌ Token CANNOT auto-refresh (missing required fields)")
        print("\nMissing fields:")
        if not (hasattr(creds, 'refresh_token') and creds.refresh_token):
            print("  - refresh_token")
        if not (hasattr(creds, 'client_id') and creds.client_id):
            print("  - client_id")
        if not (hasattr(creds, 'client_secret') and creds.client_secret):
            print("  - client_secret")
        if not (hasattr(creds, 'token_uri') and creds.token_uri):
            print("  - token_uri")
    
    print("=" * 50)
    
except Exception as e:
    print(f"❌ Error reading token.pickle: {e}")
    import traceback
    traceback.print_exc()

