from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.redis import RedisStore
from app.schemas.booking import BookingConfirmation, BookingExtraction
from app.services.booking_service import BookingService
from app.services.gemini_service import detect_booking
from app.services.rag_service import RagService


class ChatService:
    def __init__(
        self,
        db: Session,
        redis_store: RedisStore,
        rag_service: RagService | None = None,
    ) -> None:
        self.db = db
        self.redis = redis_store
        self.rag = rag_service or RagService()
        self.bookings = BookingService(db)

    def respond(self, session_id: str, message: str) -> dict[str, object]:
        history = self.redis.get_history(session_id)
        pending = self.redis.get_pending_booking(session_id)
        extraction = detect_booking(message, pending is not None)

        if extraction.is_booking or pending is not None:
            response = self._handle_booking(session_id, pending or {}, extraction)
        else:
            answer, sources = self.rag.answer(question=message, history=history)
            response = {
                "session_id": session_id,
                "answer": answer,
                "intent": "rag",
                "sources": sources,
                "booking": None,
            }

        history.extend(
            [
                {"role": "user", "content": message},
                {"role": "assistant", "content": str(response["answer"])},
            ]
        )
        self.redis.save_turn(
            session_id,
            history,
            get_settings().chat_history_messages,
        )
        return response

    def _handle_booking(
        self,
        session_id: str,
        pending: dict[str, str],
        extraction: BookingExtraction,
    ) -> dict[str, object]:
        merged = dict(pending)
        for field in ("name", "email", "date", "time"):
            value = getattr(extraction, field)
            if value:
                merged[field] = value.strip()

        details, errors = self.bookings._validate_fields(merged)
        if details is None:
            self.redis.save_pending_booking(session_id, merged)
            labels = {
                "name": "your name",
                "email": "your email address",
                "date": "a future date in YYYY-MM-DD format",
                "time": "a time such as 11 AM or 14:30",
            }
            follow_up = [
                f"{labels[field]} ({reason})"
                for field, reason in errors.items()
            ]
            answer = "To arrange the interview, please provide or correct " + ", ".join(follow_up) + "."
            return {
                "session_id": session_id,
                "answer": answer,
                "intent": "booking",
                "sources": [],
                "booking": None,
            }

        # Revalidate and commit in one service call; the confirmation only follows a DB commit.
        confirmation: BookingConfirmation = self.bookings.create_or_get(session_id, merged)
        self.redis.clear_pending_booking(session_id)
        return {
            "session_id": session_id,
            "answer": (
                f"Your interview is confirmed for {confirmation.date} at "
                f"{confirmation.time}. Booking ID: {confirmation.booking_id}."
            ),
            "intent": "booking",
            "sources": [],
            "booking": confirmation,
        }
