from functools import lru_cache
import logging
from typing import Any

from app.core.config import get_settings
from app.database.qdrant import VECTOR_SIZE
from app.services.errors import BackendUnavailable

logger = logging.getLogger(__name__)


@lru_cache
def _load_model() -> Any:
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(get_settings().embedding_model)
    except Exception as exc:
        logger.exception("Could not import or load the local embedding model.")
        raise BackendUnavailable(
            "Could not import or load the local embedding model "
            f"'{get_settings().embedding_model}': {exc}"
        ) from exc


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    try:
        vectors = _load_model().encode(texts, normalize_embeddings=True)
        output = [vector.tolist() for vector in vectors]
        if any(len(vector) != VECTOR_SIZE for vector in output):
            raise ValueError(f"Expected {VECTOR_SIZE}-dimension vectors.")
        return output
    except BackendUnavailable:
        raise
    except Exception as exc:
        raise BackendUnavailable(f"Could not create local embeddings: {exc}") from exc


def embed_text(text: str) -> list[float]:
    vectors = embed_texts([text])
    return vectors[0]
