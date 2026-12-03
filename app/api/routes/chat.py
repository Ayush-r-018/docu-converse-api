from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.redis import RedisStore
from app.database.sql import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService
from app.services.errors import BackendUnavailable, ModelResponseError

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    try:
        response = ChatService(db, RedisStore()).respond(
            session_id=request.session_id,
            message=request.message,
        )
        return ChatResponse.model_validate(response)
    except BackendUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ModelResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
