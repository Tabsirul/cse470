from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.nlp import SentimentDashboardResponse
from app.services import nlp_service

router = APIRouter(prefix="/api/admin/nlp", tags=["nlp"])


class NLPController:
    @staticmethod
    @router.get("/sentiments", response_model=SentimentDashboardResponse)
    def get_sentiment_dashboard(
        tutor_id: int | None = Query(default=None, ge=1),
        db: Session = Depends(get_db),
        admin: User = Depends(require_role("admin")),
    ):
        return nlp_service.get_sentiment_dashboard(db, tutor_id=tutor_id)

    @staticmethod
    @router.post("/analyze")
    def reanalyze_reviews(
        db: Session = Depends(get_db),
        admin: User = Depends(require_role("admin")),
    ):
        analyzed_count = nlp_service.analyze_all_reviews(db)
        return {"analyzed_count": analyzed_count}