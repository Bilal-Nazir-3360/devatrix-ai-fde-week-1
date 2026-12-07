import pytest
from pydantic import ValidationError
from src.schema import InquiryRecord


def test_missing_fields_are_none():
    record = InquiryRecord.model_validate_json('{"service": "mobile app"}')
    assert record.budget is None


def test_budget_must_be_a_number():
    with pytest.raises(ValidationError):
        InquiryRecord.model_validate_json('{"budget": "ten thousand"}')


def test_bad_json_is_rejected():
    with pytest.raises(ValidationError):
        InquiryRecord.model_validate_json('{"service": ')