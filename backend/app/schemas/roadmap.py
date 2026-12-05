from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class RoadmapGenerateRequest(BaseModel):
    course_id: int
    exam_type: Literal["midterm", "final", "quiz"] = "midterm"
    exam_date: date
    hours_per_day: float = Field(default=2.0, ge=0.5, le=12.0)
    weak_topics: str | None = Field(default=None, max_length=1000)


class RoadmapStep(BaseModel):
    step_id: int
    day_label: str
    target_date: str
    focus_topic: str
    tasks: list[str]
    estimated_hours: float
    priority: Literal["high", "medium", "low"]
    completed: bool = False


class RoadmapStepToggleRequest(BaseModel):
    completed: bool


class RoadmapResponse(BaseModel):
    id: int
    student_id: int
    course_id: int
    course_code: str
    course_title: str
    exam_type: str
    exam_date: date
    hours_per_day: float
    weak_topics: str | None
    generation_source: str
    model_used: str | None
    summary: str | None
    steps: list[RoadmapStep]
    completed_steps: int
    total_steps: int
    progress_percent: int
    created_at: datetime
    updated_at: datetime