import uuid
import enum
from sqlalchemy import String, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.base import TimestampMixin
from app.models.user import User
from app.models.vehicle import Vehicle


class DriverAvailabilityStatus(str, enum.Enum):
    available = "available"
    on_delivery = "on_delivery"
    suspended = "suspended"


class Driver(Base, TimestampMixin):
    __tablename__ = "drivers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    driver_name: Mapped[str] = mapped_column(String(255), nullable=False)
    license_number: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )
    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    vehicle_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="SET NULL"),
        nullable=True,
    )
    availability_status: Mapped[str] = mapped_column(
        SAEnum(
            DriverAvailabilityStatus,
            name="driver_status_enum",
            values_callable=lambda x: [e.value for e in x],
            native_enum=False,
        ),
        default=DriverAvailabilityStatus.available.value,
        nullable=False,
    )

    user: Mapped[User] = relationship("User", lazy="joined")
    vehicle: Mapped[Vehicle | None] = relationship("Vehicle", lazy="joined")