# MathOS Bot 🤖📚

A Telegram bot that generates personalized math practice sessions using OpenAI's GPT-4 and creates Google Docs for organized practice worksheets.

## Features

- **Daily Math Practice**: Different practice sessions for each weekday
- **AI-Powered Content**: Uses OpenAI GPT-4 to generate personalized math problems
- **Google Docs Integration**: Automatically creates and shares practice worksheets
- **Multiple Difficulty Levels**: Covers various math topics from basic arithmetic to advanced algebra
- **Step-by-Step Solutions**: Provides detailed solutions for all problems
- **Answer Checking**: Verify your answers and get detailed explanations for incorrect responses

## Commands

- `/start` - Welcome message and introduction
- `/help` - Show available commands
- `/practice` - Generate a personalized math practice session
- `/auth <code_or_url>` - Submit Google authorization (code or redirect URL)
- `/check <question_number> <your_answer>` - Check your answer and get feedback

## Setup

### Prerequisites

- Python 3.8 or higher
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- OpenAI API Key
- Google API Credentials (optional, for Google Docs integration)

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

5. **Google API Setup (Optional)**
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

### Answer Checking Feature

The bot supports checking your answers against the generated solutions:

1. Generate a practice session with `/practice`
2. Complete the worksheet
3. Use `/check <question_number> <your_answer>` to verify your answers
4. Get detailed feedback and explanations for incorrect answers

**Example:** `/check 1 42`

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
