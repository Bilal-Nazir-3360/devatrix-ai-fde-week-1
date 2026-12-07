import os
from dotenv import load_dotenv
from google import genai

load_dotenv(encoding="utf-8-sig")   # reads .env into environment variables

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

response = client.models.generate_content(
    model=os.environ.get("MODEL_ID"),
    contents="why i love programming?"
)

print(response.text)