"""F19 rules with no database: turn booking records into chart data."""

from collections import Counter

from app.models.analytics import BookingRecord
from app.services.payment_rules import split_payment


def hour_label(hour: int) -> str:
    """9 -> "9 AM - 10 AM", 13 -> "1 PM - 2 PM"."""

    def clock(h: int) -> str:
        h = h % 24
        suffix = "AM" if h < 12 else "PM"
        return f"{h % 12 or 12} {suffix}"

    return f"{clock(hour)} - {clock(hour + 1)}"


def subject_demand(records: list[BookingRecord]) -> list[dict]:
    """Bookings per course, most booked first."""
    counts = Counter(r.course_code for r in records)
    return [
        {"label": code, "count": count}
        for code, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]


def peak_hours(records: list[BookingRecord]) -> list[dict]:
    """Bookings per hour of the day, busiest first (hours with no bookings left out)."""
    counts = Counter(r.starts_at.hour for r in records)
    return [
        {"label": hour_label(hour), "count": count}
        for hour, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]


def monthly_trend(records: list[BookingRecord]) -> list[dict]:
    """Bookings per month, oldest month first, e.g. "2026-11"."""
    counts = Counter(r.starts_at.strftime("%Y-%m") for r in records)
    return [{"label": month, "count": counts[month]} for month in sorted(counts)]


def tutor_earnings(records: list[BookingRecord]) -> list[dict]:
    """Per tutor: money already paid out and money still held. Highest total first."""
    tutors: dict[int, dict] = {}
    for r in records:
        if r.payment_status not in ("held", "released"):
            continue
        row = tutors.setdefault(
            r.tutor_id,
            {"tutor_id": r.tutor_id, "tutor_name": r.tutor_name, "released": 0, "pending": 0},
        )
        if r.payment_status == "released":
            row["released"] += r.tutor_amount or 0
        else:  # held: what the tutor WILL get once the session is done
            row["pending"] += split_payment(r.amount)[0]
    rows = [{**row, "total": row["released"] + row["pending"]} for row in tutors.values()]
    return sorted(rows, key=lambda row: (-row["total"], row["tutor_name"].lower()))


def totals(records: list[BookingRecord]) -> dict:
    """The headline numbers at the top of the page."""
    paid = [r for r in records if r.payment_status in ("held", "released")]
    return {
        "bookings": len(records),
        "completed_sessions": len({r.slot_id for r in records if r.slot_status == "completed"}),
        "money_paid": sum(r.amount for r in paid),
        "paid_to_tutors": sum(r.tutor_amount or 0 for r in paid if r.payment_status == "released"),
    }


def build_report(records: list[BookingRecord]) -> dict:
    return {
        "totals": totals(records),
        "subject_demand": subject_demand(records),
        "peak_hours": peak_hours(records),
        "monthly_trend": monthly_trend(records),
        "tutor_earnings": tutor_earnings(records),
    }
