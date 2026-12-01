import uuid
from datetime import datetime
from typing import Annotated

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedReservationProductId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True),
]
IndexedReservationOrderId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True),
]
IndexedReservationUserId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]


class StockReservation(TimestampMixin, Base):
    __tablename__ = "stock_reservations"
    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_stock_reservations_qty_positive"),
        UniqueConstraint(
            "order_id", "product_id", name="uq_stock_reservations_order_product"
        ),
    )

    id: Mapped[UUIDPrimaryKey]
    product_id: Mapped[IndexedReservationProductId]
    order_id: Mapped[IndexedReservationOrderId]
    user_id: Mapped[IndexedReservationUserId]
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    released_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), index=True
    )
