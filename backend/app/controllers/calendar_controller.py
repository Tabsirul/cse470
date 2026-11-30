from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.services import calendar_service

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


def _ics(text: str, filename: str) -> Response:
    return Response(
        content=text,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@router.get("/my-sessions.ics")
def my_sessions_calendar(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return _ics(calendar_service.calendar_for_user(db, user, datetime.now()), "studybuddy.ics")

@router.get("/slots/{slot_id}/event.ics")
def one_session_calendar(
    slot_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("student", "tutor")),
):
    return _ics(calendar_service.calendar_for_slot(db, user, slot_id), f"session-{slot_id}.ics")