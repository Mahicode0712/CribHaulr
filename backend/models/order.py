import uuid
from typing import Annotated, Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, JSON, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

JsonDocument = JSON().with_variant(JSONB, "postgresql")
IndexedOrderUserId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]
IndexedOrderBoxId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("boxes.id", ondelete="SET NULL"), index=True),
]
IndexedOrderCouponId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("coupons.id", ondelete="SET NULL"), index=True),
]
IndexedOrderId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True),
]
IndexedOrderProductId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("products.id", ondelete="SET NULL"), index=True),
]


class Order(TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("subtotal_paise >= 0", name="ck_orders_subtotal_nonnegative"),
        CheckConstraint("discount_paise >= 0", name="ck_orders_discount_nonnegative"),
        CheckConstraint("shipping_paise >= 0", name="ck_orders_shipping_nonnegative"),
        CheckConstraint("gst_paise >= 0", name="ck_orders_gst_nonnegative"),
        CheckConstraint("total_paise >= 0", name="ck_orders_total_nonnegative"),
        CheckConstraint(
            "status IN ('pending', 'paid', 'packed', 'shipped', 'delivered', 'cancelled', 'refunded')",
            name="ck_orders_status",
        ),
        Index("ix_orders_user_status", "user_id", "status"),
    )

    id: Mapped[UUIDPrimaryKey]
    user_id: Mapped[IndexedOrderUserId]
    guest_token: Mapped[str | None] = mapped_column(String(128), index=True)
    guest_email: Mapped[str | None] = mapped_column(String(255))
    guest_phone: Mapped[str | None] = mapped_column(String(32))
    box_id: Mapped[IndexedOrderBoxId]
    address_snapshot: Mapped[dict[str, Any]] = mapped_column(JsonDocument, nullable=False)
    subtotal_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    shipping_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    gst_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    total_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    coupon_id: Mapped[IndexedOrderCouponId]
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", server_default=text("'pending'"), index=True
    )
    payment_method: Mapped[str] = mapped_column(String(32), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    tracking_id: Mapped[str | None] = mapped_column(String(120))
    courier: Mapped[str | None] = mapped_column(String(120))


class OrderItem(TimestampMixin, Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("unit_price_paise >= 0", name="ck_order_items_price_nonnegative"),
        CheckConstraint("qty > 0", name="ck_order_items_qty_positive"),
    )

    id: Mapped[UUIDPrimaryKey]
    order_id: Mapped[IndexedOrderId]
    product_id: Mapped[IndexedOrderProductId]
    name_snapshot: Mapped[str] = mapped_column(String(200), nullable=False)
    unit_price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
