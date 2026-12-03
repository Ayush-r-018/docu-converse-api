from datetime import datetime
from typing import Literal

from pydantic import BaseModel


ChunkingStrategy = Literal["fixed", "recursive"]


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    chunking_strategy: ChunkingStrategy
    total_chunks: int
    status: str
    uploaded_at: datetime
