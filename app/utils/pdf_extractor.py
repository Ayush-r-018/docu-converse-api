from app.services.errors import DocumentProcessingError


def extract_text(data: bytes, file_type: str) -> str:
    """Extract text from a UTF-8 text file or a PDF byte stream."""
    if file_type == "txt":
        try:
            text = data.decode("utf-8-sig", errors="strict")
        except UnicodeDecodeError as exc:
            raise DocumentProcessingError("Text files must use valid UTF-8 encoding.") from exc
        if "\x00" in text:
            raise DocumentProcessingError("Text file contains unsupported binary data.")
        return text

    if file_type == "pdf":
        try:
            import pymupdf
        except ImportError as exc:
            raise DocumentProcessingError("Install PyMuPDF to extract PDF files.") from exc
        try:
            with pymupdf.open(stream=data, filetype="pdf") as document:
                return "\n".join(page.get_text() for page in document)
        except Exception as exc:
            raise DocumentProcessingError(f"Could not read the PDF file: {exc}") from exc

    raise DocumentProcessingError("Only PDF and TXT documents are supported.")
