import logging
import os
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

logger.info("Application starting up...")

try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    logger.info("Google API imports successful")
except ImportError as e:
    logger.error(f"Failed to import Google API modules: {e}")
    raise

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

# Global variable to store the latest worksheet content
latest_worksheet_content = None

# Google Drive API setup - Using Service Account for production
GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
GOOGLE_SCOPES = ['https://www.googleapis.com/auth/drive.file', 'https://www.googleapis.com/auth/documents']

logger.info("About to initialize Google services...")
logger.info(f"GOOGLE_CREDENTIALS_FILE: {GOOGLE_CREDENTIALS_FILE}")

# Initialize Google services with Service Account (production-ready)
logger.info("Starting Google services initialization...")
try:
    # Check if we're in production (Fly.io sets PORT env var)
    is_production = os.getenv('PORT') is not None
    logger.info(f"Production mode: {is_production}, PORT env var: {os.getenv('PORT')}")
    logger.info(f"All environment variables: {dict(os.environ)}")
    
    # Use OAuth2 for both development and production (creates files in personal Drive)
    if is_production:
        # In production, use OAuth2 with stored token
        logger.info("Production mode - using OAuth2 with stored token")
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        import pickle
        
        creds = None
        google_services_available = False
        # Try to load stored token
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                creds = pickle.load(token)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    logger.info("Refreshing expired OAuth2 token...")
                    creds.refresh(Request())
                    # Save the refreshed token
                    with open('token.pickle', 'wb') as token:
                        pickle.dump(creds, token)
                    logger.info("OAuth2 token refreshed successfully")
                    google_services_available = True
                except Exception as e:
                    logger.error(f"Failed to refresh OAuth2 token: {e}")
                    google_services_available = False
            else:
                logger.warning("No valid OAuth2 token found in production")
                google_services_available = False
        
        # Build services if credentials are valid
        if google_services_available and creds and creds.valid:
            drive_service = build('drive', 'v3', credentials=creds)
            docs_service = build('docs', 'v1', credentials=creds)
            logger.info("Google services initialized with OAuth2 (production)")
    else:
        # In development, use OAuth2 flow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        import pickle
        import json
        
        creds = None
        google_services_available = False
        # The file token.pickle stores the user's access and refresh tokens.
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                creds = pickle.load(token)
        
        # If there are no (valid) credentials available, let the user log in.
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired token...")
                creds.refresh(Request())
                google_services_available = True
            else:
                logger.info("No valid token found, starting OAuth2 flow...")
                # Load OAuth2 credentials from environment variable
                google_creds_json = os.getenv('GOOGLE_CREDENTIALS_FILE')
                if google_creds_json:
                    try:
                        logger.info("Loading OAuth2 credentials from environment...")
                        client_config = json.loads(google_creds_json)
                        flow = InstalledAppFlow.from_client_config(
                            client_config, GOOGLE_SCOPES)
                        logger.info("Starting OAuth2 flow...")
                        # Use local server with proper redirect URI
                        try:
                            creds = flow.run_local_server(port=8080, open_browser=True)
                            logger.info("OAuth2 flow completed successfully")
                            google_services_available = True
                        except Exception as e:
                            logger.warning(f"Auto-open browser failed: {e}")
                            print("\n" + "="*50)
                            print("BROWSER AUTO-OPEN FAILED")
                            print("="*50)
                            print("Please manually open this URL in your browser:")
                            print(flow.authorization_url()[0])
                            print("="*50)
                            creds = flow.run_local_server(port=8080, open_browser=False)
                            logger.info("OAuth2 flow completed successfully (manual)")
                            google_services_available = True
                    except Exception as e:
                        logger.error(f"Failed to load OAuth2 credentials: {e}")
                        google_services_available = False
                else:
                    logger.error("No OAuth2 credentials found")
                    google_services_available = False
            
            # Save the credentials for the next run
            if google_services_available and creds:
                logger.info("Saving token to token.pickle...")
                with open('token.pickle', 'wb') as token:
                    pickle.dump(creds, token)
                logger.info("Token saved successfully")
        
        if google_services_available:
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

