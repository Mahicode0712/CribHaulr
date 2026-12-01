import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _strip_or_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


class ProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None = None
    name: str | None
    phone: str | None
    college: str | None
    role: str
    referral_code: str | None
    referred_by: UUID | None
    created_at: datetime
    updated_at: datetime


class ProfilePatch(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=32)
    college: str | None = Field(default=None, max_length=200)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        value = _strip_or_none(value)
        if value is not None and not re.fullmatch(r"[+\d\s-]{8,20}", value):
            raise ValueError("Enter a valid phone number")
        return value


class AddressCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    phone: str = Field(min_length=8, max_length=32)
    line1: str | None = Field(default=None, max_length=255)
    address_line1: str | None = Field(default=None, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    address_line2: str | None = Field(default=None, max_length=255)
    hostel_block: str | None = Field(default=None, max_length=160)
    room_no: str | None = Field(default=None, max_length=64)
    city: str = Field(min_length=1, max_length=120)
    state: str = Field(default="Delhi", min_length=1, max_length=120)
    pincode: str | None = Field(default=None, max_length=16)
    postal_code: str | None = Field(default=None, max_length=16)
    is_default: bool = False

    @model_validator(mode="after")
    def normalize_aliases(self) -> "AddressCreate":
        resolved_line1 = _strip_or_none(self.line1) or _strip_or_none(self.address_line1)
        if not resolved_line1:
            raise ValueError("Address line1 is required")
        self.address_line1 = resolved_line1
        self.line1 = resolved_line1

        resolved_line2 = _strip_or_none(self.line2) or _strip_or_none(self.address_line2)
        self.address_line2 = resolved_line2
        self.line2 = resolved_line2

        resolved_pin = _strip_or_none(self.pincode) or _strip_or_none(self.postal_code)
        if not resolved_pin or not re.fullmatch(r"\d{6}", resolved_pin):
            raise ValueError("Enter a valid 6-digit Indian pincode")
        self.postal_code = resolved_pin
        self.pincode = resolved_pin
        return self


class AddressPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    phone: str | None = Field(default=None, min_length=8, max_length=32)
    line1: str | None = Field(default=None, max_length=255)
    address_line1: str | None = Field(default=None, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    address_line2: str | None = Field(default=None, max_length=255)
    hostel_block: str | None = Field(default=None, max_length=160)
    room_no: str | None = Field(default=None, max_length=64)
    city: str | None = Field(default=None, min_length=1, max_length=120)
    state: str | None = Field(default=None, min_length=1, max_length=120)
    pincode: str | None = Field(default=None, max_length=16)
    postal_code: str | None = Field(default=None, max_length=16)
    is_default: bool | None = None

    @field_validator("pincode", "postal_code")
    @classmethod
    def validate_pin(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not re.fullmatch(r"\d{6}", stripped):
            raise ValueError("Enter a valid 6-digit Indian pincode")
        return stripped


class AddressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    phone: str
    address_line1: str
    address_line2: str | None
    hostel_block: str | None
    room_no: str | None
    city: str
    state: str
    postal_code: str
    country: str
    is_default: bool
    created_at: datetime
    updated_at: datetime


class ReferralSummaryRead(BaseModel):
    referral_code: str
    referred_by: UUID | None
    total_referrals: int
    pending_referrals: int
    rewarded_referrals: int
    total_reward_paise: int


class ReferralApplyInput(BaseModel):
    code: str = Field(min_length=3, max_length=32)


class ClaimGuestDataInput(BaseModel):
    guest_token: str | None = Field(default=None, max_length=128)
    guest_tokens: list[str] = Field(default_factory=list, max_length=20)


class ClaimGuestDataResult(BaseModel):
    claimed_boxes: int
    claimed_orders: int
