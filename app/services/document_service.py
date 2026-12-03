from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.qdrant import store_chunks
from app.models.document import DocumentMetadata
from app.services.embedding_service import embed_texts
from app.utils.chunking import fixed_chunks, recursive_chunks
from app.utils.pdf_extractor import extract_text


class DocumentService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def process_upload(
        self,
        *,
        filename: str,
        data: bytes,
        strategy: str,
        chunk_size: int | None = None,
        overlap: int | None = None,
    ) -> DocumentMetadata:
        file_type = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if file_type not in {"pdf", "txt"}:
            raise ValueError("Only .pdf and .txt files are supported.")
        max_size = get_settings().max_upload_size_mb * 1024 * 1024
        if len(data) > max_size:
            raise ValueError(f"File exceeds the {get_settings().max_upload_size_mb} MB upload limit.")
        if strategy not in {"fixed", "recursive"}:
            raise ValueError("chunking_strategy must be 'fixed' or 'recursive'.")

        text = extract_text(data, file_type)
        if not text.strip():
            raise ValueError("The uploaded document is empty or contains no extractable text.")
        size = chunk_size if chunk_size is not None else get_settings().chunk_size
        chunk_overlap = overlap if overlap is not None else get_settings().chunk_overlap
        chunker = fixed_chunks if strategy == "fixed" else recursive_chunks
        chunks = chunker(text, size, chunk_overlap)
        if not chunks:
            raise ValueError("The document did not produce any text chunks.")

        vectors = embed_texts(chunks)
        document_id = str(uuid4())
        store_chunks(
            document_id=document_id,
            filename=filename,
            strategy=strategy,
            chunks=chunks,
            vectors=vectors,
        )

        record = DocumentMetadata(
            document_id=document_id,
            filename=filename,
            file_type=file_type,
            chunking_strategy=strategy,
            total_chunks=len(chunks),
            uploaded_at=datetime.now(timezone.utc),
        )
        try:
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
        except Exception:
            self.db.rollback()
            raise
        return record
