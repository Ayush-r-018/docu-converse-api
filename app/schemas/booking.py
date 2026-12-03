from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class BookingExtraction(BaseModel):
    """Structured output requested from Gemini for booking-intent detection."""

    is_booking: bool
    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    date: str | None = Field(default=None, max_length=40)
    time: str | None = Field(default=None, max_length=40)


class BookingDetails(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=120)]
    email: EmailStr
    date: str
    time: str

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Date must use YYYY-MM-DD format.") from exc
        if parsed < date.today():
            raise ValueError("Interview date cannot be in the past.")
        return parsed.isoformat()

    @field_validator("time")
    @classmethod
    def normalize_time(cls, value: str) -> str:
        for pattern in ("%I:%M %p", "%I %p", "%H:%M", "%H:%M:%S"):
            try:
                return datetime.strptime(value.strip().upper(), pattern).strftime("%H:%M")
            except ValueError:
                continue
        raise ValueError("Time must look like '11 AM', '11:30 AM', or '14:30'.")

    model_config = ConfigDict(str_strip_whitespace=True)


class BookingConfirmation(BaseModel):
    booking_id: str
    name: str
    email: EmailStr
    date: str
    time: str
    status: str
