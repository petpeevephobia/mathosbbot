import logging
import os
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from openai import OpenAI
from google.oauth2 import service_account
from googleapiclient.discovery import build

# Load environment variables from .env file
load_dotenv()

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot token from environment variables
BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in environment variables. Please check your .env file.")

# OpenAI API key from environment variables
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY not found in environment variables. Please check your .env file.")

# Initialize OpenAI client
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Google Drive API setup - Using Service Account for production
GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
GOOGLE_SCOPES = ['https://www.googleapis.com/auth/drive.file', 'https://www.googleapis.com/auth/documents']

# Initialize Google services with Service Account (production-ready)
logger.info("Starting Google services initialization...")
try:
    # Check if we're in production (Fly.io sets PORT env var)
    is_production = os.getenv('PORT') is not None
    logger.info(f"Production mode: {is_production}, PORT env var: {os.getenv('PORT')}")
    
    if is_production:
        # In production, use service account credentials from environment variable
        import json
        
        logger.info("Production mode detected - initializing Google services")
        logger.info(f"All env vars starting with GOOGLE: {[k for k in os.environ.keys() if k.startswith('GOOGLE')]}")
        logger.info(f"GOOGLE_CREDENTIALS_FILE env var: {os.getenv('GOOGLE_CREDENTIALS_FILE', 'NOT_SET')}")
        
        # Try to get credentials from environment variable first
        google_creds_json = os.getenv('GOOGLE_CREDENTIALS_FILE')
        logger.info(f"GOOGLE_CREDENTIALS_FILE env var exists: {google_creds_json is not None}")
        if google_creds_json:
            try:
                logger.info("Attempting to parse Google credentials JSON...")
                # Parse the JSON from environment variable
                creds_info = json.loads(google_creds_json)
                logger.info(f"Successfully parsed credentials. Type: {type(creds_info)}")
                logger.info(f"Credentials keys: {list(creds_info.keys()) if isinstance(creds_info, dict) else 'Not a dict'}")
                
                creds = service_account.Credentials.from_service_account_info(
                    creds_info, scopes=GOOGLE_SCOPES)
                logger.info("Service account credentials created successfully")
                
                drive_service = build('drive', 'v3', credentials=creds)
                docs_service = build('docs', 'v1', credentials=creds)
                google_services_available = True
                logger.info("Google services initialized with Service Account from env var (production)")
            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing error: {e}")
                logger.error(f"First 100 chars of credentials: {google_creds_json[:100] if google_creds_json else 'None'}")
                google_services_available = False
            except Exception as e:
                logger.error(f"Failed to initialize Google services: {e}")
                logger.error(f"Error type: {type(e)}")
                google_services_available = False
        elif os.path.exists(GOOGLE_CREDENTIALS_FILE):
            # Fallback to file if env var not set
            creds = service_account.Credentials.from_service_account_file(
                GOOGLE_CREDENTIALS_FILE, scopes=GOOGLE_SCOPES)
            drive_service = build('drive', 'v3', credentials=creds)
            docs_service = build('docs', 'v1', credentials=creds)
            google_services_available = True
            logger.info("Google services initialized with Service Account from file (production)")
        else:
            logger.warning("Google credentials not found in production (neither env var nor file)")
            google_services_available = False
    else:
        # In development, use OAuth2 flow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        import pickle
        
        creds = None
        # The file token.pickle stores the user's access and refresh tokens.
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                creds = pickle.load(token)
        
        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    GOOGLE_CREDENTIALS_FILE, GOOGLE_SCOPES)
                # Use local server with proper redirect URI
                try:
                    creds = flow.run_local_server(port=8080, open_browser=True)
                except Exception as e:
                    logger.warning(f"Auto-open browser failed: {e}")
                    print("\n" + "="*50)
                    print("BROWSER AUTO-OPEN FAILED")
                    print("="*50)
                    print("Please manually open this URL in your browser:")
                    print(flow.authorization_url()[0])
                    print("="*50)
                    creds = flow.run_local_server(port=8080, open_browser=False)
            
            # Save the credentials for the next run
            with open('token.pickle', 'wb') as token:
                pickle.dump(creds, token)
        
        drive_service = build('drive', 'v3', credentials=creds)
        docs_service = build('docs', 'v1', credentials=creds)
        google_services_available = True
        logger.info("Google services initialized with OAuth2 (development)")
    
