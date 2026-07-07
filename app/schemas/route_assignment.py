import uuid
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict


class RouteAssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    delivery_id: uuid.UUID
    driver_id: uuid.UUID
    vehicle_id: uuid.UUID
    assigned_by: uuid.UUID
    assignment_time: datetime
    estimated_distance_km: Optional[float]
    estimated_delivery_time: Optional[datetime]
    optimized_route: Optional[Any]