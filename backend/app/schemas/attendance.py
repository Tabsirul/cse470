from datetime import datetime

from pydantic import BaseModel, Field


class OpenCheckInRequest(BaseModel):
    # address of the website, so the QR code can contain a link to it
    site: str = Field(pattern=r"^https?://[^\s/?#]+$", max_length=200)


class CheckInRequest(BaseModel):
    code: str = Field(min_length=1, max_length=40)


class QRCode(BaseModel):
    code: str
    link: str
    image: str  # the QR picture, as a data: address


class Attendee(BaseModel):
    name: str
    checked_in_at: datetime | None


class AttendanceSession(BaseModel):
    slot_id: int
    course_code: str
    tutor_name: str
    starts_at: datetime
    duration_minutes: int
    window: str  # early / open / closed
    tutor_checked_in_at: datetime | None
    my_checked_in_at: datetime | None
    students: list[Attendee]  # filled for the tutor only
    verified: bool


class AttendanceOverview(BaseModel):
    verified_sessions: int
    verified_hours: float
    sessions: list[AttendanceSession]
