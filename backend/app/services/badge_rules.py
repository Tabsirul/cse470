"""F15 rules with no database: which badge a tutor earns in one course, and ranking."""

from dataclasses import dataclass

from app.models.badge import Badge

# highest tier first; a course gets the first tier whose every requirement is met
TIERS = (
    Badge("gold", "Gold", 3, min_points=3.7, min_sessions=10, min_rating=4.5, min_reviews=5),
    Badge("silver", "Silver", 2, min_points=3.3, min_sessions=5, min_rating=4.0, min_reviews=3),
    Badge("bronze", "Bronze", 1, min_points=None, min_sessions=1, min_rating=None, min_reviews=0),
)


@dataclass
class CourseStats:
    """A tutor's numbers in ONE verified course."""

    tutor_id: int
    tutor_name: str
    course_code: str
    grade: str  # letter grade the tutor got in this course, e.g. "B+"
    points: float  # its grade point, e.g. 3.3
    rating: float | None  # average stars from this course's reviews, None if none yet
    review_count: int  # reviews of this course's sessions
    completed_sessions: int  # completed sessions of this course


def requirements(badge: Badge, stats: CourseStats) -> list[dict]:
    """Every requirement of one tier for one course, with the tutor's number and if it is met."""
    checks = []
    if badge.min_points is not None:
        checks.append(
            {
                "label": f"Course grade point of {badge.min_points} or more",
                "needed": str(badge.min_points),
                "current": f"{stats.points:.2f} ({stats.grade})",
                "met": stats.points >= badge.min_points,
            }
        )
    checks.append(
        {
            "label": f"At least {badge.min_sessions} completed session"
            + ("" if badge.min_sessions == 1 else "s"),
            "needed": str(badge.min_sessions),
            "current": str(stats.completed_sessions),
            "met": stats.completed_sessions >= badge.min_sessions,
        }
    )
    if badge.min_rating is not None:
        checks.append(
            {
                "label": f"Average rating of {badge.min_rating} or more",
                "needed": str(badge.min_rating),
                "current": "no reviews yet" if stats.rating is None else str(stats.rating),
                "met": stats.rating is not None and stats.rating >= badge.min_rating,
            }
        )
        checks.append(
            {
                "label": f"At least {badge.min_reviews} reviews",
                "needed": str(badge.min_reviews),
                "current": str(stats.review_count),
                "met": stats.review_count >= badge.min_reviews,
            }
        )
    return checks


def earned_badge(stats: CourseStats) -> Badge | None:
    """The highest tier whose requirements are all met in this course, or None."""
    for badge in TIERS:
        if all(check["met"] for check in requirements(badge, stats)):
            return badge
    return None


def next_badge(current: Badge | None) -> Badge | None:
    """The tier just above the current one, or None if the course is already Gold."""
    level = current.level if current else 0
    above = [badge for badge in TIERS if badge.level == level + 1]
    return above[0] if above else None


def rank_courses(all_stats: list[CourseStats]) -> list[tuple[CourseStats, Badge | None]]:
    """Leaderboard order: badge tier, then rating, then completed sessions, then reviews."""
    pairs = [(stats, earned_badge(stats)) for stats in all_stats]
    return sorted(
        pairs,
        key=lambda pair: (
            -(pair[1].level if pair[1] else 0),
            -(pair[0].rating if pair[0].rating is not None else -1),
            -pair[0].completed_sessions,
            -pair[0].review_count,
            pair[0].tutor_name.lower(),
            pair[0].course_code,
        ),
    )
