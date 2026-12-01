import uuid
from datetime import datetime
from typing import Annotated, Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

JsonDocument = JSON().with_variant(JSONB, "postgresql")
TagsList = JSON().with_variant(ARRAY(String(64)), "postgresql")

IndexedProductId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True),
]


class Product(TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price_paise >= 0", name="ck_products_price_nonnegative"),
        CheckConstraint("mrp_paise >= 0", name="ck_products_mrp_nonnegative"),
        CheckConstraint("cost_paise >= 0", name="ck_products_cost_nonnegative"),
        CheckConstraint("gst_rate >= 0 AND gst_rate <= 100", name="ck_products_gst_rate_range"),
        CheckConstraint("stock >= 0", name="ck_products_stock_nonnegative"),
        CheckConstraint(
            "reserved_stock >= 0", name="ck_products_reserved_stock_nonnegative"
        ),
        CheckConstraint(
            "reserved_stock <= stock", name="ck_products_reserved_stock_lte_stock"
        ),
        CheckConstraint(
            "low_stock_threshold >= 0", name="ck_products_low_stock_nonnegative"
        ),
    )

    id: Mapped[UUIDPrimaryKey]
    sku: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    mrp_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    gst_rate: Mapped[int] = mapped_column(
        Integer, nullable=False, default=18, server_default=text("18")
    )
    stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    reserved_stock: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    low_stock_threshold: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5, server_default=text("5")
    )
    images: Mapped[list[Any]] = mapped_column(
        JsonDocument, nullable=False, default=list, server_default=text("'[]'")
    )
    sprite_url: Mapped[str | None] = mapped_column(String(255))
    space_anchors: Mapped[dict[str, Any]] = mapped_column(
        JsonDocument, nullable=False, default=dict, server_default=text("'{}'")
    )
    tags: Mapped[list[str]] = mapped_column(
        TagsList, nullable=False, default=list
    )
    is_popular: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true"), index=True
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)


class ProductVibe(TimestampMixin, Base):
    __tablename__ = "product_vibes"
    __table_args__ = (
        UniqueConstraint("product_id", "vibe", name="uq_product_vibes_product_vibe"),
        CheckConstraint("weight >= 0 AND weight <= 1", name="ck_product_vibes_weight"),
    )

    id: Mapped[UUIDPrimaryKey]
    product_id: Mapped[IndexedProductId]
    vibe: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    weight: Mapped[float] = mapped_column(Numeric(3, 2), nullable=False)
