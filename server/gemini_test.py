import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Step 1: Locate the project root
BASE_DIR = Path(__file__).resolve().parent.parent

# Step 2: Load environment variables
load_dotenv(BASE_DIR / ".env")

# Step 3: Read the Gemini API key
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key is missing!")

# Step 4: Create the Gemini client
client = genai.Client(api_key=api_key)
print("Welcome to MySmartAIWorkspace!")
print("Type 'exit' to quit.\n")

while True:
    user_question = input("You: ").strip()

    if user_question.lower() == "exit":
        print("Goodbye!")
        break

    if not user_question:
        print("Please enter a question.")
        continue

    try:
        interaction = client.interactions.create(
            model="gemini-3.5-flash-lite",
            input=user_question,
            max_output_tokens=200
        )

        print("\nGemini:", interaction.output_text, "\n")

    except Exception as error:
        print("Gemini request failed. Please try again.")
        print("Error:", error)