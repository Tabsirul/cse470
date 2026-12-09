"""F7 rules with no database: checking, encrypting and decrypting chat messages."""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

MAX_LENGTH = 1000  # characters in one message
UNREADABLE = "[This message could not be read]"


def message_problem(body: str) -> str | None:
    """Why a message cannot be sent, or None if it is fine."""
    text = body.strip()
    if not text:
        return "Message cannot be empty"
    if len(text) > MAX_LENGTH:
        return f"Message is too long (at most {MAX_LENGTH} characters)"
    return None


def make_key(secret: str) -> bytes:
    """Turn the app's SECRET_KEY into a Fernet encryption key (always the same for the same secret)."""
    digest = hashlib.sha256(("studybuddy-chat:" + secret).encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt(body: str, key: bytes) -> str:
    """Readable text -> scrambled text that is safe to store in the database."""
    return Fernet(key).encrypt(body.encode("utf-8")).decode("ascii")


def decrypt(token: str, key: bytes) -> str:
    """Scrambled text from the database -> readable text."""
    try:
        return Fernet(key).decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return UNREADABLE


def pair_for(role: str, user_id: int, partner_id: int) -> tuple[int, int]:
    """(student_id, tutor_id) of a chat, seen from the user who is logged in."""
    return (user_id, partner_id) if role == "student" else (partner_id, user_id)


def preview(body: str, length: int = 60) -> str:
    """Short version of a message for the chat list."""
    body = " ".join(body.split())
    return body if len(body) <= length else body[: length - 3] + "..."
