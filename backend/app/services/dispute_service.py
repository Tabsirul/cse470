from datetime import datetime

from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session, aliased

from app.models.booking import Booking
from app.models.course import Course
from app.models.dispute import Dispute
from app.models.payment import Payment
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.schemas.dispute import DisputeResolveRequest, DisputeStatusUpdate
from app.services import payment_gateway
from app.services.errors import ConflictError, NotFoundError
from app.services.payment_rules import next_status, split_payment


def _fetch_attendance_proof(db: Session, booking: Booking, slot: SessionSlot) -> dict:
    """
    Checks for QR attendance proof (Feature 11) if the attendances table exists.
    Matches the merged attendances schema (slot_id, user_id, checked_in_at).
    """
    inspector = inspect(db.get_bind())
    if not inspector.has_table("attendances"):
        return {
            "available": False,
            "status": "unavailable",
            "note": "No QR attendance module recorded for this session yet.",
            "checked_in_at": None,
        }

    columns = {col["name"] for col in inspector.get_columns("attendances")}

    if {"slot_id", "user_id"}.issubset(columns):
        rows = db.execute(
            text(
                "SELECT user_id, checked_in_at FROM attendances "
                "WHERE slot_id = :slot_id AND user_id IN (:student_id, :tutor_id) "
                "ORDER BY checked_in_at DESC"
            ),
            {
                "slot_id": slot.id,
                "student_id": booking.student_id,
                "tutor_id": slot.tutor_id,
            },
        ).mappings().all()

        if not rows:
            return {
                "available": False,
                "status": "missing",
                "note": "No QR check-in record was logged for this session.",
                "checked_in_at": None,
            }

        checked_in_ids = {r["user_id"] for r in rows}
        student_in = booking.student_id in checked_in_ids
        tutor_in = slot.tutor_id in checked_in_ids

        if student_in and tutor_in:
            note = "QR check-in verified for both student and tutor."
        elif student_in:
            note = "QR check-in verified for student (no tutor check-in recorded)."
        else:
            note = "QR check-in verified for tutor (no student check-in recorded)."

        return {
            "available": True,
            "status": "verified",
            "note": note,
            "checked_in_at": rows[0].get("checked_in_at"),
        }

    if "booking_id" in columns:
        row = db.execute(
            text(
                "SELECT * FROM attendances WHERE booking_id = :booking_id "
                "ORDER BY id DESC LIMIT 1"
            ),
            {"booking_id": booking.id},
        ).mappings().first()
        if not row:
            return {
                "available": False,
                "status": "missing",
                "note": "No QR check-in record was logged for this booking.",
                "checked_in_at": None,
            }
        checked_in_at = row.get("checked_in_at") or row.get("verified_at") or row.get("created_at")
        status = row.get("status", "verified")
        return {
            "available": True,
            "status": str(status),
            "note": f"Attendance record found (status: {status}).",
            "checked_in_at": checked_in_at,
        }

    return {
        "available": False,
        "status": "unavailable",
        "note": "Attendance table schema does not match booking or slot lookup.",
        "checked_in_at": None,
    }



