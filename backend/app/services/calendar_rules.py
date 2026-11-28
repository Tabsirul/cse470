from datetime import datetime, timedelta

PRODID = "-//StudyBuddy//Campus Peer Tutoring//EN"

TIMEZONE_BLOCK = [
    "BEGIN:VTIMEZONE",
    "TZID:Asia/Dhaka",
    "BEGIN:STANDARD",
    "DTSTART:19700101T000000",
    "TZOFFSETFROM:+0600",
    "TZOFFSETTO:+0600",
    "TZNAME:+06",
    "END:STANDARD",
    "END:VTIMEZONE",
]


def escape_text(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def format_local(value: datetime) -> str:
    return value.strftime("%Y%m%dT%H%M%S")


def format_utc(value: datetime) -> str:
    return value.strftime("%Y%m%dT%H%M%SZ")


def fold_line(line: str) -> str:
    pieces, current, size = [], "", 0
    for char in line:
        width = len(char.encode("utf-8"))
        if size + width > 75:
            pieces.append(current)
            current, size = " " + char, 1 + width
        else:
            current += char
            size += width
    pieces.append(current)
    return "\r\n".join(pieces)


def build_event(
    slot_id: int,
    title: str,
    description: str,
    starts_at: datetime,
    duration_minutes: int,
    stamp: datetime,
    cancelled: bool = False,
) -> list[str]:
    ends_at = starts_at + timedelta(minutes=duration_minutes)
    if cancelled:
        title = f"Cancelled: {title}"
    return [
        "BEGIN:VEVENT",
        f"UID:session-{slot_id}@studybuddy.local",
        f"DTSTAMP:{format_utc(stamp)}",
        f"SEQUENCE:{1 if cancelled else 0}",
        f"STATUS:{'CANCELLED' if cancelled else 'CONFIRMED'}",
        f"DTSTART;TZID=Asia/Dhaka:{format_local(starts_at)}",
        f"DTEND;TZID=Asia/Dhaka:{format_local(ends_at)}",
        f"SUMMARY:{escape_text(title)}",
        f"DESCRIPTION:{escape_text(description)}",
        "END:VEVENT",
    ]


def build_calendar(events: list[list[str]]) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", "CALSCALE:GREGORIAN"]
    lines += TIMEZONE_BLOCK
    for event in events:
        lines += event
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold_line(line) for line in lines) + "\r\n"