def parse_worksheet_solutions(worksheet_content: str) -> dict:
    """Parse worksheet content to extract solutions by question number."""
    import re
    
    solutions = {}
    
    # Try to find solutions in the format "Solution 1:", "Solution 2:", etc.
    solution_pattern = r'Solution\s+(\d+):?\s*(.*?)(?=Solution\s+\d+:|$)'
    matches = re.finditer(solution_pattern, worksheet_content, re.DOTALL | re.IGNORECASE)
    
    for match in matches:
        question_num = int(match.group(1))
        solution_text = match.group(2).strip()
        solutions[question_num] = solution_text
    
    return solutions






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

⚠️ Note: You'll need to authenticate with Google when you first use /practice to create worksheets in your Google Drive.

Use /help to see all available commands.

Let's start practicing math together! 🚀
    """
    await update.message.reply_text(welcome_message)

async def practice_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /practice is issued."""
    global drive_service, docs_service, google_services_available
    
    # Check and refresh Google authentication if needed
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        import pickle
        import json
        
        creds = None
        auth_required = True
        just_authenticated = False
        
        # Try to load existing token
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                creds = pickle.load(token)
        
        # Check if credentials are valid or can be refreshed
        if creds:
            if creds.valid:
                # Token is still valid, no authentication needed
                logger.info("OAuth2 token is valid, no refresh needed")
                auth_required = False
            elif creds.expired and creds.refresh_token:
                # Token is expired but can be refreshed
                try:
                    await update.message.reply_text("🔐 Refreshing Google authentication...")
                    logger.info("Refreshing OAuth2 token for /practice command...")
                    creds.refresh(Request())
                    
                    # Save the refreshed token
                    with open('token.pickle', 'wb') as token:
                        pickle.dump(creds, token)
                    
                    logger.info("Token refreshed successfully")
                    auth_required = False
                    just_authenticated = True
                    
                except Exception as e:
                    logger.warning(f"Token refresh failed: {e}, requiring new authentication")
                    auth_required = True
            else:
                # Token exists but is invalid and can't be refreshed
                logger.warning("Token is invalid and cannot be refreshed")
                auth_required = True
        
        # If authentication is required, generate OAuth URL
        if auth_required:
            await update.message.reply_text(
                "🔑 Google authentication required!\n\n"
                "Please authenticate with Google to create your practice worksheet. Generating authentication link...\n"
            )
            
            # Check if we're in production or development
            is_production = os.getenv('PORT') is not None
            
            if is_production:
                # In production, we need manual OAuth flow with OOB (out-of-band)
                google_creds_json = os.getenv('GOOGLE_CREDENTIALS_FILE')
                if not google_creds_json:
                    await update.message.reply_text(
                        "❌ Google credentials not configured. Please contact the administrator."
                    )
                    return
                
                try:
                    client_config = json.loads(google_creds_json)
                    
                    # Check what redirect URIs are available in the client config
                    available_redirects = []
                    if 'installed' in client_config:
                        available_redirects = client_config['installed'].get('redirect_uris', [])
                        logger.info(f"Available redirect URIs (installed): {available_redirects}")
                    elif 'web' in client_config:
                        available_redirects = client_config['web'].get('redirect_uris', [])
                        logger.info(f"Available redirect URIs (web): {available_redirects}")
                    
                    # Try to use the first available redirect URI from the config
                    # Common redirect URIs for installed apps:
                    # - http://localhost:8080/ (for local development)
                    # - urn:ietf:wg:oauth:2.0:oob (deprecated OOB)
                    # - http://localhost (another common option)
                    
                    if not available_redirects:
                        logger.error("No redirect URIs found in client config")
                        await update.message.reply_text(
                            "❌ OAuth client configuration error.\n\n"
                            "Please ensure your Google OAuth client has redirect URIs configured.\n"
                            "For 'Desktop app' type, use: http://localhost"
                        )
                        return
                    
                    # Use the first redirect URI from the config
                    redirect_uri = available_redirects[0]
                    logger.info(f"Using redirect URI: {redirect_uri}")
                    
                    flow = InstalledAppFlow.from_client_config(
                        client_config, GOOGLE_SCOPES)
                    
                    # Set the redirect URI from the config
                    flow.redirect_uri = redirect_uri
                    logger.info(f"Flow redirect_uri after setting: {flow.redirect_uri}")
                    
                    # Generate authorization URL
                    auth_url, _ = flow.authorization_url(prompt='consent')
                    
                    # Log the full auth URL to see what redirect_uri is actually being sent
                    logger.info(f"Generated auth URL: {auth_url}")
                    
                    # Extract and log the redirect_uri from the auth URL
                    from urllib.parse import urlparse, parse_qs
                    parsed = urlparse(auth_url)
                    params = parse_qs(parsed.query)
                    actual_redirect = params.get('redirect_uri', ['NOT FOUND'])[0]
                    logger.info(f"Actual redirect_uri in URL: {actual_redirect}")
                    
                    # Send diagnostic info to user
                    await update.message.reply_text(
                        f"🔍 Debug Info:\n"
                        f"• Client type: {'installed' if 'installed' in client_config else 'web'}\n"
                        f"• Available redirects: {available_redirects}\n"
                        f"• Using redirect: {redirect_uri}\n"
                        f"• Actual in URL: {actual_redirect}"
                    )
                    
                    # Provide different instructions based on redirect URI type
                    if 'localhost' in redirect_uri:
                        await update.message.reply_text(
                            f"🔗 Please click this link to authenticate:\n\n{auth_url}\n\n"
                            f"⚠️ The page will try to redirect to localhost (which won't work in production).\n"
                            f"After you see the redirect error, copy the ENTIRE URL from your browser's address bar.\n"
                            f"Then send it to the bot using:\n"
                            f"/auth <full_url>\n\n"
                            f"The URL will look like: http://localhost/?code=4/0AbCdEf123...\n"
                            f"Send the entire URL including the code parameter."
                        )
                    else:
                        await update.message.reply_text(
                            f"🔗 Please click this link to authenticate:\n\n{auth_url}\n\n"
                            f"⚠️ After authenticating, Google will show you an authorization code.\n"
                            f"Copy that code and send it to the bot using:\n"
                            f"/auth <code>\n\n"
                            f"Example: /auth 4/0AbCdEf123..."
                        )
                    
                    # Store the flow temporarily for this user
                    # Use both in-memory and file-based storage for reliability
                    if not hasattr(context.bot_data, 'pending_auth_flows'):
                        context.bot_data['pending_auth_flows'] = {}
                    context.bot_data['pending_auth_flows'][update.effective_user.id] = flow
                    
                    # Also save flow data to file for persistence across restarts
                    # Can't pickle the flow object itself, so save the client config
                    import pickle
                    import json as json_lib
                    pending_flows_file = f'pending_auth_{update.effective_user.id}.pickle'
                    try:
                        with open(pending_flows_file, 'wb') as f:
                            pickle.dump({
                                'client_config': client_config,
                                'redirect_uri': redirect_uri,
                                'scopes': GOOGLE_SCOPES,
                                'user_id': update.effective_user.id,
                                'timestamp': datetime.now().isoformat()
                            }, f)
                        logger.info(f"Saved pending auth flow data to {pending_flows_file}")
                    except Exception as e:
                        logger.error(f"Failed to save pending auth flow: {e}")
                        # Continue anyway, in-memory storage might work
                    
                    return
                    
                except Exception as e:
                    logger.error(f"Failed to generate OAuth URL: {e}")
                    await update.message.reply_text(
                        "❌ Failed to generate authentication link. Please try again later."
                    )
                    return
            else:
                # In development, use local server flow
                google_creds_json = os.getenv('GOOGLE_CREDENTIALS_FILE')
                if not google_creds_json:
                    await update.message.reply_text(
                        "❌ Google credentials not configured. Please check your .env file."
                    )
                    return
                
                try:
                    client_config = json.loads(google_creds_json)
                    flow = InstalledAppFlow.from_client_config(
                        client_config, GOOGLE_SCOPES)
                    
                    try:
                        creds = flow.run_local_server(port=8080, open_browser=True)
                    except Exception as e:
                        logger.warning(f"Auto-open browser failed: {e}")
                        creds = flow.run_local_server(port=8080, open_browser=False)
                    
                    # Save the credentials
                    with open('token.pickle', 'wb') as token:
                        pickle.dump(creds, token)
                    
                    logger.info("OAuth2 authentication completed")
                    just_authenticated = True
                    
                except Exception as e:
                    logger.error(f"OAuth flow failed: {e}")
                    await update.message.reply_text(
                        "❌ Authentication failed. Please try again."
                    )
                    return
        
        # Rebuild Google services with credentials
        if creds and creds.valid:
            drive_service = build('drive', 'v3', credentials=creds)
            docs_service = build('docs', 'v1', credentials=creds)
            google_services_available = True
            logger.info("Google services initialized successfully")
            
            # Only show success message if authentication/refresh just happened
            if just_authenticated:
                await update.message.reply_text("✅ Authentication successful!")
        else:
            await update.message.reply_text(
                "❌ Authentication failed. Please try /practice again to re-authenticate."
            )
            return
            
    except Exception as e:
        logger.error(f"Authentication error in /practice: {e}")
        await update.message.reply_text(
            "❌ An error occurred during authentication. Please try again."
        )
        return
    
    # Now proceed with generating the practice worksheet
    # Get current day of the week
    current_day = datetime.now().strftime("%A")
    logger.info(f"Practice command called on: {current_day}")
    # current_day = "Monday"  # Testing mode - force Monday
    
    # Map day names to file names
    day_files = {
        "Monday": "mon.txt",
        "Tuesday": "tues.txt", 
        "Wednesday": "wed.txt",
        "Thursday": "thurs.txt",
        "Friday": "fri.txt"
    }
    
    logger.info(f"Available days: {list(day_files.keys())}")
    logger.info(f"current day in day_files: {current_day in day_files}")
    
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
            logger.info(f"Weekend detected: {current_day}")
            practice_message = f"🏖️ Today is {current_day} - It's a weekend, take a break!"
            await update.message.reply_text(practice_message)
        
    except FileNotFoundError:
        await update.message.reply_text(f"❌ Sorry, I couldn't find the practice file for {current_day}. Please try again later.")
    except Exception as e:
        logger.error(f"Practice command error: {e}")
        await update.message.reply_text(f"❌ An error occurred while loading your practice session. Please try again later.")






