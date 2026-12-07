import os
import json
from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel, ValidationError

load_dotenv(encoding="utf-8-sig")
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
MODEL_ID = os.environ.get("MODEL_ID")


class InquiryRecord(BaseModel):
    service: str | None = None
    project_type: str | None = None
    budget: float | None = None
    currency: str | None = None
    deadline: str | None = None
    summary: str | None = None


messages = [
    "We need a mobile app for our restaurant, budget around 800000 PKR, launch by end of March.",
    "Looking for someone to redesign our website. Not sure about price yet.",
    "We want an AI chatbot for customer support. Budget is 5,000 USD, needed in 6 weeks.",
]

for msg in messages:
    print("\nMESSAGE:", msg)
    try:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=(
                "Extract service, project_type, budget (number only), currency, "
                "deadline and summary from this inquiry. Use null if not stated. "
                "Never invent a budget.\n\nInquiry: " + msg
            ),
            config={
                "response_mime_type": "application/json",
                "response_schema": InquiryRecord,
            },
        )
        record = InquiryRecord.model_validate_json(response.text)
        print(json.dumps(record.model_dump(), indent=2))
    except ValidationError as e:
        print("Validation failed:", e)
    except Exception as e:
        print("API error:", type(e).__name__, e)

print("\n--- SIMULATED INVALID RESPONSES ---")
bad_responses = {
    "broken JSON": '{"service": "web design", "budget": ',
    "wrong type": '{"service": "app", "budget": "ten thousand"}',
    "not JSON": "Sorry, I cannot help with that.",
    "empty": "",
}

for label, raw in bad_responses.items():
    try:
        InquiryRecord.model_validate_json(raw)
        print(f"[{label}] unexpectedly passed")
    except ValidationError as e:
        print(f"[{label}] caught: {e.errors()[0]['type']}")