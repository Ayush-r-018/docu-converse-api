from pydantic import BaseModel, Field

from app.schemas.booking import BookingConfirmation


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=8000)


class ChatSource(BaseModel):
    document_id: str
    filename: str
    chunk_index: int
    score: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    intent: str
    sources: list[ChatSource] = Field(default_factory=list)
    booking: BookingConfirmation | None = None
