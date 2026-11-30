from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.dispute import (
    DisputeDetailOut,
    DisputeListItemOut,
    DisputeResolveRequest,
    DisputeStatusUpdate,
)
from app.services import dispute_service

router = APIRouter(prefix="/api/disputes", tags=["Dispute Arbitration"])


@router.get("", response_model=list[DisputeListItemOut])
def list_all_disputes(
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role("admin")),
):
    return dispute_service.list_disputes(db, status_filter=status)


@router.get("/{dispute_id}", response_model=DisputeDetailOut)
def get_dispute_case(
    dispute_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role("admin")),
):
    return dispute_service.get_dispute_detail(db, dispute_id)


@router.patch("/{dispute_id}/status", response_model=DisputeDetailOut)
def update_status(
    dispute_id: int,
    payload: DisputeStatusUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role("admin")),
):
    return dispute_service.update_dispute_status(db, dispute_id, payload)


@router.post("/{dispute_id}/resolve", response_model=DisputeDetailOut)
def resolve_case(
    dispute_id: int,
    payload: DisputeResolveRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    return dispute_service.resolve_dispute(db, dispute_id, payload, admin)