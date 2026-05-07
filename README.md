# Car Tracking System - Setup Instructions

## OpenAI API Key Setup

To use the face authentication feature, you need to set up your OpenAI API key:

### Option 1: Environment Variable (Recommended)
1. Copy `.env.example` to `.env`
2. Edit `.env` and replace `your-openai-api-key-here` with your actual OpenAI API key
3. The system will automatically load the key from the environment

### Option 2: Direct in settings.py
1. Open `Cartracking/settings.py`
2. Find the line: `OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', 'your-openai-api-key-here')`
3. Replace `'your-openai-api-key-here'` with your actual API key

### Getting an OpenAI API Key
1. Go to https://platform.openai.com/api-keys
2. Sign up or log in to your OpenAI account
3. Click "Create new secret key"
4. Copy the key and paste it in your configuration

## Running the System

1. Install dependencies: `pip install -r requirements.txt`
2. Run migrations: `python manage.py migrate`
3. Start server: `python manage.py runserver`
4. Open http://127.0.0.1:8000 in your browser

## Face Authentication Features

- **Register User**: Click the User Management button, capture a face, and register a new user
- **Authenticate User**: Capture a face to authenticate against registered users
- Uses OpenAI GPT-4 Vision for face comparison with confidence scoring