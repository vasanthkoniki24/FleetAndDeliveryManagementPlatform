import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict

from app.models.delivery import DeliveryPriority, DeliveryStatus


class DeliveryCreate(BaseModel):
    customer_name: str
    pickup_address: str
    delivery_address: str
    pickup_lat: float
    pickup_lng: float
    delivery_lat: float
    delivery_lng: float
    package_weight: float = Field(gt=0)
    delivery_priority: DeliveryPriority = DeliveryPriority.medium
    scheduled_time: Optional[datetime] = None


class DeliveryUpdate(BaseModel):
    customer_name: Optional[str] = None
    pickup_address: Optional[str] = None
    delivery_address: Optional[str] = None
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    delivery_lat: Optional[float] = None
    delivery_lng: Optional[float] = None
    package_weight: Optional[float] = Field(default=None, gt=0)
    delivery_priority: Optional[DeliveryPriority] = None
    scheduled_time: Optional[datetime] = None


class DeliveryStatusUpdate(BaseModel):
    delivery_status: DeliveryStatus


class DeliveryAssign(BaseModel):
    driver_id: uuid.UUID
    vehicle_id: uuid.UUID


class DeliveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    order_number: str
    customer_name: str
    pickup_address: str
    delivery_address: str
    pickup_lat: float
    pickup_lng: float
    delivery_lat: float
    delivery_lng: float
    package_weight: float
    delivery_priority: DeliveryPriority
    delivery_status: DeliveryStatus
    scheduled_time: Optional[datetime]
    assigned_at: Optional[datetime]
    delivered_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime