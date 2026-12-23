from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.transcript import Transcript
from app.models.tutor_course import TutorCourse
from app.models.user import User
from app.services import ocr_service, transcript_rules
from app.services.errors import NotFoundError


def _detail(scan: Transcript, claim: TutorCourse, course: Course, tutor: User, text: str | None = None) -> dict:
    return {
        "scan_id": scan.id,
        "claim_id": claim.id,
        "tutor_name": tutor.name,
        "course_code": course.code,
        "claimed_grade": claim.claimed_grade,
        "found_grade": scan.found_grade,
        "verdict": scan.verdict,
        "message": transcript_rules.verdict_message(scan.verdict, scan.found_grade, claim.claimed_grade),
        "extracted_text": text,
        "created_at": scan.created_at,
    }


def scan_claim(db: Session, admin: User, claim_id: int, file_name: str | None, data: bytes) -> dict:
    claim = db.get(TutorCourse, claim_id)
    if claim is None:
        raise NotFoundError("Claim not found")

    problem = transcript_rules.image_problem(file_name, len(data))
    if problem is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=problem)

    course = db.get(Course, claim.course_id)
    tutor = db.get(User, claim.tutor_id)

    text = ocr_service.read_text(data, file_name)
    found = transcript_rules.find_grade(text, course.code)
    scan = Transcript(
        claim_id=claim.id,
        scanned_by_id=admin.id,
        found_grade=found,
        verdict=transcript_rules.verdict(found, claim.claimed_grade),
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return _detail(scan, claim, course, tutor, text)


def list_scans(db: Session, limit: int = 20) -> list[dict]:
    rows = db.execute(
        select(Transcript, TutorCourse, Course, User)
        .join(TutorCourse, TutorCourse.id == Transcript.claim_id)
        .join(Course, Course.id == TutorCourse.course_id)
        .join(User, User.id == TutorCourse.tutor_id)
        .order_by(Transcript.id.desc())
        .limit(limit)
    ).all()
    return [_detail(scan, claim, course, tutor) for scan, claim, course, tutor in rows]