from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.sql import get_db
from app.schemas.document import ChunkingStrategy, DocumentUploadResponse
from app.services.document_service import DocumentService
from app.services.errors import BackendUnavailable, DocumentProcessingError

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    file: Annotated[UploadFile, File(description="A PDF or UTF-8 TXT document")],
    chunking_strategy: Annotated[ChunkingStrategy, Form()],
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    filename = file.filename or ""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in {"pdf", "txt"}:
        raise HTTPException(status_code=415, detail="Only .pdf and .txt files are supported.")

    max_bytes = get_settings().max_upload_size_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the {get_settings().max_upload_size_mb} MB upload limit.",
        )

    try:
        record = DocumentService(db).process_upload(
            filename=filename,
            data=data,
            strategy=chunking_strategy,
        )
    except (ValueError, DocumentProcessingError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except BackendUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return DocumentUploadResponse(
        document_id=record.document_id,
        filename=record.filename,
        chunking_strategy=record.chunking_strategy,
        total_chunks=record.total_chunks,
        status="processed",
        uploaded_at=record.uploaded_at,
    )
