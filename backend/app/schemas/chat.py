from datetime import datetime

from pydantic import BaseModel


class SendMessageRequest(BaseModel):
    body: str  # the message text (checked in chat_rules.message_problem)


class ChatMessage(BaseModel):
    message_id: int
    sender_id: int
    mine: bool  # True if the logged-in user sent it
    body: str  # readable text (decrypted)
    created_at: datetime


class ChatContact(BaseModel):
    """Someone the user may chat with (they share a booking)."""

    partner_id: int
    partner_name: str
    last_message: str | None  # short preview, None if they have not chatted yet
    last_message_at: datetime | None
    last_message_id: int  # 0 if no messages yet


class ChatThread(BaseModel):
    partner_id: int
    partner_name: str
    messages: list[ChatMessage]
