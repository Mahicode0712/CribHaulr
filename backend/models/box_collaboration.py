import uuid
from typing import Annotated

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedCollabBoxId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("boxes.id", ondelete="CASCADE"), index=True),
]
IndexedCollabUserId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True),
]
IndexedVoteProductId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True),
]


class BoxCollaborator(TimestampMixin, Base):
    __tablename__ = "box_collaborators"
    __table_args__ = (
        CheckConstraint(
            "user_id IS NOT NULL OR guest_token IS NOT NULL",
            name="ck_box_collaborators_actor",
        ),
        CheckConstraint(
            "role IN ('owner', 'editor', 'viewer')",
            name="ck_box_collaborators_role",
        ),
    )

    id: Mapped[UUIDPrimaryKey]
    box_id: Mapped[IndexedCollabBoxId]
    user_id: Mapped[IndexedCollabUserId]
    guest_token: Mapped[str | None] = mapped_column(String(128), index=True)
    display_name: Mapped[str | None] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(
        String(24), nullable=False, default="editor", server_default=text("'editor'")
    )


class BoxVote(TimestampMixin, Base):
    __tablename__ = "box_votes"
    __table_args__ = (
        CheckConstraint("value IN (-1, 1)", name="ck_box_votes_value"),
        UniqueConstraint("box_id", "product_id", "voter_id", name="uq_box_votes_voter"),
    )

    id: Mapped[UUIDPrimaryKey]
    box_id: Mapped[IndexedCollabBoxId]
    product_id: Mapped[IndexedVoteProductId]
    voter_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    value: Mapped[int] = mapped_column(Integer, nullable=False)
