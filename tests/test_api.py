from fastapi.testclient import TestClient

from app.main import app


def test_unsupported_upload_type_is_rejected() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": ("notes.docx", b"not supported")},
            data={"chunking_strategy": "fixed"},
        )
    assert response.status_code == 415


def test_upload_requires_strategy() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": ("notes.txt", b"hello")},
        )
    assert response.status_code == 422


def test_empty_document_is_rejected() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": ("empty.txt", b" \n\t")},
            data={"chunking_strategy": "fixed"},
        )
    assert response.status_code == 400


def test_chat_request_validation() -> None:
    with TestClient(app) as client:
        response = client.post("/api/v1/chat", json={"session_id": "", "message": ""})
    assert response.status_code == 422
