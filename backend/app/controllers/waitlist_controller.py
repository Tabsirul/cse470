from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.waitlist import SlotWaitlistResponse, WaitlistEntryResponse
from app.services import waitlist_service

router = APIRouter(prefix="/api/waitlist", tags=["Waitlist Queue"])


@router.post(
    "/slots/{slot_id}/join",
    response_model=WaitlistEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def join_waitlist(
    slot_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return waitlist_service.join_waitlist(db, student, slot_id)


@router.post("/{entry_id}/leave", response_model=WaitlistEntryResponse)
def leave_waitlist(
    entry_id: int,
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return waitlist_service.leave_waitlist(db, student, entry_id)


@router.get("/my", response_model=list[WaitlistEntryResponse])
def my_waitlist(
    db: Session = Depends(get_db),
    student: User = Depends(require_role("student")),
):
    return waitlist_service.my_waitlist(db, student)


@router.get("/slots/{slot_id}", response_model=SlotWaitlistResponse)
def slot_waitlist(
    slot_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role not in ("tutor", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only tutors and admins can view a session's waitlist queue",
        )
    return waitlist_service.get_slot_waitlist(db, user, slot_id)