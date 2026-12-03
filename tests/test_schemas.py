from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from app.schemas.booking import BookingDetails
from app.schemas.chat import ChatRequest


def future_date() -> str:
    return (date.today() + timedelta(days=1)).isoformat()


def test_booking_normalizes_time_and_email() -> None:
    details = BookingDetails(
        name=" Alex ",
        email="alex@example.com",
        date=future_date(),
        time="11 AM",
    )
    assert details.name == "Alex"
    assert details.time == "11:00"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "not-an-email"),
        ("date", "yesterday"),
        ("time", "afternoon"),
    ],
)
def test_booking_rejects_invalid_fields(field: str, value: str) -> None:
    values = {
        "name": "Alex",
        "email": "alex@example.com",
        "date": future_date(),
        "time": "11 AM",
    }
    values[field] = value
    with pytest.raises(ValidationError):
        BookingDetails(**values)


def test_booking_rejects_past_date() -> None:
    with pytest.raises(ValidationError, match="past"):
        BookingDetails(
            name="Alex",
            email="alex@example.com",
            date=(date.today() - timedelta(days=1)).isoformat(),
            time="11 AM",
        )


def test_chat_request_validates_required_text() -> None:
    with pytest.raises(ValidationError):
        ChatRequest(session_id="", message="")
