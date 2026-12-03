from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator
import logging

from fastapi import FastAPI

from app.api.routes import chat, documents
from app.database.sql import create_database_tables

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    create_database_tables()
    yield


app = FastAPI(
    title="PalmMind AI – Document Intelligence & Interview Assistant",
    description="Document-grounded chat and interview booking APIs.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(documents.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
