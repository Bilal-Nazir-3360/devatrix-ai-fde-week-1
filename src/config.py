import os
from dotenv import load_dotenv

load_dotenv(encoding="utf-8-sig")

API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL_ID = os.environ.get("MODEL_ID") or "gemini-3.5-flash-lite"


def check_api_key():
    if not API_KEY or API_KEY == "your_key_here":
        raise SystemExit("API key is missing. Add your real key to .env")