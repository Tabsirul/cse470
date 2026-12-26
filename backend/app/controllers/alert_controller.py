from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.alert import (
    AlertInboxResponse,
    AlertPreferenceResponse,
    AlertPreferenceUpdate,
    AlertResponse,
    ReminderDispatchResponse,
)
from app.services import alert_service

router = APIRouter(prefix="/api/alerts", tags=["Event-Driven Alerts"])


@router.get("/preferences", response_model=AlertPreferenceResponse)
def get_preferences(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return alert_service.get_preferences(db, user)


@router.put("/preferences", response_model=AlertPreferenceResponse)
def update_preferences(
    payload: AlertPreferenceUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return alert_service.update_preferences(db, user, payload)


@router.get("/my", response_model=AlertInboxResponse)
def my_alerts(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return alert_service.list_my_alerts(db, user)


@router.patch("/{alert_id}/read", response_model=AlertResponse)
def mark_read(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return alert_service.mark_alert_read(db, user, alert_id)


@router.post("/read-all", response_model=AlertInboxResponse)
def mark_all_read(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return alert_service.mark_all_read(db, user)


@router.post("/check-reminders", response_model=ReminderDispatchResponse)
def check_upcoming_reminders(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Trigger an immediate timestamp check for upcoming sessions (admins check all users)."""
    only_user_id = None if user.role == "admin" else user.id
    return alert_service.dispatch_due_session_reminders(db, only_user_id=only_user_id)


@router.post(
    "/test",
    response_model=AlertResponse,
    status_code=status.HTTP_201_CREATED,
)
def send_test_alert(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return alert_service.send_test_alert(db, user)