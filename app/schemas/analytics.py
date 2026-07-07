from typing import List
from pydantic import BaseModel


class DashboardKPIs(BaseModel):
    total_deliveries: int
    pending: int
    in_transit: int
    delivered: int
    cancelled: int
    active_drivers: int
    available_vehicles: int
    avg_delivery_time_minutes: float | None


class DriverPerformance(BaseModel):
    driver_id: str
    driver_name: str
    total_deliveries: int
    completed_deliveries: int
    cancelled_deliveries: int
    avg_delivery_time_minutes: float | None


class DeliveryTrendPoint(BaseModel):
    date: str
    total: int
    delivered: int
    cancelled: int


class DeliveryTrendReport(BaseModel):
    points: List[DeliveryTrendPoint]