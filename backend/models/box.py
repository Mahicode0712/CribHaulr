import uuid
from typing import Annotated

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedOwnerId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]
IndexedBoxId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("boxes.id", ondelete="CASCADE"), index=True),
]
IndexedBoxProductId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("products.id", ondelete="RESTRICT"), index=True),
]


class Box(TimestampMixin, Base):
    __tablename__ = "boxes"
    __table_args__ = (
        CheckConstraint("budget_tier > 0", name="ck_boxes_budget_tier_positive"),
        CheckConstraint("total_paise >= 0", name="ck_boxes_total_nonnegative"),
        CheckConstraint(
            "vibe_score >= 0 AND vibe_score <= 100", name="ck_boxes_vibe_score_range"
        ),
        CheckConstraint(
            "status IN ('draft', 'saved', 'ordered')", name="ck_boxes_status"
        ),
        CheckConstraint(
            "owner_id IS NOT NULL OR guest_token IS NOT NULL",
            name="ck_boxes_owner_or_guest",
        ),
    )

    id: Mapped[UUIDPrimaryKey]
    owner_id: Mapped[IndexedOwnerId]
    guest_token: Mapped[str | None] = mapped_column(String(128), index=True)
    name: Mapped[str | None] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="draft", server_default=text("'draft'"), index=True
    )
    space: Mapped[str] = mapped_column(String(80), nullable=False)
    budget_tier: Mapped[int] = mapped_column(Integer, nullable=False)
    vibe: Mapped[str] = mapped_column(String(80), nullable=False)
    total_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    vibe_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    share_slug: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)
    invite_token: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)


class BoxItem(TimestampMixin, Base):
    __tablename__ = "box_items"
    __table_args__ = (
        CheckConstraint("qty > 0", name="ck_box_items_qty_positive"),
        UniqueConstraint("box_id", "product_id", name="uq_box_items_box_product"),
    )

    id: Mapped[UUIDPrimaryKey]
    box_id: Mapped[IndexedBoxId]
    product_id: Mapped[IndexedBoxProductId]
    qty: Mapped[int] = mapped_column(Integer, nullable=False)
    added_by: Mapped[str | None] = mapped_column(String(128))
