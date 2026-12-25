import os
from pathlib import Path
from dotenv import load_dotenv

# Find the project root folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env")

# Read Gemini API key
api_key = os.getenv("GEMINI_API_KEY")

# Check configuration without exposing the key
if api_key and api_key.strip():
    print("SUCCESS: Gemini API key loaded successfully!")
else:
    print("ERROR: Gemini API key not found!")
