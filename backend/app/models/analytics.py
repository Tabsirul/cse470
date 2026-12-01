from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BookingRecord:
    """One student booking, with what F19 needs to know about it (F19 analytics).

    Analytics are not stored in the database: they are worked out from the
    existing bookings, sessions and payments every time the page opens.
    """

    slot_id: int
    course_code: str  # e.g. CSE470
    tutor_id: int
    tutor_name: str
    starts_at: datetime  # when the session starts
    slot_status: str  # open / cancelled / completed
    payment_status: str | None  # held / released, or None if not paid
    amount: int  # taka the student paid (0 if not paid)
    tutor_amount: int | None  # tutor's share, filled when the payment is released
