from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.study_spot import SpotResponse
from app.services import map_service

router = APIRouter(prefix="/api/map", tags=["map"])


@router.get("/spots", response_model=list[SpotResponse])
def spots(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return map_service.list_spots(db)