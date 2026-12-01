import enum
import uuid
from typing import Annotated

from sqlalchemy import CheckConstraint, ForeignKey, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"
    STAFF = "staff"
    MANAGER = "manager"
    OWNER = "owner"


ADMIN_ROLES = frozenset({
    UserRole.ADMIN,
    UserRole.STAFF,
    UserRole.MANAGER,
    UserRole.OWNER,
})

IndexedReferrerId = Annotated[
    uuid.UUID | None,
    mapped_column(ForeignKey("profiles.id", ondelete="SET NULL"), index=True),
]


class Profile(TimestampMixin, Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint(
            "role IN ('customer', 'admin', 'staff', 'manager', 'owner')",
            name="ck_profiles_role",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    name: Mapped[str | None] = mapped_column(String(160))
    phone: Mapped[str | None] = mapped_column(String(32))
    college: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=UserRole.CUSTOMER.value,
        server_default=text("'customer'"),
    )
    referral_code: Mapped[str | None] = mapped_column(
        String(32), unique=True, index=True
    )
    referred_by: Mapped[IndexedReferrerId]
