import uuid
import enum
from typing import TYPE_CHECKING
from sqlalchemy import String, Float, Text, ForeignKey, Enum as SAEnum, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.route_assignment import RouteAssignment
    from app.models.tracking import TrackingLocation


class DeliveryPriority(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    urgent = "urgent"


class DeliveryStatus(str, enum.Enum):
    pending = "pending"
    assigned = "assigned"
    picked_up = "picked_up"
    in_transit = "in_transit"
    delivered = "delivered"
    cancelled = "cancelled"


class Delivery(Base, TimestampMixin):
    __tablename__ = "deliveries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number: Mapped[str] = mapped_column(String, unique=True, index=True)
    customer_name: Mapped[str] = mapped_column(String)

    pickup_address: Mapped[str] = mapped_column(Text)
    delivery_address: Mapped[str] = mapped_column(Text)

    pickup_lat: Mapped[float] = mapped_column(Float)
    pickup_lng: Mapped[float] = mapped_column(Float)
    delivery_lat: Mapped[float] = mapped_column(Float)
    delivery_lng: Mapped[float] = mapped_column(Float)

    package_weight: Mapped[float] = mapped_column(Float)
    delivery_priority: Mapped[DeliveryPriority] = mapped_column(
        SAEnum(DeliveryPriority, name="delivery_priority_enum"), default=DeliveryPriority.medium
    )
    scheduled_time: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    delivery_status: Mapped[DeliveryStatus] = mapped_column(
        SAEnum(DeliveryStatus, name="delivery_status_enum"), default=DeliveryStatus.pending
    )

    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))

    pending_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    assigned_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    picked_up_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    in_transit_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    delivered_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    cancelled_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    route_assignment: Mapped["RouteAssignment"] = relationship(
        back_populates="delivery", uselist=False, cascade="all, delete-orphan"
    )
    tracking_points: Mapped[list["TrackingLocation"]] = relationship(
        back_populates="delivery", cascade="all, delete-orphan"
    )