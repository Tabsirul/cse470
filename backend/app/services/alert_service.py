from datetime import datetime
import logging

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models.alert import Alert, AlertPreference
from app.models.booking import Booking
from app.models.course import Course
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.models.waitlist import WaitlistEntry
from app.services.alert_rules import (
    build_reminder_copy,
    format_session_time,
    is_within_reminder_window,
    normalize_phone_number,
)
from app.services.errors import NotFoundError

logger = logging.getLogger(__name__)


def is_twilio_configured() -> bool:
    return bool(
        settings.twilio_account_sid
        and settings.twilio_auth_token
        and settings.twilio_from_number
    )


def _get_or_default_pref(db: Session, user_id: int) -> AlertPreference:
    pref = db.scalar(
        select(AlertPreference).where(AlertPreference.user_id == user_id)
    )
    if pref is not None:
        return pref
    return AlertPreference(
        user_id=user_id,
        phone_number=None,
        sms_enabled=True,
        reminder_minutes_before=60,
        notify_booking_events=True,
        notify_waitlist_events=True,
        notify_session_reminders=True,
    )


def _serialize_pref(pref: AlertPreference) -> dict:
    return {
        "user_id": pref.user_id,
        "phone_number": pref.phone_number,
        "sms_enabled": pref.sms_enabled,
        "reminder_minutes_before": pref.reminder_minutes_before,
        "notify_booking_events": pref.notify_booking_events,
        "notify_waitlist_events": pref.notify_waitlist_events,
        "notify_session_reminders": pref.notify_session_reminders,
        "twilio_configured": is_twilio_configured(),
        "updated_at": pref.updated_at,
    }


def _serialize_alert(alert: Alert) -> dict:
    return {
        "id": alert.id,
        "user_id": alert.user_id,
        "slot_id": alert.slot_id,
        "booking_id": alert.booking_id,
        "event_type": alert.event_type,
        "title": alert.title,
        "message": alert.message,
        "channel": alert.channel,
        "delivery_status": alert.delivery_status,
        "recipient_phone": alert.recipient_phone,
        "twilio_sid": alert.twilio_sid,
        "error_detail": alert.error_detail,
        "is_read": alert.is_read,
        "scheduled_for": alert.scheduled_for,
        "created_at": alert.created_at,
    }


def _send_via_twilio(
    to_number: str, body: str
) -> tuple[str, str, str | None, str | None]:
    """
    Returns (channel, delivery_status, twilio_sid, error_detail).
    Falls back cleanly when Twilio credentials or SDK are unavailable.
    """
    if not is_twilio_configured():
        return (
            "sms_simulated+in_app",
            "simulated",
            None,
            None,
        )

    try:
        from twilio.rest import Client
    except ImportError:
        logger.warning("twilio package is not installed; logging simulated alert.")
        return (
            "sms_simulated+in_app",
            "simulated",
            None,
            "twilio SDK not installed",
        )

    try:
        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        msg = client.messages.create(
            body=body,
            from_=settings.twilio_from_number,
            to=to_number,
        )
        return ("sms+in_app", "sent", msg.sid, None)
    except Exception as exc:
        logger.warning("Twilio SMS dispatch failed for %s: %s", to_number, exc)
        return ("sms+in_app", "failed_fallback", None, str(exc))


def _dispatch_alert(
    db: Session,
    user_id: int,
    event_type: str,
    title: str,
    message: str,
    *,
    slot_id: int | None = None,
    booking_id: int | None = None,
    scheduled_for: datetime | None = None,
    respect_category_toggle: bool = True,
) -> Alert | None:
    pref = _get_or_default_pref(db, user_id)

    if respect_category_toggle:
        if (
            event_type in ("booking_confirmed", "booking_cancelled", "session_cancelled", "session_completed")
            and not pref.notify_booking_events
        ):
            return None
        if event_type == "waitlist_promoted" and not pref.notify_waitlist_events:
            return None
        if event_type == "session_reminder" and not pref.notify_session_reminders:
            return None

    channel = "in_app"
    delivery_status = "in_app_only"
    twilio_sid = None
    error_detail = None
    recipient_phone = pref.phone_number if pref.sms_enabled else None

    if pref.sms_enabled and pref.phone_number:
        sms_body = f"[StudyBuddy] {title}: {message}"
        channel, delivery_status, twilio_sid, error_detail = _send_via_twilio(
            pref.phone_number, sms_body
        )

    alert = Alert(
        user_id=user_id,
        slot_id=slot_id,
        booking_id=booking_id,
        event_type=event_type,
        title=title,
        message=message,
        channel=channel,
        delivery_status=delivery_status,
        recipient_phone=recipient_phone,
        twilio_sid=twilio_sid,
        error_detail=error_detail,
        is_read=False,
        scheduled_for=scheduled_for,
    )
    db.add(alert)
    return alert


