from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class StudySpot(Base):

    __tablename__ = "study_spots"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    kind: Mapped[str] = mapped_column(String(20))  # study_zone / library_room / coffee_shop
    description: Mapped[str] = mapped_column(String(255))
    opening_hours: Mapped[str] = mapped_column(String(50))
    rooms_total: Mapped[int] = mapped_column(default=0)
    rooms_free: Mapped[int] = mapped_column(default=0)
    latitude: Mapped[float] = mapped_column()
    longitude: Mapped[float] = mapped_column()