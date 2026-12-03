import pytest

from app.services.errors import DocumentProcessingError
from app.utils.pdf_extractor import extract_text


def test_extract_utf8_text() -> None:
    assert extract_text(b"\xef\xbb\xbfHello, document!", "txt") == "Hello, document!"


def test_reject_invalid_utf8() -> None:
    with pytest.raises(DocumentProcessingError, match="UTF-8"):
        extract_text(b"\xff\xfe", "txt")


def test_reject_binary_text() -> None:
    with pytest.raises(DocumentProcessingError, match="binary"):
        extract_text(b"hello\x00world", "txt")


def test_extract_pdf_text() -> None:
    pymupdf = pytest.importorskip("pymupdf")
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "PalmMind PDF sample")
    pdf_bytes = document.tobytes()
    document.close()
    assert "PalmMind PDF sample" in extract_text(pdf_bytes, "pdf")


def test_reject_unreadable_pdf() -> None:
    pytest.importorskip("pymupdf")
    with pytest.raises(DocumentProcessingError, match="Could not read"):
        extract_text(b"not a pdf file", "pdf")
