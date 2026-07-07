import uuid
from typing import TYPE_CHECKING
from sqlalchemy import Float, String, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.delivery import Delivery


class TrackingLocation(Base):
    __tablename__ = "tracking_locations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("deliveries.id"), index=True)
    driver_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("drivers.id"), index=True)

    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    speed: Mapped[float] = mapped_column(Float, nullable=True)
    delivery_status: Mapped[str] = mapped_column(String, nullable=True)

    recorded_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())

    delivery: Mapped["Delivery"] = relationship(back_populates="tracking_points")