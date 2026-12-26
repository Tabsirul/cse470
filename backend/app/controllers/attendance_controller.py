from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.attendance import (
    AttendanceOverview,
    AttendanceSession,
    CheckInRequest,
    OpenCheckInRequest,
    QRCode,
)
from app.services import attendance_service

router = APIRouter(prefix="/api/attendance", tags=["attendance"])


@router.get("/sessions", response_model=AttendanceOverview)
def my_attendance(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return attendance_service.overview(db, user)


@router.post("/slots/{slot_id}/open", response_model=QRCode)
def open_check_in(
    slot_id: int,
    data: OpenCheckInRequest,
    db: Session = Depends(get_db),
    tutor: User = Depends(require_role("tutor")),
):
    return attendance_service.open_check_in(db, tutor, slot_id, data.site)


@router.post("/check-in", response_model=AttendanceSession)
def check_in(
    data: CheckInRequest,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return attendance_service.check_in(db, student, data.code)
