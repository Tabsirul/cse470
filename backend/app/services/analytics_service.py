"""F19: learning trend analytics for admins, worked out from current data every time."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.analytics import BookingRecord
from app.models.booking import Booking
from app.models.course import Course
from app.models.payment import Payment
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.services.analytics_rules import build_report


def _records(db: Session) -> list[BookingRecord]:
    """Every active booking (not cancelled, session not cancelled) with its payment."""
    rows = db.execute(
        select(
            SessionSlot.id,
            Course.code,
            User.id,
            User.name,
            SessionSlot.starts_at,
            SessionSlot.status,
            Payment.status,
            Payment.amount,
            Payment.tutor_amount,
        )
        .select_from(Booking)
        .join(SessionSlot, SessionSlot.id == Booking.slot_id)
        .join(Course, Course.id == SessionSlot.course_id)
        .join(User, User.id == SessionSlot.tutor_id)
        .outerjoin(
            Payment,
            (Payment.booking_id == Booking.id) & Payment.status.in_(["held", "released"]),
        )
        .where(Booking.status == "booked", SessionSlot.status != "cancelled")
    ).all()
    return [
        BookingRecord(
            slot_id=slot_id,
            course_code=code,
            tutor_id=tutor_id,
            tutor_name=tutor_name,
            starts_at=starts_at,
            slot_status=slot_status,
            payment_status=payment_status,
            amount=amount or 0,
            tutor_amount=tutor_amount,
        )
        for (
            slot_id,
            code,
            tutor_id,
            tutor_name,
            starts_at,
            slot_status,
            payment_status,
            amount,
            tutor_amount,
        ) in rows
    ]


def report(db: Session) -> dict:
    return build_report(_records(db))
