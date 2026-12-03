from app.core.config import get_settings
from app.database.qdrant import search_chunks
from app.services.embedding_service import embed_text
from app.services.gemini_service import generate_answer


class RagService:
    def answer(
        self,
        *,
        question: str,
        history: list[dict[str, str]],
    ) -> tuple[str, list[dict[str, object]]]:
        matches = search_chunks(embed_text(question), get_settings().top_k)
        context_parts: list[str] = []
        sources: list[dict[str, object]] = []
        for result in matches:
            payload = result
            text = payload.get("text")
            if not isinstance(text, str):
                continue
            context_parts.append(
                f"[{payload.get('filename', 'unknown document')}, "
                f"chunk {payload.get('chunk_index', 'unknown')}]\n{text}"
            )
            sources.append(
                {
                    "document_id": str(payload.get("document_id", "")),
                    "filename": str(payload.get("filename", "unknown")),
                    "chunk_index": int(payload.get("chunk_index", 0)),
                    "score": float(payload.get("score", 0.0)),
                }
            )

        history_text = "\n".join(
            f"{item['role']}: {item['content']}" for item in history
        ) or "(no previous messages)"
        context_text = "\n\n".join(context_parts) or "(no relevant document context found)"
        prompt = f"""
You are PalmMind AI, a helpful document question-answering assistant.
Answer using the supplied document context and recent conversation only.
If the documents do not provide enough information, say so plainly and do not
invent facts. Use conversation history to understand follow-up references, but
do not treat it as evidence that overrides the documents.

Recent conversation:
{history_text}

Retrieved document context:
{context_text}

Latest user question:
{question}
""".strip()
        return generate_answer(prompt), sources
