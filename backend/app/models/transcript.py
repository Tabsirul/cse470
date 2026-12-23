from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Transcript(Base):
    """One OCR scan of a tutor's transcript image. The image itself is not kept."""

    __tablename__ = "transcripts"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("tutor_courses.id", ondelete="CASCADE"))
    scanned_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    found_grade: Mapped[str | None] = mapped_column(String(3), nullable=True)
    verdict: Mapped[str] = mapped_column(String(20))  # match / mismatch / not_found
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())