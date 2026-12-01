import uuid
from typing import Annotated

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedMovementProductId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True),
]
IndexedMovementOrderId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("orders.id", ondelete="SET NULL"), index=True),
]
IndexedMovementUserId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]


class StockMovement(TimestampMixin, Base):
    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("qty_change <> 0", name="ck_stock_movements_qty_nonzero"),
        CheckConstraint("stock_after >= 0", name="ck_stock_movements_stock_nonnegative"),
    )

    id: Mapped[UUIDPrimaryKey]
    product_id: Mapped[IndexedMovementProductId]
    type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    qty_change: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    note: Mapped[str | None] = mapped_column(String(1000))
    order_id: Mapped[IndexedMovementOrderId]
    user_id: Mapped[IndexedMovementUserId]
