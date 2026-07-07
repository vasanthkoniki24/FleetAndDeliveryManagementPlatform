import uuid
from datetime import datetime
from pydantic import BaseModel, field_validator
from typing import Literal


class VehicleCreate(BaseModel):
    vehicle_number: str
    vehicle_type: str
    capacity: float
    fuel_type: Literal["petrol", "diesel", "electric"]

    @field_validator("vehicle_number")
    @classmethod
    def vehicle_number_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Vehicle number cannot be empty")
        return v.strip().upper()

    @field_validator("capacity")
    @classmethod
    def capacity_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Capacity must be greater than 0")
        return v

    @field_validator("vehicle_type")
    @classmethod
    def vehicle_type_valid(cls, v: str) -> str:
        allowed = {"van", "truck", "bike", "car"}
        if v.lower() not in allowed:
            raise ValueError(f"vehicle_type must be one of {allowed}")
        return v.lower()


class VehicleUpdate(BaseModel):
    vehicle_number: str | None = None
    vehicle_type: str | None = None
    capacity: float | None = None
    fuel_type: Literal["petrol", "diesel", "electric"] | None = None
    status: Literal["available", "in_use", "maintenance"] | None = None


class VehicleOut(BaseModel):
    id: uuid.UUID
    vehicle_number: str
    vehicle_type: str
    capacity: float
    fuel_type: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "use_enum_values": True,
    }