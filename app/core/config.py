from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = ""
    qdrant_url: str = "http://localhost:6333"
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = "sqlite:///./palmmind.db"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    max_upload_size_mb: int = 10
    chunk_size: int = 500
    chunk_overlap: int = 100
    top_k: int = 4
    qdrant_collection: str = "document_chunks"
    chat_history_messages: int = 12


@lru_cache
def get_settings() -> Settings:
    return Settings()
