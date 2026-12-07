import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.models import LLMBusyError
from app.api.dependencies import get_chat_service, rate_limit
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


# Plain "def": FastAPI runs it in a worker thread, so the slow agent call doesn't block other requests.
@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(rate_limit)])
def chat(body: ChatRequest, service: Annotated[ChatService, Depends(get_chat_service)]) -> ChatResponse:
    try:
        return service.ask(body.question)
    except LLMBusyError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI service is busy right now. Wait about a minute and try again.",
        ) from None
    except Exception:
        logger.exception("chat request failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant couldn't finish this answer because an external service failed. Try again.",
        ) from None
