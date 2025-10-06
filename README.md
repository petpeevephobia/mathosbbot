# MathOS Bot 🤖📚

A Telegram bot that generates personalized math practice sessions using OpenAI's GPT-4 and creates Google Docs for organized practice worksheets.

## Features

- **Daily Math Practice**: Different practice sessions for each weekday
- **AI-Powered Content**: Uses OpenAI GPT-4 to generate personalized math problems
- **Google Docs Integration**: Automatically creates and shares practice worksheets
- **Multiple Difficulty Levels**: Covers various math topics from basic arithmetic to advanced algebra
- **Step-by-Step Solutions**: Provides detailed solutions for all problems
- **📸 NEW: Image Grading**: Send photos of completed worksheets for automatic grading with AI-powered feedback
- **📸 Smart Multiple Images**: Intelligent detection of missing solutions with guided collection
- **🧠 Smart Detection**: Bot knows exactly how many solutions your worksheet has and tracks coverage

## Commands

- `/start` - Welcome message and introduction
- `/help` - Show available commands
- `/practice` - Generate a personalized math practice session
- `/process` - Process collected images immediately
- **📸 Send Photo(s)** - Send one or multiple photos of your completed worksheet for automatic grading

## Setup

### Prerequisites

- Python 3.8 or higher
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- OpenAI API Key
- Google API Credentials (optional, for Google Docs integration)
- **Tesseract OCR** (for image grading feature) - See installation instructions below

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/mathosbbot.git
   cd mathosbbot
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   - Copy `env.example` to `.env`
   - Fill in your API keys and tokens:
   ```env
   BOT_TOKEN=your_telegram_bot_token_here
   OPENAI_API_KEY=your_openai_api_key_here
   GOOGLE_CREDENTIALS_FILE=credentials.json
   ```

5. **Install Tesseract OCR (for image grading)**
   - **Windows**: Run `python install_tesseract.py` or see `TESSERACT_INSTALLATION.md`
   - **macOS**: `brew install tesseract`
   - **Linux**: `sudo apt-get install tesseract-ocr`

6. **Google API Setup (Optional)**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable Google Drive API and Google Docs API
   - Create credentials (OAuth 2.0 Client ID)
   - Download the credentials file as `credentials.json`
   - Place it in the project root

### Running the Bot

```bash
python main.py
```

## Project Structure

```
mathosbbot/
├── main.py                 # Main bot application
├── prompts/               # Daily practice prompts
│   ├── mon.txt           # Monday practice prompt
│   ├── tues.txt          # Tuesday practice prompt
│   ├── wed.txt           # Wednesday practice prompt
│   ├── thurs.txt         # Thursday practice prompt
│   └── fri.txt           # Friday practice prompt
├── requirements.txt       # Python dependencies
├── .gitignore            # Git ignore rules
├── env.example           # Environment variables template
└── README.md             # This file
```

## Configuration

### Daily Practice Prompts

The bot uses different prompts for each weekday located in the `prompts/` directory. You can customize these prompts to change the type of math practice for each day.

### Google Docs Integration

When Google API credentials are properly configured, the bot will:
- Create a "MathOS Practice Sessions" folder in your Google Drive
- Generate practice worksheets as Google Docs
- Make documents publicly accessible
- Share the document link with users

### Image Grading Feature

The bot now supports automatic grading of completed worksheets with both single and multiple image support:

#### **Single Image Mode:**
1. Generate a practice session with `/practice`
2. Complete the worksheet on paper
3. Take a photo of your answers (make sure answers are numbered: 1., 2., etc.)
4. Send the photo to the bot
5. Receive detailed grading results

#### **Smart Multiple Images Mode:**
1. Generate a practice session with `/practice`
2. Complete the worksheet on paper (may span multiple pages)
3. Take photos of your answers (one photo per page/section)
4. Send the first photo - the bot analyzes what solutions you have
5. The bot intelligently determines if it needs more images:
   - **Complete**: If all solutions found → Process immediately!
   - **Partial**: If missing solutions → Bot asks for more images
   - **Smart Tracking**: Bot tells you exactly which solutions are missing
6. Send additional photos as needed (up to 10 total)
7. Bot automatically processes when all solutions are found or after 10 seconds
8. Use `/process` to manually trigger processing if needed

#### **Grading Results Include:**
- Question-by-question feedback
- Total score and percentage
- Letter grade (A, B, C, D, F)
- Encouraging messages based on performance

**Requirements for Image Grading:**
- Clear, well-lit photos
- Numbered answers (1., 2., 3., etc.)
- Readable handwriting
- Tesseract OCR installed on the system
- Each image collection session lasts 5 minutes

## API Keys Required

1. **Telegram Bot Token**: Get from [@BotFather](https://t.me/botfather)
2. **OpenAI API Key**: Get from [OpenAI Platform](https://platform.openai.com/api-keys)
3. **Google API Credentials**: Optional, for Google Docs integration

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

If you encounter any issues or have questions, please open an issue on GitHub.

## Acknowledgments

- OpenAI for the GPT-4 API
- Google for the Drive and Docs APIs
- python-telegram-bot library for Telegram integration
