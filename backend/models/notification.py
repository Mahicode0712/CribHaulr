import uuid
from typing import Annotated, Any

from sqlalchemy import CheckConstraint, ForeignKey, JSON, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

JsonDocument = JSON().with_variant(JSONB, "postgresql")
IndexedNotificationOrderId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), index=True),
]


class NotificationLog(TimestampMixin, Base):
    __tablename__ = "notifications_log"
    __table_args__ = (
        CheckConstraint(
            "channel IN ('email', 'whatsapp', 'sms')",
            name="ck_notifications_log_channel",
        ),
    )

    id: Mapped[UUIDPrimaryKey]
    order_id: Mapped[IndexedNotificationOrderId]
    channel: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    template: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="logged", server_default=text("'logged'")
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JsonDocument, nullable=False, default=dict, server_default=text("'{}'")
    )