def _build_system_logs(
    dispute: Dispute,
    booking: Booking,
    slot: SessionSlot,
    payment: Payment | None,
    attendance_proof: dict,
    reporter_name: str,
    resolver_name: str | None,
) -> list[dict]:
    logs = [
        {
            "timestamp": slot.created_at,
            "event": "Session Slot Created",
            "detail": f"Slot #{slot.id} scheduled for {slot.starts_at.strftime('%Y-%m-%d %H:%M')} "
                      f"({slot.duration_minutes} mins, BDT {slot.price}, status: {slot.status}).",
        },
        {
            "timestamp": booking.created_at,
            "event": "Booking Recorded",
            "detail": f"Booking #{booking.id} created (current status: {booking.status}).",
        },
    ]

    if payment:
        logs.append(
            {
                "timestamp": payment.created_at,
                "event": "Escrow Payment Captured",
                "detail": f"BDT {payment.amount} via {payment.method} (****{payment.account_last4}), "
                          f"ref {payment.reference}. Current status: {payment.status}.",
            }
        )
        if payment.status == "refunded" and payment.refund_reference:
            logs.append(
                {
                    "timestamp": payment.updated_at,
                    "event": "Payment Refunded",
                    "detail": f"Refund reference: {payment.refund_reference}.",
                }
            )
        elif payment.status == "released":
            logs.append(
                {
                    "timestamp": payment.updated_at,
                    "event": "Escrow Released to Tutor",
                    "detail": f"Tutor payout: BDT {payment.tutor_amount}, platform fee: BDT {payment.platform_fee}.",
                }
            )
    else:
        logs.append(
            {
                "timestamp": None,
                "event": "Payment Status",
                "detail": "No escrow payment record found for this booking.",
            }
        )

    logs.append(
        {
            "timestamp": attendance_proof["checked_in_at"],
            "event": "Attendance Verification",
            "detail": attendance_proof["note"],
        }
    )

    logs.append(
        {
            "timestamp": dispute.created_at,
            "event": "Dispute Filed",
            "detail": f"Reported by {reporter_name} as '{dispute.issue_type}'.",
        }
    )

    if dispute.resolved_at:
        logs.append(
            {
                "timestamp": dispute.resolved_at,
                "event": "Dispute Resolved",
                "detail": f"Action '{dispute.resolution_action}' applied by {resolver_name or 'Admin'}.",
            }
        )

    return logs


def _dispute_base_query():
    reporter = aliased(User)
    student = aliased(User)
    tutor = aliased(User)
    resolver = aliased(User)

    return (
        select(
            Dispute,
            Booking,
            SessionSlot,
            Course,
            reporter,
            student,
            tutor,
            resolver,
        )
        .join(Booking, Booking.id == Dispute.booking_id)
        .join(SessionSlot, SessionSlot.id == Booking.slot_id)
        .join(Course, Course.id == SessionSlot.course_id)
        .join(reporter, reporter.id == Dispute.reporter_id)
        .join(student, student.id == Booking.student_id)
        .join(tutor, tutor.id == SessionSlot.tutor_id)
        .outerjoin(resolver, resolver.id == Dispute.resolved_by)
    )


def _latest_payment_for_booking(db: Session, booking_id: int) -> Payment | None:
    return db.scalar(
        select(Payment)
        .where(Payment.booking_id == booking_id)
        .order_by(Payment.id.desc())
    )


def _serialize_summary(
    dispute: Dispute,
    course: Course,
    reporter: User,
    student: User,
    tutor: User,
    payment: Payment | None,
) -> dict:
    return {
        "id": dispute.id,
        "booking_id": dispute.booking_id,
        "course_code": course.code,
        "issue_type": dispute.issue_type,
        "status": dispute.status,
        "reporter_name": reporter.name,
        "reporter_role": reporter.role,
        "student_name": student.name,
        "tutor_name": tutor.name,
        "payment_amount": payment.amount if payment else None,
        "payment_status": payment.status if payment else None,
        "resolution_action": dispute.resolution_action,
        "created_at": dispute.created_at,
        "resolved_at": dispute.resolved_at,
    }


def list_disputes(db: Session, status_filter: str | None = None) -> list[dict]:
    query = _dispute_base_query().order_by(Dispute.created_at.desc())
    if status_filter:
        query = query.where(Dispute.status == status_filter)

    rows = db.execute(query).all()
    results = []
    for dispute, booking, _slot, course, reporter, student, tutor, _resolver in rows:
        payment = _latest_payment_for_booking(db, booking.id)
        results.append(_serialize_summary(dispute, course, reporter, student, tutor, payment))
    return results


