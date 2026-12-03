import json
import logging
from functools import lru_cache
from typing import Any

from app.core.config import get_settings
from app.services.errors import BackendUnavailable

logger = logging.getLogger(__name__)


@lru_cache
def get_redis_client() -> Any:
    try:
        from redis import Redis
        return Redis.from_url(
            get_settings().redis_url,
            decode_responses=True,
            socket_timeout=5,
        )
    except Exception as exc:
        raise BackendUnavailable(f"Could not initialize the Redis client: {exc}") from exc


class RedisStore:
    """Small Redis wrapper for per-session conversation and booking state."""

    def __init__(self) -> None:
        self.client = get_redis_client()

    @staticmethod
    def _key(session_id: str, suffix: str) -> str:
        return f"palmmind:{suffix}:{session_id}"

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        try:
            value = self.client.get(self._key(session_id, "history"))
            if value is None:
                return []
            history = json.loads(value)
            if not isinstance(history, list):
                raise ValueError("Stored conversation history is not a list.")
            return history
        except Exception as exc:
            logger.exception("Could not read conversation history.")
            raise BackendUnavailable(f"Could not read chat history from Redis: {exc}") from exc

    def save_turn(
        self,
        session_id: str,
        history: list[dict[str, str]],
        max_messages: int,
    ) -> None:
        try:
            bounded_history = history[-max_messages:]
            self.client.set(
                self._key(session_id, "history"),
                json.dumps(bounded_history),
            )
        except Exception as exc:
            logger.exception("Could not save conversation history.")
            raise BackendUnavailable(f"Could not save chat history to Redis: {exc}") from exc

    def get_pending_booking(self, session_id: str) -> dict[str, str] | None:
        try:
            value = self.client.get(self._key(session_id, "booking"))
            if value is None:
                return None
            booking = json.loads(value)
            if not isinstance(booking, dict):
                raise ValueError("Stored booking details are not an object.")
            return booking
        except Exception as exc:
            logger.exception("Could not read pending booking.")
            raise BackendUnavailable(f"Could not read pending booking from Redis: {exc}") from exc

    def save_pending_booking(self, session_id: str, details: dict[str, str]) -> None:
        try:
            self.client.set(self._key(session_id, "booking"), json.dumps(details))
        except Exception as exc:
            logger.exception("Could not save pending booking.")
            raise BackendUnavailable(f"Could not save pending booking to Redis: {exc}") from exc

    def clear_pending_booking(self, session_id: str) -> None:
        try:
            self.client.delete(self._key(session_id, "booking"))
        except Exception as exc:
            logger.exception("Could not clear pending booking.")
            raise BackendUnavailable(f"Could not clear pending booking from Redis: {exc}") from exc
