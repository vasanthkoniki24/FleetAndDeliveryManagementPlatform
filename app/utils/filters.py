import uuid
from datetime import date
from pydantic import BaseModel


class DeliveryFilterParams(BaseModel):
    search: str | None = None
    order_number: str | None = None
    driver_id: uuid.UUID | None = None
    vehicle_id: uuid.UUID | None = None
    status: str | None = None
    priority: str | None = None
    date_from: date | None = None
    date_to: date | None = None

    model_config = {"from_attributes": True}