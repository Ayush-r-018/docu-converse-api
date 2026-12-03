from datetime import date, timedelta

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database.sql import Base
from app.models.booking import InterviewBooking
from app.schemas.booking import BookingExtraction
from app.services.booking_service import BookingService
from app.services.chat_service import ChatService


class FakeRedis:
    def __init__(self) -> None:
        self.history: dict[str, list[dict[str, str]]] = {}
        self.pending: dict[str, dict[str, str]] = {}

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        return list(self.history.get(session_id, []))

    def save_turn(self, session_id: str, history: list[dict[str, str]], max_messages: int) -> None:
        self.history[session_id] = history[-max_messages:]

    def get_pending_booking(self, session_id: str) -> dict[str, str] | None:
        return self.pending.get(session_id)

    def save_pending_booking(self, session_id: str, details: dict[str, str]) -> None:
        self.pending[session_id] = details

    def clear_pending_booking(self, session_id: str) -> None:
        self.pending.pop(session_id, None)


class FakeRag:
    def answer(self, *, question: str, history: list[dict[str, str]]):
        return f"Answer for: {question} ({len(history)} earlier messages)", []


def test_booking_validation_reports_missing_fields() -> None:
    valid, errors = BookingService._validate_fields({"name": "Alex"})
    assert valid is None
    assert set(errors) == {"email", "date", "time"}


def test_booking_is_saved_once_for_repeated_request() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        values = {
            "name": "Alex",
            "email": "alex@example.com",
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "time": "11 AM",
        }
        service = BookingService(db)
        first = service.create_or_get("session-a", values)
        second = service.create_or_get("session-a", values)
        assert first.booking_id == second.booking_id
        assert len(db.scalars(select(InterviewBooking)).all()) == 1


def test_chat_keeps_missing_booking_fields_for_next_turn(monkeypatch) -> None:
    import app.services.chat_service as module

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    redis = FakeRedis()
    extraction = BookingExtraction(is_booking=True, name="Alex", email="alex@example.com")
    monkeypatch.setattr(
        module,
        "detect_booking",
        lambda message, pending: (message, pending, extraction)[2],
    )
    with Session(engine) as db:
        service = ChatService(db, redis, FakeRag())
        first = service.respond("session-b", "Book an interview, Alex, alex@example.com")
        assert first["intent"] == "booking"
        assert first["booking"] is None
        assert "date" in str(first["answer"])
        assert redis.pending["session-b"]["name"] == "Alex"


def test_chat_merges_booking_details_across_turns(monkeypatch) -> None:
    import app.services.chat_service as module

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    redis = FakeRedis()
    extractions = iter(
        [
            BookingExtraction(is_booking=True, name="Alex", email="alex@example.com"),
            BookingExtraction(
                is_booking=False,
                date=(date.today() + timedelta(days=1)).isoformat(),
                time="11 AM",
            ),
        ]
    )
    monkeypatch.setattr(
        module,
        "detect_booking",
        lambda message, pending: (message, pending, next(extractions))[2],
    )
    with Session(engine) as db:
        service = ChatService(db, redis, FakeRag())
        first = service.respond("session-c", "Book an interview for Alex")
        second = service.respond("session-c", "Tomorrow at 11 AM")

        assert first["booking"] is None
        assert second["intent"] == "booking"
        assert second["booking"] is not None
        assert redis.get_pending_booking("session-c") is None
        assert len(redis.get_history("session-c")) == 4
