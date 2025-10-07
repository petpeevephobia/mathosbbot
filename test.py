import json
import os
from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Load environment variables
load_dotenv()

# Load Service Account credentials
google_creds_json = os.getenv('GOOGLE_CREDENTIALS_FILE')
creds_info = json.loads(google_creds_json)
creds = service_account.Credentials.from_service_account_info(creds_info, scopes=['https://www.googleapis.com/auth/drive.file'])
service = build('drive', 'v3', credentials=creds)

# List all files in the MathOS folder
results = service.files().list(
    q="'1ZzMdTSjXbbgaoh0DvmoVp0fGtE7Z8D42' in parents",
    fields="files(id, name, createdTime, webViewLink)"
).execute()

files = results.get('files', [])
print(f"Files in MathOS folder: {len(files)}")
for file in files:
    print(f"- {file.get('name')} (ID: {file.get('id')})")
    print(f"  Created: {file.get('createdTime')}")
    print(f"  Direct Link: {file.get('webViewLink')}")
    print()