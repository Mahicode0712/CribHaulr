import uuid
from typing import Annotated, Any

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

JsonDocument = JSON().with_variant(JSONB, "postgresql")
IndexedOrderEventOrderId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True),
]
IndexedOrderEventUserId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]


class OrderEvent(TimestampMixin, Base):
    __tablename__ = "order_events"

    id: Mapped[UUIDPrimaryKey]
    order_id: Mapped[IndexedOrderEventOrderId]
    type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    data: Mapped[dict[str, Any]] = mapped_column(
        JsonDocument, nullable=False, default=dict
    )
    user_id: Mapped[IndexedOrderEventUserId]