def _slot_context(db: Session, slot: SessionSlot) -> tuple[str, str]:
    course = db.get(Course, slot.course_id)
    tutor = db.get(User, slot.tutor_id)
    return (
        course.code if course else f"Course #{slot.course_id}",
        tutor.name if tutor else "Tutor",
    )


# ---------- Preferences & Inbox API ----------

def get_preferences(db: Session, user: User) -> dict:
    return _serialize_pref(_get_or_default_pref(db, user.id))


def update_preferences(db: Session, user: User, payload) -> dict:
    try:
        normalized_phone = normalize_phone_number(payload.phone_number)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    pref = db.scalar(
        select(AlertPreference).where(AlertPreference.user_id == user.id)
    )
    if pref is None:
        pref = AlertPreference(user_id=user.id)
        db.add(pref)

    pref.phone_number = normalized_phone
    pref.sms_enabled = payload.sms_enabled
    pref.reminder_minutes_before = payload.reminder_minutes_before
    pref.notify_booking_events = payload.notify_booking_events
    pref.notify_waitlist_events = payload.notify_waitlist_events
    pref.notify_session_reminders = payload.notify_session_reminders

    db.commit()
    db.refresh(pref)
    return _serialize_pref(pref)


def list_my_alerts(db: Session, user: User, limit: int = 50) -> dict:
    alerts = db.scalars(
        select(Alert)
        .where(Alert.user_id == user.id)
        .order_by(Alert.created_at.desc(), Alert.id.desc())
        .limit(limit)
    ).all()
    unread_count = (
        db.scalar(
            select(func.count()).where(
                Alert.user_id == user.id,
                Alert.is_read.is_(False),
            )
        )
        or 0
    )
    return {
        "unread_count": unread_count,
        "twilio_configured": is_twilio_configured(),
        "alerts": [_serialize_alert(a) for a in alerts],
    }


def mark_alert_read(db: Session, user: User, alert_id: int) -> dict:
    alert = db.get(Alert, alert_id)
    if alert is None or alert.user_id != user.id:
        raise NotFoundError("Alert not found")
    alert.is_read = True
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)


def mark_all_read(db: Session, user: User) -> dict:
    db.execute(
        update(Alert)
        .where(Alert.user_id == user.id, Alert.is_read.is_(False))
        .values(is_read=True)
    )
    db.commit()
    return list_my_alerts(db, user)


def send_test_alert(db: Session, user: User) -> dict:
    alert = _dispatch_alert(
        db,
        user.id,
        event_type="test_alert",
        title="StudyBuddy Test Alert",
        message=(
            f"Hi {user.name}, your StudyBuddy event alerts are active. "
            "You will receive automatic notifications for bookings, waitlist promotions, and upcoming sessions."
        ),
        respect_category_toggle=False,
    )
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)


# ---------- Event Hooks (called after booking/slot commits) ----------

