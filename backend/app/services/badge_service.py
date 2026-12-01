"""F15: one badge per verified course, worked out from current data every time."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.badge import Badge
from app.models.booking import Booking
from app.models.course import Course
from app.models.review import Review
from app.models.session_slot import SessionSlot
from app.models.tutor_course import TutorCourse
from app.models.user import User
from app.services import badge_rules as rules
from app.services.grade_rules import grade_points
from app.services.review_rules import average_rating


def _badge_info(badge: Badge | None) -> dict | None:
    return {"tier": badge.tier, "label": badge.label} if badge else None


def _collect(db: Session, tutor_id: int | None = None) -> list[rules.CourseStats]:
    """The numbers of every verified course (of one tutor, or of all tutors)."""
    # approved course claims (F17): which tutor is verified for which course, and the grade
    claims = (
        select(TutorCourse.tutor_id, User.name, TutorCourse.course_id, Course.code, TutorCourse.claimed_grade)
        .join(User, User.id == TutorCourse.tutor_id)
        .join(Course, Course.id == TutorCourse.course_id)
        .where(TutorCourse.status == "approved", User.role == "tutor")
        .order_by(Course.code)
    )
    if tutor_id is not None:
        claims = claims.where(TutorCourse.tutor_id == tutor_id)
    rows = db.execute(claims).all()
    if not rows:
        return []
    tutor_ids = list({row[0] for row in rows})

    # completed sessions (F5), counted per tutor AND course
    sessions = {
        (tid, cid): count
        for tid, cid, count in db.execute(
            select(SessionSlot.tutor_id, SessionSlot.course_id, func.count(SessionSlot.id))
            .where(SessionSlot.tutor_id.in_(tutor_ids), SessionSlot.status == "completed")
            .group_by(SessionSlot.tutor_id, SessionSlot.course_id)
        ).all()
    }

    # ratings (F13): a review belongs to the course of the session it was given for
    ratings: dict[tuple[int, int], list[int]] = {}
    for tid, cid, stars in db.execute(
        select(Review.tutor_id, SessionSlot.course_id, Review.rating)
        .join(Booking, Booking.id == Review.booking_id)
        .join(SessionSlot, SessionSlot.id == Booking.slot_id)
        .where(Review.tutor_id.in_(tutor_ids))
    ).all():
        ratings.setdefault((tid, cid), []).append(stars)

    return [
        rules.CourseStats(
            tutor_id=tid,
            tutor_name=name,
            course_code=code,
            grade=grade,
            points=grade_points(grade),
            rating=average_rating(ratings.get((tid, cid), [])),
            review_count=len(ratings.get((tid, cid), [])),
            completed_sessions=sessions.get((tid, cid), 0),
        )
        for tid, name, cid, code, grade in rows
    ]


def _public(stats: rules.CourseStats, badge: Badge | None) -> dict:
    """What anyone may see about one course of a tutor (no grade)."""
    return {
        "tutor_id": stats.tutor_id,
        "tutor_name": stats.tutor_name,
        "course_code": stats.course_code,
        "badge": _badge_info(badge),
        "rating": stats.rating,
        "review_count": stats.review_count,
        "completed_sessions": stats.completed_sessions,
    }


def my_badges(db: Session, tutor: User) -> dict:
    """A tutor's badge in each verified course, and what each course needs next."""
    courses = []
    for stats in _collect(db, tutor.id):
        badge = rules.earned_badge(stats)
        upcoming = rules.next_badge(badge)
        courses.append(
            {
                **_public(stats, badge),
                "grade": stats.grade,
                "points": stats.points,
                "next_badge": _badge_info(upcoming),
                "next_requirements": rules.requirements(upcoming, stats) if upcoming else [],
            }
        )
    return {"tutor_id": tutor.id, "tutor_name": tutor.name, "courses": courses}


def leaderboard(db: Session) -> list[dict]:
    """For admins: every tutor's every verified course, best first."""
    return [
        {"rank": position, **_public(stats, badge), "grade": stats.grade, "points": stats.points}
        for position, (stats, badge) in enumerate(rules.rank_courses(_collect(db)), start=1)
    ]


def tutor_badges(db: Session) -> list[dict]:
    """For students: badges of verified tutors per course, best first, without grades."""
    return [_public(stats, badge) for stats, badge in rules.rank_courses(_collect(db))]