except Exception as e:
    logger.error(f"Google services initialization failed: {e}")
    logger.error(f"Error type: {type(e)}")
    import traceback
    logger.error(f"Traceback: {traceback.format_exc()}")
    google_services_available = False

async def get_chatgpt_response(prompt: str) -> str:
    """Send prompt to ChatGPT and get response."""
    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful math tutor that creates detailed practice worksheets and provides step-by-step solutions. Always format your output with numbered questions (Question 1:, Question 2:, etc.) and numbered solutions (Solution 1:, Solution 2:, etc.) for easy identification. Do not use markdown formatting - use plain text only."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2000,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        return f"❌ Sorry, I encountered an error while generating your practice session. Please try again later."

def clean_text_formatting(text: str) -> str:
    """Remove markdown formatting for cleaner Google Docs output."""
    import re
    
    # Remove markdown headers (# ## ###)
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    
    # Remove bold formatting (**text** or __text__)
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'__(.*?)__', r'\1', text)
    
    # Remove italic formatting (*text* or _text_)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'_(.*?)_', r'\1', text)
    
    # Remove horizontal rules (--- or ***)
    text = re.sub(r'^[-*]{3,}$', '', text, flags=re.MULTILINE)
    
    # Remove LaTeX math formatting (\( and \))
    text = re.sub(r'\\\(', '', text)
    text = re.sub(r'\\\)', '', text)
    
    # Remove code formatting (`text`)
    text = re.sub(r'`(.*?)`', r'\1', text)
    
    # Remove bullet points and numbered lists
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
    
    # Clean up extra whitespace
    text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)  # Remove excessive line breaks
    text = text.strip()
    
    return text






async def get_or_create_mathos_folder() -> str:
    """Get or create the MathOS folder in Google Drive and return its ID."""
    try:
        # Search for existing MathOS folder
        results = drive_service.files().list(
            q="name='MathOS Practice Sessions' and mimeType='application/vnd.google-apps.folder' and trashed=false",
            fields="files(id, name)"
        ).execute()
        
        folders = results.get('files', [])
        if folders:
            return folders[0]['id']
        
        # Create new folder if it doesn't exist
        folder_metadata = {
            'name': 'MathOS Practice Sessions',
            'mimeType': 'application/vnd.google-apps.folder'
        }
        folder = drive_service.files().create(body=folder_metadata, fields='id').execute()
        return folder.get('id')
        
    except Exception as e:
        logger.error(f"Error creating MathOS folder: {e}")
        return None

async def create_google_doc(title: str, content: str) -> str:
    """Create a Google Doc in the MathOS folder and return its shareable URL."""
    if not google_services_available:
        logger.error("Google services not available")
        return None
    
    try:
        logger.info(f"Creating Google Doc: {title}")
        
        # Get or create the MathOS folder
        folder_id = await get_or_create_mathos_folder()
        if not folder_id:
            logger.error("Could not create or find MathOS folder")
            return None
        
        logger.info(f"Using folder ID: {folder_id}")
        
        # Create a Google Doc using Drive API
        file_metadata = {
            'name': title,
            'parents': [folder_id],
            'mimeType': 'application/vnd.google-apps.document'
        }
        
        logger.info("Creating Google Doc...")
        doc = drive_service.files().create(body=file_metadata, fields='id').execute()
        doc_id = doc['id']
        logger.info(f"Google Doc created with ID: {doc_id}")
        
        # Now use Docs API to add content
        # Clean the content before adding to Google Doc
        logger.info("Cleaning text formatting...")
        cleaned_content = clean_text_formatting(content)
        
        logger.info("Adding content with Docs API...")
        requests = [
            {
                'insertText': {
                    'location': {'index': 1},
                    'text': cleaned_content
                }
            }
        ]
        docs_service.documents().batchUpdate(documentId=doc_id, body={'requests': requests}).execute()
        logger.info("Content added successfully")
        
        # Make the document publicly accessible
        logger.info("Setting public permissions...")
        permission = {
            'type': 'anyone',
            'role': 'reader'
        }
        drive_service.permissions().create(fileId=doc_id, body=permission).execute()
        logger.info("Permissions set successfully")
        
        # Return the document URL
        doc_url = f'https://docs.google.com/document/d/{doc_id}/edit'
        logger.info(f"Document URL: {doc_url}")
        return doc_url
        
    except Exception as e:
        logger.error(f"Google Docs creation error: {e}")
        logger.error(f"Error type: {type(e)}")
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    welcome_message = f"""
🧮 Welcome to MathOS, {user.first_name}!

I'm your personal math practice assistant. I can help you with:
• Generate math problems of different difficulty levels
• Guide you through step-by-step solutions
• Practice arithmetic, algebra, and more!

📅 Weekly Practice Schedule:
• Monday: Exponents & Logarithms
• Tuesday: Change of Base Formula & Growth/Decay Models
• Wednesday: Permutations & Combinations
• Thursday: Probability & Bayes' Theorem
• Friday: Binomial Theorem & Mixed Review

Use /help to see all available commands.

Let's start practicing math together! 🚀
    """
    await update.message.reply_text(welcome_message)

