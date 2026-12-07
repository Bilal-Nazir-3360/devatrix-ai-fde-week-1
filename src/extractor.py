import time
from google import genai
from pydantic import ValidationError

from src.config import API_KEY, MODEL_ID, check_api_key
from src.schema import InquiryRecord

check_api_key()
client = genai.Client(api_key=API_KEY)


def simple_prompt(text):
    return (
        "Extract service, project_type, budget, currency, deadline and summary "
        "from this business message. Reply as JSON.\n\n" + text
    )


def guided_prompt(text):
    return (
        "You extract data from business inquiries.\n"
        "Rules:\n"
        "- service must be one of: web development, mobile app, AI automation, "
        "UI/UX design, other.\n"
        "- project_type: a short description (2 to 5 words) of what is being built, "
        "for example 'restaurant booking app'. Use null only if the message does not say.\n"
        "- budget is a number only, with no commas or symbols. 10k = 10000, 5 lakh = 500000.\n"
        "- currency must be PKR, USD or EUR, and only if the message says it.\n"
        "- If the message does not say the currency, use null. Do not guess.\n"
        "- If a value is not in the message, use null.\n"
        "- Never invent a budget.\n"
        "- deadline: copy the words from the message. If it says no rush or no deadline, use null.\n"
        "- summary: one short sentence.\n\n"
        "Message: " + text
    )


def clean_json(raw):
    # Models sometimes wrap JSON in ```json ... ``` so we remove that
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


def call_api(text, approach):
    if approach == "simple":
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=simple_prompt(text),
        )
    else:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=guided_prompt(text),
            config={
                "response_mime_type": "application/json",
                "response_schema": InquiryRecord,
            },
        )
    return response.text or ""


def extract(text, approach):
    """approach is 'simple' or 'guided'. Always returns a dict, never crashes."""

    # 1. Empty input
    if not text or not text.strip():
        return {"record": None, "error": "empty_input", "raw": "", "seconds": 0}

    # 2. Call the API, try up to 3 times if the provider has a temporary problem
    raw = None
    last_error = ""
    seconds = 0
    for attempt in range(3):
        start = time.time()
        try:
            raw = call_api(text, approach)
            seconds = round(time.time() - start, 2)
            break
        except Exception as e:
            last_error = type(e).__name__ + ": " + str(e)[:150]
            code = getattr(e, "code", None)
            # bad key or bad request will not fix itself, so do not retry
            if code in (400, 401, 403, 404) or attempt == 2:
                break
            time.sleep(5 * (attempt + 1))  # wait 5s, then 10s

    if raw is None:
        return {"record": None, "error": "provider_error: " + last_error,
                "raw": "", "seconds": 0}

    # 3. Check the answer with Pydantic
    try:
        record = InquiryRecord.model_validate_json(clean_json(raw))
    except ValidationError as e:
        reason = e.errors()[0]["type"]
        return {"record": None, "error": "invalid_output: " + reason,
                "raw": raw, "seconds": seconds}

    return {"record": record, "error": None, "raw": raw, "seconds": seconds}