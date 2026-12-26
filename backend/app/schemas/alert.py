from datetime import datetime

from pydantic import BaseModel, Field


class AlertPreferenceUpdate(BaseModel):
    phone_number: str | None = Field(default=None, max_length=30)
    sms_enabled: bool = True
    reminder_minutes_before: int = Field(default=60, ge=5, le=1440)
    notify_booking_events: bool = True
    notify_waitlist_events: bool = True
    notify_session_reminders: bool = True


class AlertPreferenceResponse(BaseModel):
    user_id: int
    phone_number: str | None
    sms_enabled: bool
    reminder_minutes_before: int
    notify_booking_events: bool
    notify_waitlist_events: bool
    notify_session_reminders: bool
    twilio_configured: bool
    updated_at: datetime | None = None


class AlertResponse(BaseModel):
    id: int
    user_id: int
    slot_id: int | None
    booking_id: int | None
    event_type: str
    title: str
    message: str
    channel: str
    delivery_status: str
    recipient_phone: str | None
    twilio_sid: str | None
    error_detail: str | None
    is_read: bool
    scheduled_for: datetime | None
    created_at: datetime


class AlertInboxResponse(BaseModel):
    unread_count: int
    twilio_configured: bool
    alerts: list[AlertResponse]


class ReminderDispatchResponse(BaseModel):
    checked_at: datetime
    dispatched_count: int
    alerts: list[AlertResponse]