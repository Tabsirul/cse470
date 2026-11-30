from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.course import Course
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.models.waitlist import WaitlistEntry
from app.services.booking_rules import slots_overlap
from app.services.errors import ConflictError, NotFoundError


def _active_booked_count(db: Session, slot_id: int) -> int:
    return (
        db.scalar(
            select(func.count()).where(
                Booking.slot_id == slot_id,
                Booking.status == "booked",
            )
        )
        or 0
    )


def _waiting_ids_in_order(db: Session, slot_id: int) -> list[int]:
    return list(
        db.scalars(
            select(WaitlistEntry.id)
            .where(
                WaitlistEntry.slot_id == slot_id,
                WaitlistEntry.status == "waiting",
            )
            .order_by(WaitlistEntry.created_at.asc(), WaitlistEntry.id.asc())
        ).all()
    )


def _has_booking_clash(db: Session, student_id: int, slot: SessionSlot) -> bool:
    others = db.scalars(
        select(SessionSlot)
        .join(Booking, Booking.slot_id == SessionSlot.id)
        .where(
            Booking.student_id == student_id,
            Booking.status == "booked",
            SessionSlot.status == "open",
            SessionSlot.id != slot.id,
        )
    ).all()
    return any(
        slots_overlap(slot.starts_at, slot.duration_minutes, other.starts_at, other.duration_minutes)
        for other in others
    )


def _serialize_entry(db: Session, entry: WaitlistEntry) -> dict:
    row = db.execute(
        select(SessionSlot, Course.code, User.name)
        .join(Course, Course.id == SessionSlot.course_id)
        .join(User, User.id == SessionSlot.tutor_id)
        .where(SessionSlot.id == entry.slot_id)
    ).first()
    if row is None:
        raise NotFoundError("Session not found")

    slot, course_code, tutor_name = row
    student = db.get(User, entry.student_id)
    waiting_ids = _waiting_ids_in_order(db, slot.id)
    position = waiting_ids.index(entry.id) + 1 if entry.id in waiting_ids else None

    return {
        "entry_id": entry.id,
        "slot_id": entry.slot_id,
        "student_id": entry.student_id,
        "student_name": student.name if student else "Student",
        "status": entry.status,
        "position": position,
        "queue_size": len(waiting_ids),
        "created_at": entry.created_at,
        "promoted_at": entry.promoted_at,
        "slot": {
            "slot_id": slot.id,
            "course_code": course_code,
            "tutor_name": tutor_name,
            "starts_at": slot.starts_at,
            "duration_minutes": slot.duration_minutes,
            "capacity": slot.capacity,
            "price": slot.price,
            "status": slot.status,
        },
    }


def join_waitlist(db: Session, student: User, slot_id: int) -> dict:
    slot = db.scalar(
        select(SessionSlot).where(SessionSlot.id == slot_id).with_for_update()
    )
    if slot is None:
        raise NotFoundError("Session not found")
    if slot.status != "open":
        raise ConflictError("This session is not open for waitlisting")

    now = datetime.now()
    if slot.starts_at <= now:
        raise ConflictError("This session has already started")

    booked = _active_booked_count(db, slot.id)
    if booked < slot.capacity:
        raise ConflictError("This session still has free seats — book it directly instead")

    existing_booking = db.scalar(
        select(Booking).where(
            Booking.slot_id == slot.id,
            Booking.student_id == student.id,
            Booking.status == "booked",
        )
    )
    if existing_booking is not None:
        raise ConflictError("You already have a confirmed booking for this session")

    if _has_booking_clash(db, student.id, slot):
        raise ConflictError("You already have another booked session at this time")

    existing_entry = db.scalar(
        select(WaitlistEntry).where(
            WaitlistEntry.slot_id == slot.id,
            WaitlistEntry.student_id == student.id,
        )
    )
    if existing_entry is not None:
        if existing_entry.status == "waiting":
            raise ConflictError("You are already on the waitlist for this session")
        # Re-joining places the student at the back of the FIFO queue
        existing_entry.status = "waiting"
        existing_entry.created_at = now
        existing_entry.promoted_at = None
        entry = existing_entry
    else:
        entry = WaitlistEntry(
            slot_id=slot.id,
            student_id=student.id,
            status="waiting",
            created_at=now,
        )
        db.add(entry)

    db.commit()
    db.refresh(entry)
    return _serialize_entry(db, entry)


