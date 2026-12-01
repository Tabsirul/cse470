from pydantic import BaseModel


class BadgeTier(BaseModel):
    tier: str  # gold / silver / bronze
    label: str  # "Gold", "Silver" or "Bronze"


class Requirement(BaseModel):
    label: str
    needed: str
    current: str
    met: bool


class TutorBadgeEntry(BaseModel):
    """One tutor's badge in one course, as students see it (no grade)."""

    tutor_id: int
    tutor_name: str
    course_code: str  # e.g. CSE220
    badge: BadgeTier | None  # None = no badge in this course yet
    rating: float | None  # average stars from this course's reviews
    review_count: int
    completed_sessions: int  # completed sessions of this course


class LeaderboardEntry(TutorBadgeEntry):
    """One row of the admin leaderboard: one tutor in one course."""

    rank: int
    grade: str  # letter grade in this course, e.g. B+
    points: float  # its grade point, e.g. 3.3


class MyCourseBadge(TutorBadgeEntry):
    """A tutor's own badge in one of their verified courses."""

    grade: str
    points: float
    next_badge: BadgeTier | None  # None = already Gold in this course
    next_requirements: list[Requirement]  # what this course needs for next_badge


class MyBadgesResponse(BaseModel):
    """What a tutor sees about themselves: one badge per verified course."""

    tutor_id: int
    tutor_name: str
    courses: list[MyCourseBadge]
