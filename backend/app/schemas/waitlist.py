from datetime import datetime

from pydantic import BaseModel


class WaitlistSlotInfo(BaseModel):
    slot_id: int
    course_code: str
    tutor_name: str
    starts_at: datetime
    duration_minutes: int
    capacity: int
    price: int
    status: str


class WaitlistEntryResponse(BaseModel):
    entry_id: int
    slot_id: int
    student_id: int
    student_name: str
    status: str
    position: int | None = None
    queue_size: int
    created_at: datetime
    promoted_at: datetime | None = None
    slot: WaitlistSlotInfo


class WaitlistQueueItem(BaseModel):
    entry_id: int
    student_id: int
    student_name: str
    student_email: str
    position: int
    status: str
    created_at: datetime


class SlotWaitlistResponse(BaseModel):
    slot_id: int
    course_code: str
    starts_at: datetime
    capacity: int
    booked_count: int
    queue_size: int
    entries: list[WaitlistQueueItem]