def leave_waitlist(db: Session, student: User, entry_id: int) -> dict:
    entry = db.scalar(
        select(WaitlistEntry).where(WaitlistEntry.id == entry_id).with_for_update()
    )
    if entry is None or entry.student_id != student.id:
        raise NotFoundError("Waitlist entry not found")
    if entry.status != "waiting":
        raise ConflictError("This waitlist entry is no longer active")

    entry.status = "cancelled"
    db.commit()
    return _serialize_entry(db, entry)


def my_waitlist(db: Session, student: User) -> list[dict]:
    entries = db.scalars(
        select(WaitlistEntry)
        .join(SessionSlot, SessionSlot.id == WaitlistEntry.slot_id)
        .where(WaitlistEntry.student_id == student.id)
        .order_by(SessionSlot.starts_at.asc(), WaitlistEntry.created_at.desc())
    ).all()
    return [_serialize_entry(db, entry) for entry in entries]


def get_slot_waitlist(db: Session, user: User, slot_id: int) -> dict:
    row = db.execute(
        select(SessionSlot, Course.code)
        .join(Course, Course.id == SessionSlot.course_id)
        .where(SessionSlot.id == slot_id)
    ).first()
    if row is None:
        raise NotFoundError("Session not found")

    slot, course_code = row
    if user.role == "tutor" and slot.tutor_id != user.id:
        raise NotFoundError("Session not found")

    queue_rows = db.execute(
        select(WaitlistEntry, User)
        .join(User, User.id == WaitlistEntry.student_id)
        .where(
            WaitlistEntry.slot_id == slot.id,
            WaitlistEntry.status == "waiting",
        )
        .order_by(WaitlistEntry.created_at.asc(), WaitlistEntry.id.asc())
    ).all()

    items = [
        {
            "entry_id": entry.id,
            "student_id": student.id,
            "student_name": student.name,
            "student_email": student.email,
            "position": idx,
            "status": entry.status,
            "created_at": entry.created_at,
        }
        for idx, (entry, student) in enumerate(queue_rows, start=1)
    ]

    return {
        "slot_id": slot.id,
        "course_code": course_code,
        "starts_at": slot.starts_at,
        "capacity": slot.capacity,
        "booked_count": _active_booked_count(db, slot.id),
        "queue_size": len(items),
        "entries": items,
    }


def promote_next_waitlisted(
    db: Session, slot: SessionSlot, now: datetime
) -> WaitlistEntry | None:
    """
    Promotes the next eligible student in FIFO order when a seat opens up.
    Must be called inside an existing transaction before db.commit().
    """
    if slot.status != "open" or slot.starts_at <= now:
        return None
    if _active_booked_count(db, slot.id) >= slot.capacity:
        return None

    candidates = db.scalars(
        select(WaitlistEntry)
        .where(
            WaitlistEntry.slot_id == slot.id,
            WaitlistEntry.status == "waiting",
        )
        .order_by(WaitlistEntry.created_at.asc(), WaitlistEntry.id.asc())
        .with_for_update()
    ).all()

    for candidate in candidates:
        # Skip if the student already has a live booking or picked up a conflicting session
        existing_booking = db.scalar(
            select(Booking).where(
                Booking.slot_id == slot.id,
                Booking.student_id == candidate.student_id,
            )
        )
        if existing_booking is not None and existing_booking.status == "booked":
            continue
        if _has_booking_clash(db, candidate.student_id, slot):
            continue

        if existing_booking is not None:
            existing_booking.status = "booked"
        else:
            db.add(
                Booking(
                    slot_id=slot.id,
                    student_id=candidate.student_id,
                    status="booked",
                )
            )

        candidate.status = "promoted"
        candidate.promoted_at = now
        db.flush()
        return candidate

    return None


def close_waitlist_for_slot(
    db: Session, slot_id: int, new_status: str = "cancelled"
) -> None:
    """Marks all still-waiting entries as cancelled or expired when a slot closes."""
    waiting_entries = db.scalars(
        select(WaitlistEntry).where(
            WaitlistEntry.slot_id == slot_id,
            WaitlistEntry.status == "waiting",
        )
    ).all()
    for entry in waiting_entries:
        entry.status = new_status