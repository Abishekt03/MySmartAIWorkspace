import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

question = "Suggest a creative name for an AI application."

for temperature in [0.0, 0.5, 1.0]:

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=question,
        config=types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=300
        )
    )

    print(f"\nTemperature: {temperature}")
    print(response.text)