import uuid
from typing import Annotated

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base, TimestampMixin, UUIDPrimaryKey

IndexedReferrerProfileId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True),
]
IndexedReferredProfileId = Annotated[
    uuid.UUID,
    mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), unique=True, index=True),
]


class Referral(TimestampMixin, Base):
    __tablename__ = "referrals"
    __table_args__ = (
        CheckConstraint("reward_paise >= 0", name="ck_referrals_reward_nonnegative"),
        CheckConstraint("status IN ('pending', 'rewarded')", name="ck_referrals_status"),
        CheckConstraint("referrer_id <> referred_id", name="ck_referrals_no_self"),
        UniqueConstraint("referrer_id", "referred_id", name="uq_referrals_pair"),
    )

    id: Mapped[UUIDPrimaryKey]
    referrer_id: Mapped[IndexedReferrerProfileId]
    referred_id: Mapped[IndexedReferredProfileId]
    reward_paise: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5000, server_default=text("5000")
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending", server_default=text("'pending'"), index=True
    )
