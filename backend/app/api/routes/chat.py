import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status

from app.agents.models import LLMBusyError
from app.api.dependencies import (
    DB,
    AppSettings,
    CompanyUser,
    chat_owner,
    chat_rate_limit,
    get_chat_service,
    get_mailer,
)
from app.integrations.email_client import Mailer
from app.schemas.chat import ChatRequest, ChatTurnResponse, SessionDetail, SessionOut
from app.schemas.common import Page
from app.services import chat_history_service as history
from app.services import demo_service, user_service
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])

NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
DEMO_USED_UP = "You've used all your demo questions. Contact us to get Mogo for your company."


# Plain "def": FastAPI runs it in a worker thread, so the slow agent call doesn't block other requests.
@router.post("", response_model=ChatTurnResponse, dependencies=[Depends(chat_rate_limit)])
def chat(
    body: ChatRequest,
    db: DB,
    user: CompanyUser,
    service: Annotated[ChatService, Depends(get_chat_service)],
    background: BackgroundTasks,
    settings: AppSettings,
    mailer: Annotated[Mailer, Depends(get_mailer)],
) -> ChatTurnResponse:
    user_id = chat_owner(user)
    # Demo accounts have a fixed number of questions. Take one before doing any work.
    try:
        questions_left = user_service.take_question(db, user)
    except user_service.QuestionLimitReached:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=DEMO_USED_UP) from None
    try:
        session_id = history.start_or_continue(db, user_id, user["workspace_id"], body.session_id, body.question)
    except history.SessionNotFound:
        user_service.give_back_question(db, user)
        raise NOT_FOUND from None
    user_message_id = history.add_user_message(db, user_id, session_id, body.question)

    try:
        response = service.ask(body.question, user["workspace_id"])
    except LLMBusyError:
        user_service.give_back_question(db, user)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI service is busy right now. Wait about a minute and try again.",
        ) from None
    except Exception:
        logger.exception("chat request failed")
        user_service.give_back_question(db, user)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The assistant couldn't finish this answer because an external service failed. Try again.",
        ) from None

    assistant_message_id = history.add_assistant_message(db, user_id, session_id, response)
    if questions_left == 0 and user.get("is_demo"):
        # The last demo question was just answered: tell the owner, with a reset link.
        background.add_task(demo_service.notify_used_up, db, settings, mailer, user)
    return ChatTurnResponse(**response.model_dump(), session_id=session_id, user_message_id=user_message_id,
                            assistant_message_id=assistant_message_id, questions_left=questions_left)


@router.get("/sessions", response_model=Page[SessionOut])
def list_sessions(db: DB, user: CompanyUser, page: Annotated[int, Query(ge=1)] = 1,
                  page_size: Annotated[int, Query(ge=1, le=100)] = 30) -> Page[SessionOut]:
    items, total = history.list_sessions(db, chat_owner(user), user["workspace_id"], page=page, page_size=page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("/sessions", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def create_session(db: DB, user: CompanyUser) -> SessionOut:
    return history.create_session(db, chat_owner(user), user["workspace_id"])


@router.get("/sessions/{session_id}", response_model=SessionDetail)
def get_session(session_id: str, db: DB, user: CompanyUser) -> SessionDetail:
    try:
        return history.get_session(db, chat_owner(user), user["workspace_id"], session_id)
    except history.SessionNotFound:
        raise NOT_FOUND from None


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: str, db: DB, user: CompanyUser) -> None:
    try:
        history.delete_session(db, chat_owner(user), user["workspace_id"], session_id)
    except history.SessionNotFound:
        raise NOT_FOUND from None