async def practice_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /practice is issued."""
    # Get current day of the week
    current_day = datetime.now().strftime("%A")
    # current_day = "Monday"
    
    # Map day names to file names
    day_files = {
        "Monday": "mon.txt",
        "Tuesday": "tues.txt", 
        "Wednesday": "wed.txt",
        "Thursday": "thurs.txt",
        "Friday": "fri.txt"
    }
    
    try:
        # Get the filename for the current day
        filename = day_files.get(current_day)
        
        if filename:
            # Read the prompt file
            file_path = f"prompts/{filename}"
            with open(file_path, 'r', encoding='utf-8') as file:
                prompt = file.read()
            
            # Send prompt to ChatGPT and get response
            await update.message.reply_text("🤖 Generating your personalized math practice session...")
            chatgpt_response = await get_chatgpt_response(prompt)
            
            # Store the worksheet content globally for grading
            global latest_worksheet_content
            latest_worksheet_content = chatgpt_response
            
            # Always create Google Doc for practice sessions
            current_date = datetime.now().strftime("%B %d, %Y")
            doc_title = f"MathOS Practice - {current_day}, {current_date}"
            doc_url = await create_google_doc(doc_title, chatgpt_response)
            
            if doc_url:
                await update.message.reply_text(
                    f"📄 Your {current_day} math practice session is ready!\n\n"
                    f"🔗 {doc_url}\n\n"
                    f"The document contains your complete practice worksheet."
                )
            else:
                # Fallback: send the response directly if Google Docs fails
                if len(chatgpt_response) > 4096:
                    truncated_response = chatgpt_response[:4000] + "\n\n... (Message truncated due to length)"
                    await update.message.reply_text(truncated_response)
                else:
                    await update.message.reply_text(chatgpt_response)
            
        else:
            # Default message for weekends
            practice_message = f"📅 Today is {current_day} - Take a  break!"
            await update.message.reply_text(practice_message)
        
    except FileNotFoundError:
        await update.message.reply_text(f"❌ Sorry, I couldn't find the practice file for {current_day}. Please try again later.")
    except Exception as e:
        logger.error(f"Practice command error: {e}")
        await update.message.reply_text(f"❌ An error occurred while loading your practice session. Please try again later.")






async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    help_text = """
📚 Available Commands:

/start - Welcome message and introduction
/help - Show this help message
/practice - Start a math practice session

🧮 MathOS Features:
• Generate personalized math practice worksheets
• Create Google Docs with your practice sessions
• Practice different math topics each day
• Get immediate feedback on your work

💡 How It Works:
• Use /practice to generate a new math worksheet
• Your worksheet will be created as a Google Doc
• Practice the problems and check your answers
• Get a new worksheet each day with different topics

Ready to practice some math? Use /practice to begin! 🎯
    """
    await update.message.reply_text(help_text)

def main() -> None:
    """Start the bot."""
    # Create the Application
    application = Application.builder().token(BOT_TOKEN).build()

    # Register command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("practice", practice_command))
    

    # Check if we're in production (Fly.io)
    is_production = os.getenv('PORT') is not None
    
    if is_production:
        logger.info("Starting bot in production mode (Fly.io)")
        # In production, use webhook mode for better performance
        # For now, we'll use polling but this can be enhanced with webhooks
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    else:
        logger.info("Starting bot in development mode")
        # Run the bot until the user presses Ctrl-C
        application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
