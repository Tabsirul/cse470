from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class DisputeStatusUpdate(BaseModel):
    status: Literal["reviewing", "escalated"]
    admin_notes: str | None = Field(default=None, max_length=1000)


class DisputeResolveRequest(BaseModel):
    resolution_action: Literal[
        "refund_student",
        "no_show_refund",
        "release_payment",
        "dismiss",
    ]
    admin_notes: str = Field(min_length=5, max_length=1000)


class SystemLogEntry(BaseModel):
    timestamp: datetime | None
    event: str
    detail: str


class AttendanceProofOut(BaseModel):
    available: bool
    status: str
    note: str
    checked_in_at: datetime | None = None


class PaymentSnapshotOut(BaseModel):
    payment_id: int
    amount: int
    status: str
    method: str
    account_last4: str
    reference: str
    refund_reference: str | None = None
    tutor_amount: int | None = None
    platform_fee: int | None = None
    created_at: datetime
    updated_at: datetime


class DisputeListItemOut(BaseModel):
    id: int
    booking_id: int
    course_code: str
    issue_type: str
    status: str
    reporter_name: str
    reporter_role: str
    student_name: str
    tutor_name: str
    payment_amount: int | None = None
    payment_status: str | None = None
    resolution_action: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None


class DisputeDetailOut(DisputeListItemOut):
    description: str
    course_title: str
    booking_status: str
    slot_status: str
    starts_at: datetime
    duration_minutes: int
    admin_notes: str | None = None
    resolved_by_name: str | None = None
    payment: PaymentSnapshotOut | None = None
    attendance_proof: AttendanceProofOut
    system_logs: list[SystemLogEntry]