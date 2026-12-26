from datetime import datetime, timedelta
import pytest

from app.services.alert_rules import (
    build_reminder_copy,
    is_within_reminder_window,
    normalize_phone_number,
)


def test_normalize_bd_phone():
    assert normalize_phone_number("01712-345678") == "+8801712345678"
    assert normalize_phone_number("+8801712345678") == "+8801712345678"
    assert normalize_phone_number("") is None


def test_normalize_invalid_phone_raises():
    with pytest.raises(ValueError):
        normalize_phone_number("12345")


def test_reminder_window_boundaries():
    now = datetime(2026, 12, 26, 15, 0)
    assert is_within_reminder_window(now + timedelta(minutes=30), now, 60) is True
    assert is_within_reminder_window(now + timedelta(minutes=60), now, 60) is True
    assert is_within_reminder_window(now + timedelta(minutes=61), now, 60) is False
    assert is_within_reminder_window(now - timedelta(minutes=5), now, 60) is False


def test_build_reminder_copy():
    title, body = build_reminder_copy(
        "student", "CSE470", datetime(2026, 12, 26, 16, 0), "Rafiq", 30
    )
    assert "CSE470" in title
    assert "Rafiq" in body