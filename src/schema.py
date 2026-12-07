from pydantic import BaseModel


class InquiryRecord(BaseModel):
    service: str | None = None       # e.g. "web development", "mobile app"
    project_type: str | None = None  # e.g. "restaurant ordering app"
    budget: float | None = None      # a number, or None if not stated
    currency: str | None = None      # "PKR", "USD", "EUR", or None
    deadline: str | None = None      # e.g. "end of March", "6 weeks"
    summary: str | None = None       # one short sentence