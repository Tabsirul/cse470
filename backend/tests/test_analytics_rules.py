from datetime import datetime

from app.models.analytics import BookingRecord
from app.services.analytics_rules import (
    build_report,
    hour_label,
    monthly_trend,
    peak_hours,
    subject_demand,
    totals,
    tutor_earnings,
)


def record(code="CSE470", when=datetime(2026, 11, 3, 9), slot_id=1, tutor_id=1, tutor="Tina",
           slot_status="open", payment=None, amount=0, tutor_amount=None):
    return BookingRecord(slot_id, code, tutor_id, tutor, when, slot_status, payment, amount, tutor_amount)


# ---------- hour_label ----------

def test_hour_labels():
    assert hour_label(9) == "9 AM - 10 AM"
    assert hour_label(11) == "11 AM - 12 PM"
    assert hour_label(13) == "1 PM - 2 PM"
    assert hour_label(0) == "12 AM - 1 AM"
    assert hour_label(23) == "11 PM - 12 AM"


# ---------- subject_demand ----------

def test_subject_demand_most_booked_first():
    rows = [record("CSE220"), record("CSE470"), record("CSE470"), record("CSE110")]
    assert subject_demand(rows) == [
        {"label": "CSE470", "count": 2},
        {"label": "CSE110", "count": 1},
        {"label": "CSE220", "count": 1},
    ]


def test_empty_data_gives_empty_charts():
    report = build_report([])
    assert report["subject_demand"] == [] and report["peak_hours"] == []
    assert report["monthly_trend"] == [] and report["tutor_earnings"] == []
    assert report["totals"] == {"bookings": 0, "completed_sessions": 0, "money_paid": 0, "paid_to_tutors": 0}


# ---------- peak_hours ----------

def test_peak_hours_busiest_first():
    rows = [
        record(when=datetime(2026, 11, 3, 15, 30)),
        record(when=datetime(2026, 11, 4, 15)),
        record(when=datetime(2026, 11, 5, 9)),
    ]
    assert peak_hours(rows) == [
        {"label": "3 PM - 4 PM", "count": 2},
        {"label": "9 AM - 10 AM", "count": 1},
    ]


# ---------- monthly_trend ----------

def test_monthly_trend_oldest_first():
    rows = [
        record(when=datetime(2026, 12, 1, 9)),
        record(when=datetime(2026, 10, 5, 9)),
        record(when=datetime(2026, 12, 9, 9)),
    ]
    assert monthly_trend(rows) == [
        {"label": "2026-10", "count": 1},
        {"label": "2026-12", "count": 2},
    ]


# ---------- tutor_earnings ----------

def test_tutor_earnings_released_and_pending():
    rows = [
        record(tutor_id=1, tutor="Tina", payment="released", amount=500, tutor_amount=450),
        record(tutor_id=1, tutor="Tina", payment="held", amount=300),  # will get 270
        record(tutor_id=2, tutor="Rafi", payment="released", amount=1000, tutor_amount=900),
        record(tutor_id=3, tutor="Unpaid"),  # no payment: not listed
    ]
    assert tutor_earnings(rows) == [
        {"tutor_id": 2, "tutor_name": "Rafi", "released": 900, "pending": 0, "total": 900},
        {"tutor_id": 1, "tutor_name": "Tina", "released": 450, "pending": 270, "total": 720},
    ]


# ---------- totals ----------

def test_totals_count_each_completed_session_once():
    rows = [
        record(slot_id=1, slot_status="completed", payment="released", amount=200, tutor_amount=180),
        record(slot_id=1, slot_status="completed", payment="released", amount=200, tutor_amount=180),
        record(slot_id=2, payment="held", amount=300),
        record(slot_id=3),
    ]
    assert totals(rows) == {
        "bookings": 4,
        "completed_sessions": 1,
        "money_paid": 700,
        "paid_to_tutors": 360,
    }
