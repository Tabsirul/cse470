from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.course import Course
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.services import calendar_rules
from app.services.errors import NotFoundError

def _my_sessions_query(user: User):
    my_status = SessionSlot.status if user.role == "tutor" else Booking.status
    query = (
        select(SessionSlot, Course.code, User.name, my_status)
        .join(Course, Course.id == SessionSlot.course_id)
        .join(User, User.id == SessionSlot.tutor_id)
    )
    if user.role == "tutor":
        return query.where(SessionSlot.tutor_id == user.id)
    return query.join(Booking, Booking.slot_id == SessionSlot.id).where(
        Booking.student_id == user.id
    )

def _build(rows, user: User) -> str:
    stamp = datetime.now(timezone.utc)
    events = []
    for slot, course_code, tutor_name, my_status in rows:
        cancelled = my_status == "cancelled" or slot.status == "cancelled"
        if user.role == "tutor":
            description = f"You are the tutor. Seats: {slot.capacity}. Added from StudyBuddy."
        else:
            description = f"Tutor: {tutor_name}. Added from StudyBuddy."
        events.append(
            calendar_rules.build_event(
                slot.id,
                f"{course_code} tutoring session",
                description,
                slot.starts_at,
                slot.duration_minutes,
                stamp,
                cancelled=cancelled,
            )
        )
    return calendar_rules.build_calendar(events)

def calendar_for_user(db: Session, user: User, now: datetime) -> str:
    rows = db.execute(
        _my_sessions_query(user).where(SessionSlot.starts_at > now).order_by(SessionSlot.starts_at)
    ).all()
    return _build(rows, user)

def calendar_for_slot(db: Session, user: User, slot_id: int) -> str:
    rows = db.execute(_my_sessions_query(user).where(SessionSlot.id == slot_id)).all()
    if not rows:
        raise NotFoundError("Session not found")
    return _build(rows, user)