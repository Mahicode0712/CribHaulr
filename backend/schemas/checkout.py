import re
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ShippingCheckRead(BaseModel):
    pincode: str
    serviceable: bool
    cod_available: bool
    estimated_days: int
    zone: str
    shipping_fee_paise: int
    message: str


class CheckoutItemInput(BaseModel):
    product_id: UUID
    qty: int = Field(ge=1, le=50)


class CheckoutQuoteRequest(BaseModel):
    box_id: UUID | None = None
    items: list[CheckoutItemInput] | None = Field(default=None, max_length=50)
    drop_slug: str | None = Field(default=None, max_length=100)
    coupon_code: str | None = Field(default=None, max_length=64)
    pincode: str | None = Field(default=None, max_length=16)
    payment_method: Literal["upi", "card", "cod"] = "upi"

    @model_validator(mode="after")
    def require_box_or_items(self) -> "CheckoutQuoteRequest":
        if self.box_id is None and not self.items:
            raise ValueError("Provide either box_id or items")
        return self


class QuotedLineItemRead(BaseModel):
    product_id: UUID
    name: str
    qty: int
    unit_price_paise: int
    gst_rate: int
    line_total_paise: int
    gst_paise: int


class CheckoutQuoteRead(BaseModel):
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int
    cod_fee_paise: int
    gst_paise: int
    total_paise: int
    coupon_code: str | None = None
    free_shipping_applied: bool
    line_items: list[QuotedLineItemRead]


class OrderAddressInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    phone: str = Field(min_length=8, max_length=32)
    line1: str = Field(min_length=1, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    hostel_block: str | None = Field(default=None, max_length=160)
    room_no: str | None = Field(default=None, max_length=64)
    college: str | None = Field(default=None, max_length=200)
    city: str = Field(min_length=1, max_length=120)
    state: str = Field(default="Delhi", min_length=1, max_length=120)
    pincode: str = Field(min_length=6, max_length=6)

    @field_validator("pincode")
    @classmethod
    def check_pincode(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.fullmatch(r"\d{6}", cleaned):
            raise ValueError("Enter a valid 6-digit PIN code")
        return cleaned


class OrderCreateRequest(BaseModel):
    box_id: UUID | None = None
    items: list[CheckoutItemInput] | None = Field(default=None, max_length=50)
    drop_slug: str | None = Field(default=None, max_length=100)
    address: OrderAddressInput
    guest_email: str | None = Field(default=None, max_length=255)
    guest_phone: str | None = Field(default=None, max_length=32)
    coupon_code: str | None = Field(default=None, max_length=64)
    payment_method: Literal["upi", "card", "cod"] = "upi"

    @model_validator(mode="after")
    def require_box_or_items(self) -> "OrderCreateRequest":
        if self.box_id is None and not self.items:
            raise ValueError("Provide either box_id or items")
        return self


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID | None
    name_snapshot: str
    unit_price_paise: int
    qty: int


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    razorpay_order_id: str | None
    razorpay_payment_id: str | None
    amount_paise: int
    status: str


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    guest_email: str | None = None
    guest_phone: str | None = None
    box_id: UUID | None = None
    address_snapshot: dict[str, Any]
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int
    gst_paise: int
    total_paise: int
    status: str
    payment_method: str
    tracking_id: str | None = None
    courier: str | None = None
    items: list[OrderItemRead]
    payment: PaymentRead | None = None
    razorpay_key_id: str | None = None
    guest_token: str | None = None
    created_at: datetime
    updated_at: datetime


class PaymentVerifyRequest(BaseModel):
    order_id: UUID
    razorpay_order_id: str = Field(min_length=1, max_length=120)
    razorpay_payment_id: str = Field(min_length=1, max_length=120)
    razorpay_signature: str = Field(min_length=1, max_length=256)
