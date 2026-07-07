import uuid
from datetime import datetime
from pydantic import BaseModel, field_validator
from typing import Literal

from app.schemas.vehicle import VehicleOut


class DriverCreate(BaseModel):
    driver_name: str
    license_number: str
    phone_number: str
    user_id: uuid.UUID
    vehicle_id: uuid.UUID | None = None

    @field_validator("driver_name", "license_number", "phone_number")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()


class DriverUpdate(BaseModel):
    driver_name: str | None = None
    license_number: str | None = None
    phone_number: str | None = None
    vehicle_id: uuid.UUID | None = None


class DriverAvailabilityUpdate(BaseModel):
    availability_status: Literal["available", "on_delivery", "suspended"]


class DriverOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    driver_name: str
    license_number: str
    phone_number: str
    vehicle_id: uuid.UUID | None
    availability_status: str
    vehicle: VehicleOut | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "use_enum_values": True,
    }