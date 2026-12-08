from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.study_spot import StudySpot
from app.services import map_rules


def list_spots(db: Session) -> list[dict]:
    spots = db.scalars(select(StudySpot).order_by(StudySpot.kind, StudySpot.name)).all()
    return [
        {
            "id": spot.id,
            "name": spot.name,
            "kind": spot.kind,
            "description": spot.description,
            "opening_hours": spot.opening_hours,
            "rooms_total": spot.rooms_total,
            "rooms_free": spot.rooms_free,
            "availability": map_rules.availability_label(spot.rooms_free, spot.rooms_total),
            "latitude": spot.latitude,
            "longitude": spot.longitude,
        }
        for spot in spots
    ]