from datetime import date, timedelta
import logging
import re
from typing import Literal

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.orm.attributes import flag_modified

from app.config import settings
from app.models.course import Course
from app.models.exam_roadmap import ExamRoadmap
from app.models.user import User
from app.schemas.roadmap import RoadmapGenerateRequest, RoadmapResponse, RoadmapStep
from app.services.errors import NotFoundError

logger = logging.getLogger(__name__)


class _AIPlanStep(BaseModel):
    day_label: str
    target_date: str
    focus_topic: str
    tasks: list[str]
    estimated_hours: float
    priority: Literal["high", "medium", "low"]


class _AIPlanOutput(BaseModel):
    summary: str
    steps: list[_AIPlanStep]


def _split_topics(raw: str | None) -> list[str]:
    if not raw:
        return []
    parts = re.split(r"[\n,;]+", raw)
    return [part.strip(" -•\t") for part in parts if part.strip(" -•\t")]


def _build_date_slots(today: date, exam_date: date, max_steps: int = 14) -> list[date]:
    total_days = max(1, (exam_date - today).days)
    if total_days <= max_steps:
        return [today + timedelta(days=i) for i in range(total_days)]

    # Evenly space up to max_steps milestones between today and the day before the exam
    step_span = (total_days - 1) / (max_steps - 1)
    dates: list[date] = []
    for i in range(max_steps):
        offset = round(i * step_span)
        candidate = today + timedelta(days=offset)
        if not dates or candidate > dates[-1]:
            dates.append(candidate)
    return dates


def _generate_with_openai(
    course: Course,
    payload: RoadmapGenerateRequest,
    target_dates: list[date],
) -> tuple[str, list[dict], str] | None:
    if not settings.openai_api_key:
        return None

    try:
        from openai import OpenAI
    except ImportError:
        logger.warning("openai package is not installed; using syllabus fallback.")
        return None

    syllabus = course.syllabus
    syllabus_context = (
        f"Midterm Topics: {syllabus.midterm_topics or 'Not specified'}\n"
        f"Assignment Modules: {syllabus.assignment_modules or 'Not specified'}\n"
        f"Lab Requirements: {syllabus.lab_requirements or 'Not specified'}"
        if syllabus
        else "No syllabus details recorded yet; infer core university-level topics from the course code and title."
    )

    date_list_str = ", ".join(d.isoformat() for d in target_dates)
    prompt = (
        f"Create a structured {payload.exam_type} exam study roadmap for university course "
        f"{course.code}: {course.title}.\n"
        f"Exam Date: {payload.exam_date.isoformat()}\n"
        f"Daily Study Budget: {payload.hours_per_day} hours/day\n"
        f"Student's Weak Topics: {payload.weak_topics or 'None specified'}\n\n"
        f"Course Syllabus:\n{syllabus_context}\n\n"
        f"Requirements:\n"
        f"- Generate exactly {len(target_dates)} ordered study steps using these exact ISO target_date values: [{date_list_str}].\n"
        f"- Prioritize the student's weak topics early with priority='high'.\n"
        f"- Include 2 to 4 concrete, actionable study tasks per step (review, practice problems, lab/code drills).\n"
        f"- Reserve the final step for a timed mock exam and targeted error review.\n"
        f"- Keep each step's estimated_hours close to {payload.hours_per_day}."
    )

    try:
        client = OpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url or None,
            timeout=25.0,
        )
        completion = client.beta.chat.completions.parse(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an academic study coach for university students. "
                        "Produce practical, syllabus-grounded exam preparation roadmaps."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            response_format=_AIPlanOutput,
        )
        parsed = completion.choices[0].message.parsed
        if not parsed or not parsed.steps:
            return None

        steps: list[dict] = []
        for idx, item in enumerate(parsed.steps, start=1):
            steps.append(
                {
                    "step_id": idx,
                    "day_label": item.day_label,
                    "target_date": item.target_date,
                    "focus_topic": item.focus_topic,
                    "tasks": item.tasks,
                    "estimated_hours": round(float(item.estimated_hours), 1),
                    "priority": item.priority,
                    "completed": False,
                }
            )
        return parsed.summary, steps, settings.openai_model
    except Exception as exc:
        logger.warning("OpenAI roadmap generation failed (%s); falling back to syllabus builder.", exc)
        return None