def dispatch_booking_confirmed(db: Session, booking: Booking, slot: SessionSlot) -> None:
    try:
        course_code, tutor_name = _slot_context(db, slot)
        student = db.get(User, booking.student_id)
        student_name = student.name if student else "A student"
        when = format_session_time(slot.starts_at)

        _dispatch_alert(
            db,
            booking.student_id,
            event_type="booking_confirmed",
            title=f"Session booked: {course_code}",
            message=f"Your {course_code} session with {tutor_name} is confirmed for {when}.",
            slot_id=slot.id,
            booking_id=booking.id,
            scheduled_for=slot.starts_at,
        )
        _dispatch_alert(
            db,
            slot.tutor_id,
            event_type="booking_confirmed",
            title=f"New booking for {course_code}",
            message=f"{student_name} booked your {course_code} session scheduled for {when}.",
            slot_id=slot.id,
            booking_id=booking.id,
            scheduled_for=slot.starts_at,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to dispatch booking_confirmed alerts: %s", exc)


def dispatch_booking_cancelled(db: Session, booking: Booking, slot: SessionSlot) -> None:
    try:
        course_code, tutor_name = _slot_context(db, slot)
        student = db.get(User, booking.student_id)
        student_name = student.name if student else "A student"
        when = format_session_time(slot.starts_at)

        _dispatch_alert(
            db,
            booking.student_id,
            event_type="booking_cancelled",
            title=f"Booking cancelled: {course_code}",
            message=f"Your booking for {course_code} with {tutor_name} on {when} was cancelled.",
            slot_id=slot.id,
            booking_id=booking.id,
        )
        _dispatch_alert(
            db,
            slot.tutor_id,
            event_type="booking_cancelled",
            title=f"Student cancelled {course_code}",
            message=f"{student_name} cancelled their seat in your {course_code} session on {when}.",
            slot_id=slot.id,
            booking_id=booking.id,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to dispatch booking_cancelled alerts: %s", exc)


def dispatch_waitlist_promoted(
    db: Session, promoted_entry: WaitlistEntry, slot: SessionSlot
) -> None:
    try:
        course_code, tutor_name = _slot_context(db, slot)
        student = db.get(User, promoted_entry.student_id)
        student_name = student.name if student else "A waitlisted student"
        when = format_session_time(slot.starts_at)

        _dispatch_alert(
            db,
            promoted_entry.student_id,
            event_type="waitlist_promoted",
            title=f"Waitlist seat confirmed: {course_code}",
            message=(
                f"Good news! A seat opened up and you were automatically promoted into "
                f"{course_code} with {tutor_name} on {when}. Please complete payment in My Sessions."
            ),
            slot_id=slot.id,
            scheduled_for=slot.starts_at,
        )
        _dispatch_alert(
            db,
            slot.tutor_id,
            event_type="waitlist_promoted",
            title=f"Waitlist auto-filled: {course_code}",
            message=f"{student_name} was automatically promoted from the waitlist into your {course_code} session on {when}.",
            slot_id=slot.id,
            scheduled_for=slot.starts_at,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to dispatch waitlist_promoted alerts: %s", exc)


def dispatch_slot_cancelled(
    db: Session, slot: SessionSlot, affected_bookings: list[Booking]
) -> None:
    try:
        course_code, tutor_name = _slot_context(db, slot)
        when = format_session_time(slot.starts_at)
        for booking in affected_bookings:
            _dispatch_alert(
                db,
                booking.student_id,
                event_type="session_cancelled",
                title=f"Session cancelled by tutor: {course_code}",
                message=(
                    f"{tutor_name} cancelled the {course_code} session scheduled for {when}. "
                    "Any held payment has been refunded."
                ),
                slot_id=slot.id,
                booking_id=booking.id,
            )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to dispatch session_cancelled alerts: %s", exc)


def dispatch_slot_completed(db: Session, slot: SessionSlot) -> None:
    try:
        course_code, tutor_name = _slot_context(db, slot)
        bookings = db.scalars(
            select(Booking).where(
                Booking.slot_id == slot.id,
                Booking.status == "booked",
            )
        ).all()
        for booking in bookings:
            _dispatch_alert(
                db,
                booking.student_id,
                event_type="session_completed",
                title=f"Session completed: {course_code}",
                message=(
                    f"Your {course_code} session with {tutor_name} is marked completed. "
                    "You can now submit a review from Book a Session."
                ),
                slot_id=slot.id,
                booking_id=booking.id,
            )
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to dispatch session_completed alerts: %s", exc)


# ---------- Timestamp-Driven Upcoming Session Reminders ----------

def dispatch_due_session_reminders(
    db: Session,
    *,
    only_user_id: int | None = None,
    now: datetime | None = None,
) -> dict:
    """
    Scans open upcoming session slots and dispatches deduplicated reminders
    based on each participant's configured reminder_minutes_before threshold.
    """
    check_time = now or datetime.now()
    rows = db.execute(
        select(SessionSlot, Course.code, User.name)
        .join(Course, Course.id == SessionSlot.course_id)
        .join(User, User.id == SessionSlot.tutor_id)
        .where(
            SessionSlot.status == "open",
            SessionSlot.starts_at > check_time,
        )
    ).all()

    dispatched: list[Alert] = []

    for slot, course_code, tutor_name in rows:
        bookings = db.scalars(
            select(Booking).where(
                Booking.slot_id == slot.id,
                Booking.status == "booked",
            )
        ).all()
        if not bookings:
            continue

        minutes_until = int((slot.starts_at - check_time).total_seconds() // 60)

        # Build participant list: booked students + the session's tutor
        participants: list[tuple[int, str, int | None]] = [
            (b.student_id, "student", b.id) for b in bookings
        ]
        participants.append((slot.tutor_id, "tutor", None))

        for participant_id, role, booking_id in participants:
            if only_user_id is not None and participant_id != only_user_id:
                continue

            pref = _get_or_default_pref(db, participant_id)
            if not pref.notify_session_reminders:
                continue
            if not is_within_reminder_window(
                slot.starts_at, check_time, pref.reminder_minutes_before
            ):
                continue

            already_sent = db.scalar(
                select(Alert.id).where(
                    Alert.user_id == participant_id,
                    Alert.slot_id == slot.id,
                    Alert.event_type == "session_reminder",
                )
            )
            if already_sent is not None:
                continue

            title, message = build_reminder_copy(
                role=role,
                course_code=course_code,
                starts_at=slot.starts_at,
                counterpart_name=tutor_name,
                minutes_until=minutes_until,
            )
            alert = _dispatch_alert(
                db,
                participant_id,
                event_type="session_reminder",
                title=title,
                message=message,
                slot_id=slot.id,
                booking_id=booking_id,
                scheduled_for=slot.starts_at,
            )
            if alert is not None:
                dispatched.append(alert)

    if dispatched:
        db.commit()
        for alert in dispatched:
            db.refresh(alert)

    return {
        "checked_at": check_time,
        "dispatched_count": len(dispatched),
        "alerts": [_serialize_alert(a) for a in dispatched],
    }