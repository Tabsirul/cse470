from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.analytics import AnalyticsReport
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["Learning trend analytics"])


@router.get("", response_model=AnalyticsReport)
def analytics_report(
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    return analytics_service.report(db)