def _build_syllabus_fallback(
    course: Course,
    payload: RoadmapGenerateRequest,
    target_dates: list[date],
) -> tuple[str, list[dict]]:
    syllabus = course.syllabus
    weak_list = _split_topics(payload.weak_topics)

    syllabus_topics: list[str] = []
    if syllabus:
        syllabus_topics.extend(_split_topics(syllabus.midterm_topics))
        if payload.exam_type in ("final", "quiz"):
            syllabus_topics.extend(_split_topics(syllabus.assignment_modules))
            syllabus_topics.extend(_split_topics(syllabus.lab_requirements))
        else:
            syllabus_topics.extend(_split_topics(syllabus.assignment_modules))

    # Deduplicate while preserving weak-topic priority at the front
    ordered_topics: list[tuple[str, Literal["high", "medium", "low"]]] = []
    seen: set[str] = set()
    for topic in weak_list:
        key = topic.lower()
        if key not in seen:
            seen.add(key)
            ordered_topics.append((topic, "high"))
    for topic in syllabus_topics:
        key = topic.lower()
        if key not in seen:
            seen.add(key)
            ordered_topics.append((topic, "medium"))

    if not ordered_topics:
        ordered_topics = [
            (f"{course.code} Core Concepts & Definitions", "high"),
            (f"{course.code} Problem Solving & Worked Examples", "high"),
            (f"{course.code} Past Assignments & Lab Review", "medium"),
            (f"{course.code} Edge Cases & Past Exam Questions", "medium"),
        ]

    steps: list[dict] = []
    num_slots = len(target_dates)
    review_reserved = 1 if num_slots >= 2 else 0
    study_slots = max(1, num_slots - review_reserved)

    for idx in range(study_slots):
        slot_date = target_dates[idx]
        topic, priority = ordered_topics[idx % len(ordered_topics)]
        is_weak = topic.lower() in {w.lower() for w in weak_list}

        tasks = [
            f"Review lecture notes and syllabus slides covering {topic}.",
            f"Work through 3–5 practice problems or past questions on {topic} without looking at solutions first.",
            (
                f"Book a StudyBuddy tutoring session or list specific sticking points on {topic}."
                if is_weak
                else f"Summarize key formulas, definitions, and pitfalls for {topic} on a one-page cheat sheet."
            ),
        ]
        steps.append(
            {
                "step_id": idx + 1,
                "day_label": f"Step {idx + 1} ({slot_date.strftime('%b %d')})",
                "target_date": slot_date.isoformat(),
                "focus_topic": topic,
                "tasks": tasks,
                "estimated_hours": round(float(payload.hours_per_day), 1),
                "priority": priority,
                "completed": False,
            }
        )

    if review_reserved:
        final_date = target_dates[-1]
        steps.append(
            {
                "step_id": len(steps) + 1,
                "day_label": f"Final Prep ({final_date.strftime('%b %d')})",
                "target_date": final_date.isoformat(),
                "focus_topic": f"{course.code} Timed Mock Exam & Full Revision",
                "tasks": [
                    f"Complete a timed mock {payload.exam_type} covering all syllabus modules.",
                    "Grade mistakes immediately and review every missed concept.",
                    "Do a light final pass over your summary sheet and rest early before the exam.",
                ],
                "estimated_hours": round(float(payload.hours_per_day), 1),
                "priority": "high",
                "completed": False,
            }
        )

    summary = (
        f"{num_slots}-step {payload.exam_type} roadmap for {course.code} ({course.title}) "
        f"leading up to {payload.exam_date.isoformat()} at {payload.hours_per_day:.1f} hrs/day"
        + (f", prioritizing your weak areas ({', '.join(weak_list[:3])})." if weak_list else ".")
    )
    return summary, steps