def get_dispute_detail(db: Session, dispute_id: int) -> dict:
    row = db.execute(_dispute_base_query().where(Dispute.id == dispute_id)).first()
    if not row:
        raise NotFoundError(f"Dispute #{dispute_id} not found")

    dispute, booking, slot, course, reporter, student, tutor, resolver = row
    payment = _latest_payment_for_booking(db, booking.id)
    attendance_proof = _fetch_attendance_proof(db, booking, slot)

    summary = _serialize_summary(dispute, course, reporter, student, tutor, payment)
    return {
        **summary,
        "description": dispute.description,
        "course_title": course.title,
        "booking_status": booking.status,
        "slot_status": slot.status,
        "starts_at": slot.starts_at,
        "duration_minutes": slot.duration_minutes,
        "admin_notes": dispute.admin_notes,
        "resolved_by_name": resolver.name if resolver else None,
        "payment": (
            {
                "payment_id": payment.id,
                "amount": payment.amount,
                "status": payment.status,
                "method": payment.method,
                "account_last4": payment.account_last4,
                "reference": payment.reference,
                "refund_reference": payment.refund_reference,
                "tutor_amount": payment.tutor_amount,
                "platform_fee": payment.platform_fee,
                "created_at": payment.created_at,
                "updated_at": payment.updated_at,
            }
            if payment
            else None
        ),
        "attendance_proof": attendance_proof,
        "system_logs": _build_system_logs(
            dispute,
            booking,
            slot,
            payment,
            attendance_proof,
            reporter.name,
            resolver.name if resolver else None,
        ),
    }


def update_dispute_status(
    db: Session, dispute_id: int, payload: DisputeStatusUpdate
) -> dict:
    dispute = db.scalar(
        select(Dispute).where(Dispute.id == dispute_id).with_for_update()
    )
    if not dispute:
        raise NotFoundError(f"Dispute #{dispute_id} not found")
    if dispute.status == "resolved":
        raise ConflictError("Resolved disputes cannot be moved back to an open status.")

    dispute.status = payload.status
    if payload.admin_notes is not None:
        dispute.admin_notes = payload.admin_notes
    db.commit()
    return get_dispute_detail(db, dispute_id)


def resolve_dispute(
    db: Session, dispute_id: int, payload: DisputeResolveRequest, admin: User
) -> dict:
    dispute = db.scalar(
        select(Dispute).where(Dispute.id == dispute_id).with_for_update()
    )
    if not dispute:
        raise NotFoundError(f"Dispute #{dispute_id} not found")
    if dispute.status == "resolved":
        raise ConflictError("This dispute has already been resolved.")

    booking = db.scalar(
        select(Booking).where(Booking.id == dispute.booking_id).with_for_update()
    )
    if not booking:
        raise NotFoundError(f"Booking #{dispute.booking_id} not found")

    payment = db.scalar(
        select(Payment)
        .where(Payment.booking_id == booking.id)
        .order_by(Payment.id.desc())
        .with_for_update()
    )

    action = payload.resolution_action

    if action in ("refund_student", "no_show_refund"):
        if payment is None:
            raise ConflictError("No payment exists for this booking to refund.")
        if payment.status == "refunded":
            raise ConflictError("This payment has already been refunded.")

        payment.refund_reference = payment_gateway.refund(payment.reference)
        if payment.status == "held":
            payment.status = next_status(payment.status, "refund")
        else:
            # Post-release clawback refund decided by admin arbitration
            payment.status = "refunded"
            payment.tutor_amount = 0
            payment.platform_fee = 0
        booking.status = "cancelled"

    elif action == "release_payment":
        if payment is None:
            raise ConflictError("No payment exists for this booking to release.")
        if payment.status != "held":
            raise ConflictError(
                f"Cannot release payment with current status '{payment.status}'."
            )

        tutor_amount, fee = split_payment(payment.amount)
        payment.tutor_amount = tutor_amount
        payment.platform_fee = fee
        payment.status = next_status(payment.status, "release")

    elif action == "dismiss":
        # No financial or booking state change
        pass

    dispute.status = "resolved"
    dispute.resolution_action = action
    dispute.admin_notes = payload.admin_notes
    dispute.resolved_by = admin.id
    dispute.resolved_at = datetime.now()

    db.commit()
    return get_dispute_detail(db, dispute_id)