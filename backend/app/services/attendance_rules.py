"""F11 rules: the session code, the check-in time window and verified contact hours."""

import hashlib
import hmac
from datetime import datetime, timedelta

EARLY_MINUTES = 15  # check-in opens this long before the session starts


def check_in_window(starts_at: datetime, duration_minutes: int, now: datetime) -> str:
    """'early', 'open' or 'closed'. Check-in closes when the session ends."""
    if now < starts_at - timedelta(minutes=EARLY_MINUTES):
        return "early"
    if now > starts_at + timedelta(minutes=duration_minutes):
        return "closed"
    return "open"


def window_problem(starts_at: datetime, duration_minutes: int, now: datetime) -> str | None:
    window = check_in_window(starts_at, duration_minutes, now)
    if window == "early":
        return f"Check-in opens {EARLY_MINUTES} minutes before the session starts"
    if window == "closed":
        return "Check-in is closed because the session has ended"
    return None


def make_code(secret: str, slot_id: int) -> str:
    """A code such as 12-9F3A61C2. It cannot be guessed without the server's secret key."""
    digest = hmac.new(secret.encode(), f"attendance:{slot_id}".encode(), hashlib.sha256)
    return f"{slot_id}-{digest.hexdigest()[:8].upper()}"


def read_code(secret: str, code: str) -> int | None:
    """The slot id inside a correct code, or None."""
    code = code.strip().upper()
    number, _, _ = code.partition("-")
    if not (number.isascii() and number.isdigit()) or len(number) > 9:
        return None
    slot_id = int(number)
    if not hmac.compare_digest(code.encode(), make_code(secret, slot_id).encode()):
        return None
    return slot_id


def verified_hours(minutes: list[int]) -> float:
    """Total contact hours for the durations of the verified sessions."""
    return round(sum(minutes) / 60, 2)
