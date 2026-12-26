from datetime import datetime, timedelta

from app.services import attendance_rules as rules

START = datetime(2026, 12, 26, 15, 0)
SECRET = "test-secret-key-for-attendance-tests"


def test_too_early():
    assert rules.check_in_window(START, 60, START - timedelta(minutes=16)) == "early"


def test_opens_15_minutes_before():
    assert rules.check_in_window(START, 60, START - timedelta(minutes=15)) == "open"


def test_open_until_the_end():
    assert rules.check_in_window(START, 60, START + timedelta(minutes=60)) == "open"


def test_closed_after_the_end():
    assert rules.check_in_window(START, 60, START + timedelta(minutes=61)) == "closed"


def test_no_problem_while_open():
    assert rules.window_problem(START, 60, START) is None


def test_code_round_trip():
    assert rules.read_code(SECRET, rules.make_code(SECRET, 12)) == 12


def test_code_ignores_case_and_spaces():
    code = rules.make_code(SECRET, 7).lower()
    assert rules.read_code(SECRET, f"  {code} ") == 7


def test_wrong_codes_are_rejected():
    code = rules.make_code(SECRET, 12)
    changed = "13" + code[2:]  # same signature, different session
    for bad in [changed, "12-00000000", "abc", "", "-", "999999999999-AAAA", "12-ÄÄ"]:
        assert rules.read_code(SECRET, bad) is None


def test_verified_hours():
    assert rules.verified_hours([60, 90]) == 2.5
    assert rules.verified_hours([]) == 0