async def check_answer_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Check if the user's answer matches the solution and provide explanation if wrong."""
    global latest_worksheet_content
    
    # Check if there's a worksheet available
    if not latest_worksheet_content:
        await update.message.reply_text(
            "❌ No worksheet found. Please generate a worksheet first using /practice"
        )
        return
    
    # Check if the user provided the required arguments
    if not context.args or len(context.args) < 2:
        await update.message.reply_text(
            "❌ Please provide the question number and your answer.\n\n"
            "Usage: /check <question_number> <your_answer>\n"
            "Example: /check 1 42"
        )
        return
    
    try:
        # Parse the question number
        question_num = int(context.args[0])
        
        # Get the user's answer (join all remaining args in case the answer has spaces)
        user_answer = ' '.join(context.args[1:])
        
        # Parse the worksheet to get solutions
        solutions = parse_worksheet_solutions(latest_worksheet_content)
        
        # Check if the question number exists
        if question_num not in solutions:
            await update.message.reply_text(
                f"❌ Question {question_num} not found in the current worksheet. "
                f"Available questions: {', '.join(map(str, sorted(solutions.keys())))}"
            )
            return
        
        # Get the correct solution
        correct_solution = solutions[question_num]
        
        # Clean text formatting from the solution
        cleaned_solution = clean_text_formatting(correct_solution)
        
        # Check if the user's answer matches the solution
        # Simple comparison - could be enhanced with more sophisticated matching
        user_answer_normalized = user_answer.strip().lower()
        solution_normalized = correct_solution.strip().lower()
        
        # Check if user's answer appears in the solution
        if user_answer_normalized in solution_normalized:
            await update.message.reply_text(
                f"✅ Correct! Great job!\n\n"
                f"Your answer: {user_answer}\n"
                f"Solution: {cleaned_solution}"
            )
        else:
            # User's answer is incorrect - ask ChatGPT to explain why
            await update.message.reply_text("🤔 Checking your answer...")
            
            explanation_prompt = f"""
The student answered a math problem incorrectly. Please explain why their answer is wrong and guide them to the correct solution.

Question Number: {question_num}
Student's Answer: {user_answer}
Correct Solution: {correct_solution}

Please provide a clear, encouraging explanation that:
1. Explains what the student did wrong
2. Shows the correct approach step-by-step
3. Helps them understand the concept better

Keep your explanation concise and student-friendly.
"""
            
            explanation = await get_chatgpt_response(explanation_prompt)
            
            # Clean text formatting from the explanation
            cleaned_explanation = clean_text_formatting(explanation)
            
            await update.message.reply_text(
                f"❌ Not quite right.\n\n"
                f"Your answer: {user_answer}\n\n"
                f"{cleaned_explanation}"
            )
            
    except ValueError:
        await update.message.reply_text(
            "❌ Invalid question number. Please provide a valid number.\n\n"
            "Usage: /check <question_number> <your_answer>"
        )
    except Exception as e:
        logger.error(f"Check answer error: {e}")
        await update.message.reply_text(
            "❌ An error occurred while checking your answer. Please try again."
        )

