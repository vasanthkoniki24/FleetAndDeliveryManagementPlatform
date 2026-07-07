import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class LocationPush(BaseModel):
    delivery_id: uuid.UUID
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed: Optional[float] = Field(default=None, ge=0)


class TrackingLocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    delivery_id: uuid.UUID
    driver_id: uuid.UUID
    latitude: float
    longitude: float
    speed: Optional[float]
    delivery_status: Optional[str]
    recorded_at: datetime