from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ReviewSentimentItem(BaseModel):
    review_id: int
    tutor_id: int
    tutor_name: str
    student_name: str
    course_code: str
    rating: int
    comment: str | None
    sentiment_label: Literal["positive", "neutral", "negative"]
    overall_score: float
    helpfulness_score: float
    clarity_score: float
    analyzed_at: datetime


class TutorSentimentBreakdown(BaseModel):
    tutor_id: int
    tutor_name: str
    review_count: int
    avg_helpfulness: float
    avg_clarity: float
    avg_overall_score: float
    positive_count: int
    neutral_count: int
    negative_count: int


class SentimentDashboardResponse(BaseModel):
    total_analyzed: int
    positive_count: int
    neutral_count: int
    negative_count: int
    avg_helpfulness: float
    avg_clarity: float
    tutors: list[TutorSentimentBreakdown]
    reviews: list[ReviewSentimentItem]