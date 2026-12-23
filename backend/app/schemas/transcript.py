from datetime import datetime

from pydantic import BaseModel


class ScanResponse(BaseModel):
    scan_id: int
    claim_id: int
    tutor_name: str
    course_code: str
    claimed_grade: str
    found_grade: str | None
    verdict: str  # match / mismatch / not_found
    message: str
    extracted_text: str | None = None  # only filled right after a scan, never stored
    created_at: datetime