import hashlib
import logging
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.booking import InterviewBooking
from app.schemas.booking import BookingConfirmation, BookingDetails
from app.services.errors import BackendUnavailable

logger = logging.getLogger(__name__)
_FIELD_NAMES = ("name", "email", "date", "time")


class BookingService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _validate_fields(details: dict[str, str]) -> tuple[BookingDetails | None, dict[str, str]]:
        errors: dict[str, str] = {}
        for field in _FIELD_NAMES:
            if not details.get(field):
                errors[field] = "required"
        if errors:
            return None, errors

        try:
            return BookingDetails.model_validate(details), {}
        except ValidationError as exc:
            for item in exc.errors():
                field = str(item["loc"][0])
                errors[field] = str(item["msg"])
            return None, errors

    def create_or_get(
        self,
        session_id: str,
        raw_details: dict[str, str],
    ) -> BookingConfirmation:
        details, errors = self._validate_fields(raw_details)
        if details is None:
            raise ValueError(f"Booking details are not ready: {errors}")

        fingerprint_source = "|".join(
            (details.name.casefold(), str(details.email).casefold(), details.date, details.time)
        )
        fingerprint = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()
        existing = self.db.scalar(
            select(InterviewBooking).where(
                InterviewBooking.session_id == session_id,
                InterviewBooking.request_fingerprint == fingerprint,
            )
        )
        if existing is not None:
            return self._to_confirmation(existing)

        record = InterviewBooking(
            booking_id=str(uuid4()),
            session_id=session_id,
            request_fingerprint=fingerprint,
            name=details.name,
            email=str(details.email),
            interview_date=details.date,
            interview_time=details.time,
        )
        try:
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
        except IntegrityError:
            self.db.rollback()
            existing = self.db.scalar(
                select(InterviewBooking).where(
                    InterviewBooking.session_id == session_id,
                    InterviewBooking.request_fingerprint == fingerprint,
                )
            )
            if existing is None:
                raise
            record = existing
        except Exception as exc:
            self.db.rollback()
            logger.exception("Could not save interview booking.")
            raise BackendUnavailable(f"Could not save interview booking: {exc}") from exc
        return self._to_confirmation(record)

    @staticmethod
    def _to_confirmation(record: InterviewBooking) -> BookingConfirmation:
        return BookingConfirmation(
            booking_id=record.booking_id,
            name=record.name,
            email=record.email,
            date=record.interview_date,
            time=record.interview_time,
            status="confirmed",
        )