async def auth_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle Google OAuth authorization code from user."""
    global drive_service, docs_service, google_services_available
    
    # Check if user has a pending auth flow
    if not hasattr(context.bot_data, 'pending_auth_flows'):
        context.bot_data['pending_auth_flows'] = {}
    
    user_id = update.effective_user.id
    flow = None
    
    # Try to get flow from memory first
    if user_id in context.bot_data['pending_auth_flows']:
        flow = context.bot_data['pending_auth_flows'][user_id]
        logger.info(f"Found pending auth flow in memory for user {user_id}")
    else:
        # Try to load from file and recreate the flow
        import pickle
        from google_auth_oauthlib.flow import InstalledAppFlow
        
        pending_flows_file = f'pending_auth_{user_id}.pickle'
        if os.path.exists(pending_flows_file):
            try:
                with open(pending_flows_file, 'rb') as f:
                    flow_data = pickle.load(f)
                
                # Recreate the flow from saved data
                flow = InstalledAppFlow.from_client_config(
                    flow_data['client_config'], 
                    flow_data['scopes']
                )
                flow.redirect_uri = flow_data['redirect_uri']
                
                logger.info(f"Recreated auth flow from file for user {user_id}")
            except Exception as e:
                logger.error(f"Failed to recreate auth flow from file: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
        
    if not flow:
        await update.message.reply_text(
            "❌ No pending authentication found.\n\n"
            "Please start by running /practice first to initiate authentication."
        )
        return
    
    # Check if authorization code was provided
    if not context.args or len(context.args) < 1:
        await update.message.reply_text(
            "❌ Please provide the authorization code or URL.\n\n"
            "Usage: /auth <authorization_code>\n"
            "Or: /auth <full_redirect_url>\n\n"
            "Examples:\n"
            "• /auth 4/0AbCdEf123...\n"
            "• /auth http://localhost/?code=4/0AbCdEf123..."
        )
        return
    
    # Get the authorization code or URL
    auth_input = ' '.join(context.args)
    
    try:
        await update.message.reply_text("🔄 Processing authorization code...")
        
        # flow is already loaded from memory or file above
        
        # Check if input is a full URL or just a code
        if auth_input.startswith('http://') or auth_input.startswith('https://'):
            # It's a full URL, extract the code from it
            from urllib.parse import urlparse, parse_qs
            parsed_url = urlparse(auth_input)
            query_params = parse_qs(parsed_url.query)
            
            if 'code' not in query_params:
                await update.message.reply_text(
                    "❌ No authorization code found in the URL.\n\n"
                    "Make sure to copy the entire URL with the code parameter."
                )
                return
            
            auth_code = query_params['code'][0]
            logger.info(f"Extracted code from URL for user {user_id}")
        else:
            # It's just the code
            auth_code = auth_input
        
        # Exchange authorization code for credentials
        flow.fetch_token(code=auth_code)
        creds = flow.credentials
        
        # Save the credentials
        import pickle
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
        
        # Rebuild Google services
        from googleapiclient.discovery import build
        drive_service = build('drive', 'v3', credentials=creds)
        docs_service = build('docs', 'v1', credentials=creds)
        google_services_available = True
        
        # Clean up the pending flow from memory
        if user_id in context.bot_data.get('pending_auth_flows', {}):
            del context.bot_data['pending_auth_flows'][user_id]
        
        # Clean up the pending flow file
        pending_flows_file = f'pending_auth_{user_id}.pickle'
        if os.path.exists(pending_flows_file):
            try:
                os.remove(pending_flows_file)
                logger.info(f"Removed pending auth file: {pending_flows_file}")
            except Exception as e:
                logger.warning(f"Failed to remove pending auth file: {e}")
        
        logger.info(f"OAuth2 authentication completed for user {user_id}")
        
        await update.message.reply_text(
            "✅ Authentication successful!\n\n"
            "You can now use /practice to generate your math worksheet."
        )
        
    except Exception as e:
        logger.error(f"Auth command error: {e}")
        await update.message.reply_text(
            "❌ Failed to process authorization code.\n\n"
            "Please make sure you copied the entire code correctly.\n"
            "If the problem persists, try running /practice again to get a new authentication link."
        )
        # Clean up the failed flow from memory
        if user_id in context.bot_data.get('pending_auth_flows', {}):
            del context.bot_data['pending_auth_flows'][user_id]
        
        # Clean up the failed flow file
        pending_flows_file = f'pending_auth_{user_id}.pickle'
        if os.path.exists(pending_flows_file):
            try:
                os.remove(pending_flows_file)
                logger.info(f"Removed failed pending auth file: {pending_flows_file}")
            except Exception as e:
                logger.warning(f"Failed to remove pending auth file: {e}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /help is issued."""
    help_text = """
v1.2.5
📚 Available Commands:

/start - Welcome message and introduction
/help - Show this help message
/practice - Start a math practice session (requires Google authentication)
/auth <code_or_url> - Submit Google authorization (code or redirect URL)
/check <question_number> <your_answer> - Check your answer and get feedback

💡 How It Works:
• Use /practice to generate a new math worksheet
• If prompted, authenticate with Google by clicking the link and entering the code
• Your worksheet will be created as a Google Doc
• Practice the problems and use /check to verify your answers
• Get detailed explanations if your answer is incorrect
• Get a new worksheet each day with different topics

Example: /check 1 42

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
    application.add_handler(CommandHandler("auth", auth_command))
    application.add_handler(CommandHandler("check", check_answer_command))
    
    # Token refresh is now handled on-demand via /practice command
    logger.info("Token refresh will be triggered on-demand via /practice command")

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
