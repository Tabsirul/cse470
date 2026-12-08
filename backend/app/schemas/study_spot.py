from pydantic import BaseModel


class SpotResponse(BaseModel):
    id: int
    name: str
    kind: str
    description: str
    opening_hours: str
    rooms_total: int
    rooms_free: int
    availability: str
    latitude: float
    longitude: float