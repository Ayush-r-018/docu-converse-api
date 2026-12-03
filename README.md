# DocuConverse – Document Intelligence & Interview Booking API

A beginner-friendly FastAPI backend that accepts PDF/TXT documents, answers
document-grounded questions, and collects interview bookings through the same
chat endpoint. It has no frontend; interactive API documentation is available
at `/docs`.

## What it does

- `POST /api/v1/documents/upload` extracts PDF/TXT text, splits it using either
  fixed-size or recursive character chunking, creates local 384-dimensional
  embeddings, stores vectors in Qdrant, and records metadata in SQLite.
- `POST /api/v1/chat` uses Redis for isolated session history and incomplete
  booking details. It retrieves relevant Qdrant chunks and sends an explicitly
  assembled grounded prompt to Gemini. The same endpoint detects booking
  requests and saves complete, validated bookings to SQLite.

The local embedding model is `sentence-transformers/all-MiniLM-L6-v2`; it does
not send document text to a paid embedding API. The Gemini model name is
deliberately configured by you rather than assumed by the application, since
model availability changes over time.

## Architecture and request flow

```text
Upload -> validate size/type -> extract text -> chunk -> local embedding
       -> Qdrant vectors + SQLite document metadata

Chat -> Redis session history + pending booking state
     -> Gemini booking-intent extraction
     -> booking flow: validate/merge -> SQLite confirmation
     -> question flow: local question embedding -> Qdrant search
        -> explicit context/history prompt -> Gemini answer -> Redis history
```

SQLite is created automatically on application startup. Qdrant holds vectors
and their source payloads; Redis holds conversational state. External service
connections and the embedding model are used only when their features are
requested, so starting the API does not require the containers or a model
download.

## Technology

- Python 3.15.2, FastAPI, Uvicorn
- PyMuPDF, Sentence Transformers (`all-MiniLM-L6-v2`)
- Qdrant, Redis
- SQLite, SQLAlchemy 2.x
- Pydantic v2, `google-genai`
- pytest, httpx

## Prerequisites

- Python 3.15.2 (locally tested)
- Docker Desktop with Docker Compose
- An internet connection for installing dependencies and the initial local
  embedding-model download
- A Google Gemini API key and a model currently available to your account

## Windows PowerShell setup

Run these commands from the project directory:

```powershell
py -3.15.2 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation for this terminal, use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Open `.env` and set `GEMINI_API_KEY`. In Google AI Studio, choose a model
available to your account that supports text generation and JSON/schema
responses, then copy its exact model identifier into `GEMINI_MODEL`. Do not
copy an API key into source code or commit `.env`.

Other environment values can usually remain unchanged. `CHUNK_SIZE`,
`CHUNK_OVERLAP`, `MAX_UPLOAD_SIZE_MB`, and `TOP_K` can be adjusted as needed.
Chunk size must be greater than zero, and overlap must be smaller than chunk
size.

## Start local services and the API

Start Qdrant and Redis from the project directory:

```powershell
docker compose up -d
docker compose ps
```

The services are exposed at Qdrant `http://localhost:6333` and Redis
`localhost:6379`; Docker volumes preserve their data. SQLite needs no Docker
service and is stored in `palmmind.db`.

Start FastAPI:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Open [http://localhost:8000/docs](http://localhost:8000/docs). The health
endpoint is [http://localhost:8000/health](http://localhost:8000/health).

## Try the APIs in Swagger

### Upload a document

In `POST /api/v1/documents/upload`, choose a PDF or UTF-8 TXT file and select
`fixed` or `recursive` for `chunking_strategy`. Example with curl:

```powershell
curl.exe -X POST "http://localhost:8000/api/v1/documents/upload" `
  -F "file=@.\sample.txt" `
  -F "chunking_strategy=recursive"
```

The response contains the generated document ID, filename, strategy, chunk
count, upload time, and processing status. A successful upload requires
Qdrant to be running and the embedding model to be downloaded on first use.

### Ask a document question

Use the same `session_id` for follow-up messages:

```json
{
  "session_id": "demo-session-1",
  "message": "What are the main requirements in the uploaded document?"
}
```

The response includes the answer, `intent: "rag"`, and source filenames,
document IDs, chunk indexes, and relevance scores. If Qdrant has no documents,
the API asks Gemini to respond without fabricated document claims.

### Book an interview in chat

You can provide everything at once:

```json
{
  "session_id": "booking-demo-1",
  "message": "I want to schedule an interview. My name is Alex, email is alex@example.com, date is 2026-12-10 and time is 11 AM."
}
```

Or provide details over multiple requests, keeping the same session ID:

1. `{"session_id":"booking-demo-2","message":"I want to schedule an interview. My name is Alex."}`
2. The assistant asks for missing information.
3. `{"session_id":"booking-demo-2","message":"My email is alex@example.com."}`
4. The assistant requests the date and time if still missing.
5. `{"session_id":"booking-demo-2","message":"2026-12-10 at 11 AM."}`

The booking is saved only after all fields validate and the database commit
succeeds. The response then includes a booking ID. Dates must use
`YYYY-MM-DD` and cannot be in the past; times accept forms such as `11 AM`,
`11:30 AM`, or `14:30`. Repeating a completed request in the same session
returns the existing booking rather than creating another one.

## Run tests

With the virtual environment active:

```powershell
pytest -q
```

Tests cover chunking boundaries, UTF-8 and PDF extraction, API validation,
booking input validation, missing booking details, and duplicate booking
protection. The PDF test is skipped if PyMuPDF is not installed. Unit tests
mock the LLM and do not need a Gemini key, Redis, or Qdrant.

**Local verification:** All 25 automated tests passed using `pytest -v`.

## Project layout

```text
app/
  api/routes/       HTTP endpoints
  core/             Environment-based settings
  database/         SQLite, Qdrant, and Redis access
  models/           SQLAlchemy document and booking tables
  schemas/          Pydantic API and booking schemas
  services/         Upload, embedding, RAG, Gemini, and booking logic
  utils/            Text chunking and PDF/TXT extraction
  main.py           FastAPI app and SQLite startup
tests/              Focused unit and API tests
docker-compose.yml  Local Qdrant and Redis with persistent volumes
```

## Known limitations and setup checks

- Gemini, Qdrant, Redis, and the first embedding-model download must be
  available for live end-to-end operation; this project does not fake their
  responses when they are unavailable.
- The embedding model runs locally and can require substantial disk space and
  memory. The initial download may take time.
- PDF support extracts selectable text; image-only/scanned PDFs need OCR, which
  is intentionally outside this assignment's scope.
- The application checks that a requested date is not before the local system
  date. It does not integrate a calendar, check interviewer availability, or
  account for time zones.
- Gemini model identifiers can change. Select and configure a currently
  available model in Google AI Studio before using chat or booking.
