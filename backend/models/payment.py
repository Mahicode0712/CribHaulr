import uuid
from typing import Annotated, Any

from sqlalchemy import CheckConstraint, ForeignKey, Integer, JSON, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

JsonDocument = JSON().with_variant(JSONB, "postgresql")
IndexedPaymentOrderId = Annotated[
    uuid.UUID,
    mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), unique=True, index=True
    ),
]


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount_paise >= 0", name="ck_payments_amount_nonnegative"),
        CheckConstraint(
            "status IN ('created', 'authorized', 'captured', 'failed', 'refunded')",
            name="ck_payments_status",
        ),
    )

    id: Mapped[UUIDPrimaryKey]
    order_id: Mapped[IndexedPaymentOrderId]
    razorpay_order_id: Mapped[str | None] = mapped_column(
        String(100), unique=True, index=True
    )
    razorpay_payment_id: Mapped[str | None] = mapped_column(
        String(100), unique=True, index=True
    )
    razorpay_signature: Mapped[str | None] = mapped_column(String(256))
    amount_paise: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(
        JsonDocument, nullable=False, default=dict, server_default=text("'{}'")
    )
