import uuid
from typing import Annotated

from sqlalchemy import Boolean, ForeignKey, String, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedProfileId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True),
]


class Address(TimestampMixin, Base):
    __tablename__ = "addresses"

    id: Mapped[UUIDPrimaryKey]
    user_id: Mapped[IndexedProfileId]
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    address_line1: Mapped[str] = mapped_column(String(255), nullable=False)
    address_line2: Mapped[str | None] = mapped_column(String(255))
    hostel_block: Mapped[str | None] = mapped_column(String(160))
    room_no: Mapped[str | None] = mapped_column(String(64))
    city: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str] = mapped_column(String(120), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(16), nullable=False)
    country: Mapped[str] = mapped_column(
        String(2), nullable=False, default="IN", server_default=text("'IN'")
    )
    is_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
