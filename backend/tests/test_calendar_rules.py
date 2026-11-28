from datetime import datetime

from app.services.calendar_rules import (
    build_calendar,
    build_event,
    escape_text,
    fold_line,
    format_local,
)

START = datetime(2026, 11, 10, 15, 0)
STAMP = datetime(2026, 11, 9, 12, 0)


def event(**changes):
    base = dict(
        slot_id=7,
        title="CSE470 tutoring session",
        description="Tutor: Demo Tutor",
        starts_at=START,
        duration_minutes=90,
        stamp=STAMP,
    )
    base.update(changes)
    return build_event(**base)


# ---------- small helpers ----------

def test_format_local():
    assert format_local(START) == "20261110T150000"


def test_escape_text():
    assert escape_text("a,b;c") == "a\\,b\\;c"
    assert escape_text("line1\nline2") == "line1\\nline2"
    assert escape_text("back\\slash") == "back\\\\slash"


def test_short_line_is_not_folded():
    assert fold_line("SUMMARY:Hello") == "SUMMARY:Hello"


def test_long_line_is_folded_under_75_bytes():
    folded = fold_line("DESCRIPTION:" + "x" * 200)
    for part in folded.split("\r\n"):
        assert len(part.encode("utf-8")) <= 75
    assert folded.replace("\r\n ", "") == "DESCRIPTION:" + "x" * 200


def test_folding_does_not_split_a_multibyte_letter():
    line = "SUMMARY:" + "র" * 60
    folded = fold_line(line)
    for part in folded.split("\r\n"):
        assert len(part.encode("utf-8")) <= 75
    assert folded.replace("\r\n ", "") == line


# ---------- one event ----------

def test_event_has_the_right_times():
    lines = event()
    assert "DTSTART;TZID=Asia/Dhaka:20261110T150000" in lines
    assert "DTEND;TZID=Asia/Dhaka:20261110T163000" in lines


def test_event_stamp_is_in_utc():
    assert "DTSTAMP:20261109T120000Z" in event()


def test_event_uid_is_stable_for_the_same_session():
    assert "UID:session-7@studybuddy.local" in event()
    assert event() == event()


def test_event_uid_is_different_for_another_session():
    assert "UID:session-8@studybuddy.local" in event(slot_id=8)


def test_normal_event_is_confirmed_with_sequence_0():
    lines = event()
    assert "STATUS:CONFIRMED" in lines
    assert "SEQUENCE:0" in lines


def test_cancelled_event_keeps_the_uid_but_says_cancelled():
    lines = event(cancelled=True)
    assert "UID:session-7@studybuddy.local" in lines
    assert "STATUS:CANCELLED" in lines
    assert "SEQUENCE:1" in lines
    assert "SUMMARY:Cancelled: CSE470 tutoring session" in lines


def test_event_is_wrapped_correctly():
    lines = event()
    assert lines[0] == "BEGIN:VEVENT"
    assert lines[-1] == "END:VEVENT"


def test_event_escapes_the_title():
    assert "SUMMARY:Math\\, part 2" in event(title="Math, part 2")


# ---------- the whole calendar ----------

def test_calendar_is_wrapped_and_uses_crlf():
    text = build_calendar([event()])
    assert text.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n")
    assert text.endswith("END:VCALENDAR\r\n")
    assert text.count("BEGIN:VEVENT") == 1


def test_calendar_with_no_events_is_still_valid():
    text = build_calendar([])
    assert "BEGIN:VCALENDAR" in text
    assert "BEGIN:VEVENT" not in text


def test_calendar_holds_every_event():
    text = build_calendar([event(slot_id=1), event(slot_id=2), event(slot_id=3)])
    assert text.count("BEGIN:VEVENT") == 3
    assert text.count("END:VEVENT") == 3


def test_calendar_declares_the_dhaka_time_zone():
    assert "TZID:Asia/Dhaka" in build_calendar([])