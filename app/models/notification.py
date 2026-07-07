import uuid
import enum
from sqlalchemy import Text, Boolean, ForeignKey, Enum as SAEnum, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.models.base import Base


class NotificationType(str, enum.Enum):
    assigned = "assigned"
    started = "started"
    delayed = "delayed"
    completed = "completed"
    cancelled = "cancelled"


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), index=True)
    delivery_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("deliveries.id"), nullable=True)

    type: Mapped[NotificationType] = mapped_column(SAEnum(NotificationType, name="notification_type_enum"))
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped["TIMESTAMP"] = mapped_column(TIMESTAMP(timezone=True), server_default=func.now())