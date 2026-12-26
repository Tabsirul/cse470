from datetime import datetime

import segno
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.attendance import Attendance
from app.models.booking import Booking
from app.models.course import Course
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.services import attendance_rules as rules
from app.services.errors import ConflictError, NotFoundError


def _check_ins(db: Session, slot_id: int) -> dict[int, datetime]:
    """user id -> check-in time, for one session."""
    rows = db.scalars(select(Attendance).where(Attendance.slot_id == slot_id))
    return {row.user_id: row.checked_in_at for row in rows}


def _session_response(db: Session, user: User, slot: SessionSlot, now: datetime) -> dict:
    times = _check_ins(db, slot.id)
    students = db.execute(
        select(User.id, User.name)
        .join(Booking, Booking.student_id == User.id)
        .where(Booking.slot_id == slot.id, Booking.status == "booked")
        .order_by(User.name)
    ).all()
    tutor_time = times.get(slot.tutor_id)
    mine = times.get(user.id)
    if user.role == "tutor":
        someone_came = any(student_id in times for student_id, _ in students)
        shown = [{"name": name, "checked_in_at": times.get(student_id)} for student_id, name in students]
    else:
        someone_came = mine is not None
        shown = []
    return {
        "slot_id": slot.id,
        "course_code": db.get(Course, slot.course_id).code,
        "tutor_name": db.get(User, slot.tutor_id).name,
        "starts_at": slot.starts_at,
        "duration_minutes": slot.duration_minutes,
        "window": rules.check_in_window(slot.starts_at, slot.duration_minutes, now),
        "tutor_checked_in_at": tutor_time,
        "my_checked_in_at": mine,
        "students": shown,
        # contact hours count only when both sides were there
        "verified": tutor_time is not None and someone_came,
    }


def overview(db: Session, user: User) -> dict:
    query = select(SessionSlot).where(SessionSlot.status != "cancelled")
    if user.role == "tutor":
        query = query.where(SessionSlot.tutor_id == user.id)
    else:
        query = query.join(Booking, Booking.slot_id == SessionSlot.id).where(
            Booking.student_id == user.id, Booking.status == "booked"
        )
    now = datetime.now()
    slots = db.scalars(query.order_by(SessionSlot.starts_at.desc())).all()
    sessions = [_session_response(db, user, slot, now) for slot in slots]
    verified = [s for s in sessions if s["verified"]]
    return {
        "verified_sessions": len(verified),
        "verified_hours": rules.verified_hours([s["duration_minutes"] for s in verified]),
        "sessions": sessions,
    }


def _record(db: Session, slot_id: int, user_id: int, now: datetime) -> None:
    """Save a check-in. Checking in twice keeps the first time."""
    if user_id in _check_ins(db, slot_id):
        return
    db.add(Attendance(slot_id=slot_id, user_id=user_id, checked_in_at=now))
    try:
        db.commit()
    except IntegrityError:  # saved by another request at the same moment
        db.rollback()


def open_check_in(db: Session, tutor: User, slot_id: int, site: str) -> dict:
    """The tutor shows the QR code. Doing this checks the tutor in."""
    slot = db.get(SessionSlot, slot_id)
    if slot is None or slot.tutor_id != tutor.id:
        raise NotFoundError("Session not found")
    if slot.status == "cancelled":
        raise ConflictError("This session was cancelled")
    now = datetime.now()
    problem = rules.window_problem(slot.starts_at, slot.duration_minutes, now)
    if problem:
        raise ConflictError(problem)
    _record(db, slot.id, tutor.id, now)
    code = rules.make_code(settings.secret_key, slot.id)
    link = f"{site}/attendance?code={code}"
    image = segno.make(link, error="m").png_data_uri(scale=8, border=4)
    return {"code": code, "link": link, "image": image}


def check_in(db: Session, student: User, code: str) -> dict:
    """A student checks in with the code from the tutor's QR."""
    slot_id = rules.read_code(settings.secret_key, code)
    slot = db.get(SessionSlot, slot_id) if slot_id is not None else None
    if slot is None:
        raise NotFoundError("This check-in code is not valid")
    if slot.status == "cancelled":
        raise ConflictError("This session was cancelled")
    booked = db.scalar(
        select(Booking.id).where(
            Booking.slot_id == slot.id,
            Booking.student_id == student.id,
            Booking.status == "booked",
        )
    )
    if booked is None:
        raise ConflictError("You have not booked this session")
    now = datetime.now()
    problem = rules.window_problem(slot.starts_at, slot.duration_minutes, now)
    if problem:
        raise ConflictError(problem)
    _record(db, slot.id, student.id, now)
    return _session_response(db, student, slot, now)
