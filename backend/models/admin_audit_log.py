import uuid
from typing import Annotated, Any

from sqlalchemy import ForeignKey, JSON, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

JsonDocument = JSON().with_variant(JSONB, "postgresql")
IndexedAuditActorId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]


class AdminAuditLog(TimestampMixin, Base):
    __tablename__ = "admin_audit_logs"

    id: Mapped[UUIDPrimaryKey]
    actor_id: Mapped[IndexedAuditActorId]
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_id: Mapped[str | None] = mapped_column(String(100), index=True)
    before_state: Mapped[dict[str, Any] | None] = mapped_column(JsonDocument)
    after_state: Mapped[dict[str, Any] | None] = mapped_column(JsonDocument)
    ip_address: Mapped[str | None] = mapped_column(String(45))
