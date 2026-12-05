from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.roadmap import (
    RoadmapGenerateRequest,
    RoadmapResponse,
    RoadmapStepToggleRequest,
)
from app.services import roadmap_service

router = APIRouter(prefix="/api/roadmaps", tags=["AI Exam Roadmaps"])


@router.post(
    "/generate",
    response_model=RoadmapResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_roadmap(
    payload: RoadmapGenerateRequest,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return roadmap_service.generate_roadmap(db, student, payload)


@router.get("/my", response_model=list[RoadmapResponse])
def my_roadmaps(
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return roadmap_service.list_my_roadmaps(db, student)


@router.get("/{roadmap_id}", response_model=RoadmapResponse)
def get_roadmap(
    roadmap_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return roadmap_service.get_roadmap(db, student, roadmap_id)


@router.patch("/{roadmap_id}/steps/{step_id}", response_model=RoadmapResponse)
def toggle_step(
    roadmap_id: int,
    step_id: int,
    payload: RoadmapStepToggleRequest,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return roadmap_service.toggle_step_completion(
        db, student, roadmap_id, step_id, payload.completed
    )


@router.delete("/{roadmap_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_roadmap(
    roadmap_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    roadmap_service.delete_roadmap(db, student, roadmap_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)