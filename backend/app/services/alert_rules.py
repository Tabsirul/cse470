from datetime import datetime, timedelta
import re


def normalize_phone_number(raw: str | None) -> str | None:
    """Clean a phone string into E.164 format (defaults BD 01XXXXXXXXX to +880)."""
    if not raw or not raw.strip():
        return None
    cleaned = re.sub(r"[\s\-()]+", "", raw.strip())
    if re.fullmatch(r"01\d{9}", cleaned):
        return f"+88{cleaned}"
    if re.fullmatch(r"8801\d{9}", cleaned):
        return f"+{cleaned}"
    if re.fullmatch(r"\+\d{8,15}", cleaned):
        return cleaned
    raise ValueError(
        "Enter a valid phone number in E.164 format (e.g. +8801712345678) or 11-digit BD format (01712345678)."
    )


def is_within_reminder_window(
    starts_at: datetime,
    now: datetime,
    lead_minutes: int,
) -> bool:
    """True when a future session starts between now and now + lead_minutes."""
    if starts_at <= now:
        return False
    return starts_at <= now + timedelta(minutes=lead_minutes)


def format_session_time(starts_at: datetime) -> str:
    return starts_at.strftime("%b %d, %Y at %I:%M %p")


def build_reminder_copy(
    role: str,
    course_code: str,
    starts_at: datetime,
    counterpart_name: str,
    minutes_until: int,
) -> tuple[str, str]:
    when = format_session_time(starts_at)
    mins = max(1, minutes_until)
    if role == "tutor":
        title = f"Upcoming {course_code} tutoring session in ~{mins} min"
        message = (
            f"Reminder: Your {course_code} tutoring session starts on {when} "
            f"(in about {mins} minutes). Please be ready for your students."
        )
    else:
        title = f"Upcoming {course_code} session in ~{mins} min"
        message = (
            f"Reminder: Your {course_code} session with {counterpart_name} starts on {when} "
            f"(in about {mins} minutes)."
        )
    return title, message