def _serialize_roadmap(roadmap: ExamRoadmap) -> RoadmapResponse:
    raw_steps = roadmap.plan_json or []
    steps = [RoadmapStep(**s) for s in raw_steps]
    total = len(steps)
    completed = sum(1 for s in steps if s.completed)
    progress = round((completed / total) * 100) if total > 0 else 0

    return RoadmapResponse(
        id=roadmap.id,
        student_id=roadmap.student_id,
        course_id=roadmap.course_id,
        course_code=roadmap.course.code,
        course_title=roadmap.course.title,
        exam_type=roadmap.exam_type,
        exam_date=roadmap.exam_date,
        hours_per_day=roadmap.hours_per_day,
        weak_topics=roadmap.weak_topics,
        generation_source=roadmap.generation_source,
        model_used=roadmap.model_used,
        summary=roadmap.summary,
        steps=steps,
        completed_steps=completed,
        total_steps=total,
        progress_percent=progress,
        created_at=roadmap.created_at,
        updated_at=roadmap.updated_at,
    )


def generate_roadmap(
    db: Session,
    student: User,
    payload: RoadmapGenerateRequest,
) -> RoadmapResponse:
    today = date.today()
    if payload.exam_date < today:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Exam date must be today or a future date",
        )

    course = db.scalar(
        select(Course)
        .options(joinedload(Course.syllabus))
        .where(Course.id == payload.course_id)
    )
    if not course:
        raise NotFoundError("Course not found")

    target_dates = _build_date_slots(today, payload.exam_date)
    ai_result = _generate_with_openai(course, payload, target_dates)

    if ai_result is not None:
        summary, steps, model_used = ai_result
        source = "openai"
    else:
        summary, steps = _build_syllabus_fallback(course, payload, target_dates)
        source = "syllabus_fallback"
        model_used = "syllabus-engine"

    roadmap = ExamRoadmap(
        student_id=student.id,
        course_id=course.id,
        exam_type=payload.exam_type,
        exam_date=payload.exam_date,
        hours_per_day=payload.hours_per_day,
        weak_topics=payload.weak_topics.strip() if payload.weak_topics else None,
        generation_source=source,
        model_used=model_used,
        summary=summary,
        plan_json=steps,
    )
    db.add(roadmap)
    db.commit()
    db.refresh(roadmap)

    loaded = db.scalar(
        select(ExamRoadmap)
        .options(joinedload(ExamRoadmap.course))
        .where(ExamRoadmap.id == roadmap.id)
    )
    return _serialize_roadmap(loaded)


def list_my_roadmaps(db: Session, student: User) -> list[RoadmapResponse]:
    roadmaps = db.scalars(
        select(ExamRoadmap)
        .options(joinedload(ExamRoadmap.course))
        .where(ExamRoadmap.student_id == student.id)
        .order_by(ExamRoadmap.created_at.desc())
    ).all()
    return [_serialize_roadmap(r) for r in roadmaps]


def get_roadmap(db: Session, student: User, roadmap_id: int) -> RoadmapResponse:
    roadmap = db.scalar(
        select(ExamRoadmap)
        .options(joinedload(ExamRoadmap.course))
        .where(ExamRoadmap.id == roadmap_id)
    )
    if not roadmap:
        raise NotFoundError("Exam roadmap not found")
    if roadmap.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own exam roadmaps",
        )
    return _serialize_roadmap(roadmap)


def toggle_step_completion(
    db: Session,
    student: User,
    roadmap_id: int,
    step_id: int,
    completed: bool,
) -> RoadmapResponse:
    roadmap = db.scalar(
        select(ExamRoadmap)
        .options(joinedload(ExamRoadmap.course))
        .where(ExamRoadmap.id == roadmap_id)
    )
    if not roadmap:
        raise NotFoundError("Exam roadmap not found")
    if roadmap.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own exam roadmaps",
        )

    updated_steps: list[dict] = []
    found = False
    for step in roadmap.plan_json or []:
        step_copy = dict(step)
        if step_copy.get("step_id") == step_id:
            step_copy["completed"] = completed
            found = True
        updated_steps.append(step_copy)

    if not found:
        raise NotFoundError(f"Roadmap step {step_id} not found")

    roadmap.plan_json = updated_steps
    flag_modified(roadmap, "plan_json")
    db.commit()
    db.refresh(roadmap)
    return _serialize_roadmap(roadmap)


def delete_roadmap(db: Session, student: User, roadmap_id: int) -> None:
    roadmap = db.get(ExamRoadmap, roadmap_id)
    if not roadmap:
        raise NotFoundError("Exam roadmap not found")
    if roadmap.student_id != student.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own exam roadmaps",
        )
    db.delete(roadmap)
    db.commit()