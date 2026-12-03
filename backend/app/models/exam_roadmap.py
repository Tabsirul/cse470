from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ExamRoadmap(Base):
    __tablename__ = "exam_roadmaps"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), index=True
    )
    exam_type: Mapped[str] = mapped_column(String(30), default="midterm")
    exam_date: Mapped[date] = mapped_column(Date)
    hours_per_day: Mapped[float] = mapped_column(Float, default=2.0)
    weak_topics: Mapped[str | None] = mapped_column(Text, nullable=True)
    generation_source: Mapped[str] = mapped_column(String(30), default="openai")
    model_used: Mapped[str | None] = mapped_column(String(60), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_json: Mapped[list[dict]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    student: Mapped["User"] = relationship("User")
    course: Mapped["Course"] = relationship("Course")