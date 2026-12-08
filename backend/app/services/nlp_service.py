from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from app.models.booking import Booking
from app.models.course import Course
from app.models.review import Review
from app.models.review_sentiment import ReviewSentiment
from app.models.session_slot import SessionSlot
from app.models.user import User
from app.services.nlp_rules import analyze_review_nlp


def upsert_review_sentiment(db: Session, review: Review) -> ReviewSentiment:
    scores = analyze_review_nlp(review.rating, review.comment)
    existing = db.scalar(
        select(ReviewSentiment).where(ReviewSentiment.review_id == review.id)
    )
    if existing is None:
        existing = ReviewSentiment(
            review_id=review.id,
            tutor_id=review.tutor_id,
            **scores,
        )
        db.add(existing)
    else:
        existing.sentiment_label = scores["sentiment_label"]
        existing.overall_score = scores["overall_score"]
        existing.helpfulness_score = scores["helpfulness_score"]
        existing.clarity_score = scores["clarity_score"]
    db.flush()
    return existing


def analyze_all_reviews(db: Session) -> int:
    reviews = db.scalars(select(Review)).all()
    for review in reviews:
        upsert_review_sentiment(db, review)
    db.commit()
    return len(reviews)


def get_sentiment_dashboard(db: Session, tutor_id: int | None = None) -> dict:
    unanalyzed = db.scalars(
        select(Review).where(~Review.id.in_(select(ReviewSentiment.review_id)))
    ).all()
    if unanalyzed:
        for review in unanalyzed:
            upsert_review_sentiment(db, review)
        db.commit()

    tutor_user = aliased(User)
    student_user = aliased(User)

    stmt = (
        select(
            ReviewSentiment,
            Review,
            tutor_user.name.label("tutor_name"),
            student_user.name.label("student_name"),
            Course.code.label("course_code"),
        )
        .join(Review, Review.id == ReviewSentiment.review_id)
        .join(tutor_user, tutor_user.id == Review.tutor_id)
        .join(student_user, student_user.id == Review.student_id)
        .join(Booking, Booking.id == Review.booking_id)
        .join(SessionSlot, SessionSlot.id == Booking.slot_id)
        .join(Course, Course.id == SessionSlot.course_id)
        .order_by(Review.id.desc())
    )
    if tutor_id is not None:
        stmt = stmt.where(Review.tutor_id == tutor_id)

    rows = db.execute(stmt).all()

    review_items = []
    by_tutor: dict[int, dict] = {}

    for sentiment, review, tutor_name, student_name, course_code in rows:
        review_items.append(
            {
                "review_id": review.id,
                "tutor_id": review.tutor_id,
                "tutor_name": tutor_name,
                "student_name": student_name,
                "course_code": course_code,
                "rating": review.rating,
                "comment": review.comment,
                "sentiment_label": sentiment.sentiment_label,
                "overall_score": sentiment.overall_score,
                "helpfulness_score": sentiment.helpfulness_score,
                "clarity_score": sentiment.clarity_score,
                "analyzed_at": sentiment.analyzed_at,
            }
        )

        bucket = by_tutor.setdefault(
            review.tutor_id,
            {
                "tutor_id": review.tutor_id,
                "tutor_name": tutor_name,
                "scores": [],
                "helpfulness": [],
                "clarity": [],
                "positive_count": 0,
                "neutral_count": 0,
                "negative_count": 0,
            },
        )
        bucket["scores"].append(sentiment.overall_score)
        bucket["helpfulness"].append(sentiment.helpfulness_score)
        bucket["clarity"].append(sentiment.clarity_score)
        bucket[f"{sentiment.sentiment_label}_count"] += 1

    tutors_summary = []
    for entry in by_tutor.values():
        count = len(entry["scores"])
        tutors_summary.append(
            {
                "tutor_id": entry["tutor_id"],
                "tutor_name": entry["tutor_name"],
                "review_count": count,
                "avg_helpfulness": round(sum(entry["helpfulness"]) / count, 2),
                "avg_clarity": round(sum(entry["clarity"]) / count, 2),
                "avg_overall_score": round(sum(entry["scores"]) / count, 2),
                "positive_count": entry["positive_count"],
                "neutral_count": entry["neutral_count"],
                "negative_count": entry["negative_count"],
            }
        )

    total = len(review_items)
    positive_count = sum(1 for r in review_items if r["sentiment_label"] == "positive")
    neutral_count = sum(1 for r in review_items if r["sentiment_label"] == "neutral")
    negative_count = sum(1 for r in review_items if r["sentiment_label"] == "negative")
    avg_helpfulness = (
        round(sum(r["helpfulness_score"] for r in review_items) / total, 2) if total else 0.0
    )
    avg_clarity = (
        round(sum(r["clarity_score"] for r in review_items) / total, 2) if total else 0.0
    )

    return {
        "total_analyzed": total,
        "positive_count": positive_count,
        "neutral_count": neutral_count,
        "negative_count": negative_count,
        "avg_helpfulness": avg_helpfulness,
        "avg_clarity": avg_clarity,
        "tutors": tutors_summary,
        "reviews": review_items,
    }