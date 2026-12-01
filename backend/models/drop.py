import uuid
from datetime import datetime
from typing import Annotated

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedDropId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("drops.id", ondelete="CASCADE"), index=True),
]
IndexedDropProductId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True),
]


class Drop(TimestampMixin, Base):
    __tablename__ = "drops"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="ck_drops_window"),
    )

    id: Mapped[UUIDPrimaryKey]
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(200))
    badge: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    vibe_id: Mapped[str | None] = mapped_column(String(80))
    bundle_price_paise: Mapped[int | None] = mapped_column(Integer)
    banner_image: Mapped[str | None] = mapped_column(String(255))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true"), index=True
    )


class DropItem(TimestampMixin, Base):
    __tablename__ = "drop_items"
    __table_args__ = (
        CheckConstraint("drop_price_paise >= 0", name="ck_drop_items_price_nonnegative"),
        CheckConstraint("drop_stock >= 0", name="ck_drop_items_stock_nonnegative"),
        UniqueConstraint("drop_id", "product_id", name="uq_drop_items_drop_product"),
    )

    id: Mapped[UUIDPrimaryKey]
    drop_id: Mapped[IndexedDropId]
    product_id: Mapped[IndexedDropProductId]
    drop_price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    drop_stock: Mapped[int] = mapped_column(Integer, nullable=False)
