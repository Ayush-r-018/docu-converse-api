import logging
from functools import lru_cache
from typing import Any

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.schemas.booking import BookingExtraction
from app.services.errors import BackendUnavailable, ModelResponseError

logger = logging.getLogger(__name__)


@lru_cache
def _get_client() -> Any:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise BackendUnavailable("Set GEMINI_API_KEY in your .env file before using chat.")
    try:
        from google import genai
    except ImportError as exc:
        raise BackendUnavailable("Install google-genai to use Gemini chat.") from exc
    return genai.Client(api_key=settings.gemini_api_key)


def _generate(
    prompt: str,
    *,
    response_schema: type[BaseModel] | None = None,
) -> str:
    settings = get_settings()
    if not settings.gemini_model:
        raise BackendUnavailable(
            "Set GEMINI_MODEL to a currently available model from Google AI Studio."
        )
    try:
        from google.genai import types

        config = types.GenerateContentConfig(
            response_mime_type="application/json" if response_schema else "text/plain",
            response_schema=response_schema,
        )
        response = _get_client().models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=config,
        )
    except BackendUnavailable:
        raise
    except Exception as exc:
        logger.exception("Gemini request failed.")
        raise BackendUnavailable(f"Gemini request failed: {exc}") from exc

    if not response.text:
        raise ModelResponseError("Gemini returned an empty response.")
    return response.text


def detect_booking(message: str, has_pending_booking: bool) -> BookingExtraction:
    prompt = f"""
You classify user messages and extract interview booking details.
Return only JSON matching the supplied schema. Set is_booking=true for a new
booking request or when the user is answering a pending booking question.
When no booking is intended, set is_booking=false and all fields to null.
Extract only information explicitly stated by the user; do not guess.
Pending booking exists: {has_pending_booking}
User message: {message}
""".strip()
    raw = _generate(prompt, response_schema=BookingExtraction)
    try:
        return BookingExtraction.model_validate_json(raw)
    except ValidationError as exc:
        raise ModelResponseError("Gemini returned invalid booking details.") from exc


def generate_answer(prompt: str) -> str:
    answer = _generate(prompt)
    return answer.strip()
