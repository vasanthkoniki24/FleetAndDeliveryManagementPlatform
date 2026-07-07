import uuid
from typing import TYPE_CHECKING
from sqlalchemy import Float, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.delivery import Delivery


class RouteAssignment(Base):
    __tablename__ = "route_assignments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("deliveries.id"), unique=True
    )
    driver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("drivers.id"))
    vehicle_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vehicles.id"))
    assigned_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))

    assignment_time: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())
    estimated_distance_km: Mapped[float] = mapped_column(Float, nullable=True)
    estimated_delivery_time: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), nullable=True)
    optimized_route: Mapped[dict] = mapped_column(JSONB, nullable=True)

    created_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())

    delivery: Mapped["Delivery"] = relationship(back_populates="route_assignment")