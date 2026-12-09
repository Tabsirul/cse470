"""F7: chat between a student and a tutor who share a booking."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.booking import Booking
from app.models.message import Message
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.services import chat_rules as rules

KEY = rules.make_key(settings.secret_key)


def _partners(db: Session, user: User) -> dict[int, str]:
    """Everyone this user may chat with: id -> name.

    A student may chat with the tutors of the sessions they booked, and a tutor
    with the students who booked their sessions. Cancelled bookings do not count.
    """
    if user.role == "student":
        query = (
            select(User.id, User.name)
            .join(SessionSlot, SessionSlot.tutor_id == User.id)
            .join(Booking, Booking.slot_id == SessionSlot.id)
            .where(Booking.student_id == user.id, Booking.status == "booked")
        )
    else:
        query = (
            select(User.id, User.name)
            .join(Booking, Booking.student_id == User.id)
            .join(SessionSlot, SessionSlot.id == Booking.slot_id)
            .where(SessionSlot.tutor_id == user.id, Booking.status == "booked")
        )
    return dict(db.execute(query.distinct()).all())


def _check_partner(db: Session, user: User, partner_id: int) -> str:
    partners = _partners(db, user)
    if partner_id not in partners:
        other = "tutor" if user.role == "student" else "student"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You can only message a {other} you share a booking with",
        )
    return partners[partner_id]


def _pair_filter(user: User, partner_id: int):
    student_id, tutor_id = rules.pair_for(user.role, user.id, partner_id)
    return (Message.student_id == student_id) & (Message.tutor_id == tutor_id)


def _message_response(message: Message, user: User) -> dict:
    return {
        "message_id": message.id,
        "sender_id": message.sender_id,
        "mine": message.sender_id == user.id,
        "body": rules.decrypt(message.body_encrypted, KEY),
        "created_at": message.created_at,
    }


def contacts(db: Session, user: User) -> list[dict]:
    """The chat list: everyone the user may message, newest conversation first."""
    items = []
    for partner_id, name in _partners(db, user).items():
        last = db.scalar(
            select(Message)
            .where(_pair_filter(user, partner_id))
            .order_by(Message.id.desc())
            .limit(1)
        )
        items.append(
            {
                "partner_id": partner_id,
                "partner_name": name,
                "last_message": rules.preview(rules.decrypt(last.body_encrypted, KEY)) if last else None,
                "last_message_at": last.created_at if last else None,
                "last_message_id": last.id if last else 0,
            }
        )
    # conversations with recent messages first, then the rest by name
    items.sort(key=lambda c: (-c["last_message_id"], c["partner_name"].lower()))
    return items


def messages(db: Session, user: User, partner_id: int, after_id: int = 0) -> dict:
    """Messages of one conversation. after_id lets the page fetch only new ones every 3 seconds."""
    name = _check_partner(db, user, partner_id)
    rows = db.scalars(
        select(Message)
        .where(_pair_filter(user, partner_id), Message.id > after_id)
        .order_by(Message.id)
    ).all()
    return {
        "partner_id": partner_id,
        "partner_name": name,
        "messages": [_message_response(m, user) for m in rows],
    }


def send(db: Session, user: User, partner_id: int, body: str) -> dict:
    _check_partner(db, user, partner_id)
    problem = rules.message_problem(body)
    if problem is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)
    student_id, tutor_id = rules.pair_for(user.role, user.id, partner_id)
    message = Message(
        student_id=student_id,
        tutor_id=tutor_id,
        sender_id=user.id,
        body_encrypted=rules.encrypt(body.strip(), KEY),
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    return _message_response(message, user)
