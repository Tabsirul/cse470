from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.user import User
from app.schemas.transcript import ScanResponse
from app.services import ocr_service, transcript_service

router = APIRouter(prefix="/api/admin/ocr", tags=["ocr"])


@router.post("/scan", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
def scan_transcript(
    claim_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    data = ocr_service.read_upload(file)
    try:
        return transcript_service.scan_claim(db, admin, claim_id, file.filename, data)
    except ocr_service.OcrUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))


@router.get("/scans", response_model=list[ScanResponse])
def recent_scans(
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    return transcript_service.list_scans(db)