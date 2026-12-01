from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.badge import LeaderboardEntry, MyBadgesResponse, TutorBadgeEntry
from app.services import badge_service

router = APIRouter(prefix="/api/badges", tags=["Tutor badges"])


@router.get("/me", response_model=MyBadgesResponse)
def my_badges(
    db: Session = Depends(get_db),
    tutor: User = Depends(require_role("tutor")),
):
    return badge_service.my_badges(db, tutor)


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
def leaderboard(
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    return badge_service.leaderboard(db)


@router.get("/tutors", response_model=list[TutorBadgeEntry])
def tutor_badges(
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return badge_service.tutor_badges(db)
