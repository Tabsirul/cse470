from dataclasses import dataclass


@dataclass(frozen=True)
class Badge:
    """A badge tier (F15). A tutor earns one badge for EACH verified course.

    Badges are not stored in the database: they are worked out from the tutor's
    current numbers in that course every time they are needed, so they are always
    up to date.
    """

    tier: str  # gold / silver / bronze
    label: str  # shown to users, e.g. "Gold"
    level: int  # 3 = gold, 2 = silver, 1 = bronze; higher ranks first
    min_points: float | None  # lowest grade point in the course, or None if not needed
    min_sessions: int  # completed sessions of the course
    min_rating: float | None  # lowest average stars in the course, or None if not needed
    min_reviews: int  # how many reviews of the course that rating must come from
