from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.chat import ChatContact, ChatMessage, ChatThread, SendMessageRequest
from app.services import chat_service

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.get("/contacts", response_model=list[ChatContact])
def contacts(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return chat_service.contacts(db, user)


@router.get("/{partner_id}/messages", response_model=ChatThread)
def messages(
    partner_id: int,
    after_id: int = 0,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return chat_service.messages(db, user, partner_id, after_id)


@router.post(
    "/{partner_id}/messages",
    response_model=ChatMessage,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    partner_id: int,
    data: SendMessageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return chat_service.send(db, user, partner_id, data.body)
