from functools import lru_cache
from typing import Any
from uuid import uuid4

from app.core.config import get_settings
from app.services.errors import BackendUnavailable

VECTOR_SIZE = 384


@lru_cache
def get_qdrant_client() -> Any:
    try:
        from qdrant_client import QdrantClient
        return QdrantClient(url=get_settings().qdrant_url, timeout=10)
    except Exception as exc:
        raise BackendUnavailable(f"Could not initialize the Qdrant client: {exc}") from exc


def ensure_collection() -> None:
    try:
        from qdrant_client.models import Distance, VectorParams

        client = get_qdrant_client()
        collection = get_settings().qdrant_collection
        if not client.collection_exists(collection_name=collection):
            client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
            )
    except Exception as exc:
        raise BackendUnavailable(f"Could not prepare Qdrant collection: {exc}") from exc


def store_chunks(
    *,
    document_id: str,
    filename: str,
    strategy: str,
    chunks: list[str],
    vectors: list[list[float]],
) -> None:
    try:
        from qdrant_client.models import PointStruct

        ensure_collection()
        points = [
            PointStruct(
                id=str(uuid4()),
                vector=vector,
                payload={
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": index,
                    "chunking_strategy": strategy,
                    "text": text,
                },
            )
            for index, (text, vector) in enumerate(zip(chunks, vectors, strict=True))
        ]
        get_qdrant_client().upsert(
            collection_name=get_settings().qdrant_collection,
            points=points,
            wait=True,
        )
    except BackendUnavailable:
        raise
    except Exception as exc:
        raise BackendUnavailable(f"Could not store document chunks in Qdrant: {exc}") from exc


def search_chunks(vector: list[float], limit: int) -> list[dict[str, object]]:
    try:
        client = get_qdrant_client()
        collection = get_settings().qdrant_collection
        if not client.collection_exists(collection_name=collection):
            return []

        response = client.query_points(
            collection_name=collection,
            query=vector,
            limit=limit,
            with_payload=True,
        )
        return [
            {
                **(point.payload or {}),
                "score": point.score,
            }
            for point in response.points
        ]
    except BackendUnavailable:
        raise
    except Exception as exc:
        raise BackendUnavailable(f"Could not search Qdrant: {exc}") from exc
