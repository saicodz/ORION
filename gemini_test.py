
import os
from dotenv import load_dotenv
from google import genai

# Load API key from .env
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found in .env file.")
else:
    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Hello! Introduce yourself in one sentence."
        )

        print("\nGemini response:")
        print(response.text)

        client.close()

    except Exception as e:
        print("\nGemini connection failed:")
        print(e)
