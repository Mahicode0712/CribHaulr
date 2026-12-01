from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AdminInventoryItem(BaseModel):
    id: UUID
    sku: str
    name: str
    category: str
    price_paise: int | None
    cost_paise: int | None
    stock: int
    reserved: int
    available: int
    low_stock_threshold: int
    is_active: bool


class AdminInventoryPage(BaseModel):
    items: list[AdminInventoryItem]
    total: int
    limit: int
    offset: int


class StockAdjustmentInput(BaseModel):
    qty_change: int
    type: Literal["restock", "return", "damage", "loss", "correction"]
    reason: str = Field(min_length=1, max_length=255)
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("qty_change")
    @classmethod
    def reject_zero_change(cls, value: int) -> int:
        if value == 0:
            raise ValueError("qty_change must not be zero")
        return value

    @field_validator("reason")
    @classmethod
    def reject_blank_reason(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("reason must not be blank")
        return value


class StockAdjustmentResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    type: str
    qty_change: int
    stock_after: int
    reason: str
    note: str | None
    created_at: datetime


class OrderEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    order_id: UUID
    type: str
    data: dict[str, object]
    user_id: UUID | None
    created_at: datetime


class ProductVibeWeightInput(BaseModel):
    vibe: str = Field(min_length=1, max_length=80)
    weight: float = Field(ge=0.0, le=1.0)


class AdminProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    category: str = Field(min_length=1, max_length=80)
    price_paise: int = Field(ge=0)
    mrp_paise: int = Field(ge=0)
    cost_paise: int = Field(ge=0)
    gst_rate: int = Field(default=18, ge=0, le=100)
    stock: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=5, ge=0)
    images: list[str] = Field(default_factory=list)
    sprite_url: str | None = None
    space_anchors: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    is_popular: bool = False
    is_active: bool = True
    vibes: list[ProductVibeWeightInput] = Field(default_factory=list)


class AdminProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=80)
    price_paise: int | None = Field(default=None, ge=0)
    mrp_paise: int | None = Field(default=None, ge=0)
    cost_paise: int | None = Field(default=None, ge=0)
    gst_rate: int | None = Field(default=None, ge=0, le=100)
    low_stock_threshold: int | None = Field(default=None, ge=0)
    images: list[str] | None = None
    sprite_url: str | None = None
    space_anchors: dict[str, Any] | None = None
    tags: list[str] | None = None
    is_popular: bool | None = None
    is_active: bool | None = None
    vibes: list[ProductVibeWeightInput] | None = None


class CSVImportResult(BaseModel):
    created: int
    updated: int
    errors: list[str] = Field(default_factory=list)


class AdminOrderSummary(BaseModel):
    id: UUID
    user_id: UUID | None
    customer_name: str
    customer_location: str
    guest_email: str | None
    guest_phone: str | None
    item_count: int
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int
    gst_paise: int
    total_paise: int
    status: str
    payment_method: str
    tracking_id: str | None
    courier: str | None
    created_at: datetime


class AdminOrderPage(BaseModel):
    items: list[AdminOrderSummary]
    total: int
    limit: int
    offset: int


class AdminOrderStatusPatch(BaseModel):
    status: Literal["pending", "paid", "packed", "shipped", "delivered", "cancelled", "refunded"]
    note: str | None = Field(default=None, max_length=500)


class AdminOrderShipInput(BaseModel):
    tracking_id: str = Field(min_length=1, max_length=120)
    courier: str = Field(min_length=1, max_length=120)


class AdminOrderRefundInput(BaseModel):
    reason: str = Field(min_length=1, max_length=255)
    restock: bool = True


class AdminDropItemInput(BaseModel):
    product_id: UUID
    drop_price_paise: int = Field(ge=0)
    drop_stock: int = Field(ge=0)


class AdminDropCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=100)
    title: str = Field(min_length=2, max_length=200)
    subtitle: str | None = Field(default=None, max_length=200)
    badge: str | None = Field(default=None, max_length=80)
    description: str | None = None
    vibe_id: str | None = Field(default=None, max_length=80)
    bundle_price_paise: int | None = Field(default=None, ge=0)
    banner_image: str | None = Field(default=None, max_length=255)
    starts_at: datetime
    ends_at: datetime
    is_active: bool = True
    items: list[AdminDropItemInput] = Field(default_factory=list)


class AdminDropPatch(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    subtitle: str | None = Field(default=None, max_length=200)
    badge: str | None = Field(default=None, max_length=80)
    description: str | None = None
    vibe_id: str | None = Field(default=None, max_length=80)
    bundle_price_paise: int | None = Field(default=None, ge=0)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool | None = None
    items: list[AdminDropItemInput] | None = None


class AdminCouponCreate(BaseModel):
    code: str = Field(min_length=2, max_length=64)
    type: Literal["percent", "flat"]
    value: int = Field(gt=0)
    min_order_paise: int = Field(default=0, ge=0)
    max_discount_paise: int | None = Field(default=None, ge=0)
    usage_limit: int | None = Field(default=None, ge=1)
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    is_active: bool = True


class AdminCouponPatch(BaseModel):
    type: Literal["percent", "flat"] | None = None
    value: int | None = Field(default=None, gt=0)
    min_order_paise: int | None = Field(default=None, ge=0)
    max_discount_paise: int | None = Field(default=None, ge=0)
    usage_limit: int | None = Field(default=None, ge=1)
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    is_active: bool | None = None


class AdminCouponRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    type: str
    value: int
    min_order_paise: int
    max_discount_paise: int | None
    usage_limit: int | None
    used_count: int
    starts_at: datetime | None
    expires_at: datetime | None
    is_active: bool
    created_at: datetime


class DailyRevenuePoint(BaseModel):
    date: str
    orders: int
    revenue_paise: int


class TopProductStat(BaseModel):
    product_id: UUID | None
    name: str
    units_sold: int
    revenue_paise: int


class VibeShareStat(BaseModel):
    vibe: str
    boxes: int
    share_percent: int


class AdminAlertItem(BaseModel):
    severity: Literal["warning", "critical", "info"]
    title: str
    detail: str
    href: str


class AdminStatsRead(BaseModel):
    today_orders: int
    today_revenue_paise: int
    total_revenue_paise: int
    aov_paise: int
    pending_orders: int
    cod_pending_orders: int
    low_stock_count: int
    out_of_stock_count: int
    total_boxes: int
    shared_boxes: int
    share_rate_percent: float
    avg_box_size: float
    orders_by_status: dict[str, int]
    daily_series: list[DailyRevenuePoint]
    top_products: list[TopProductStat]
    top_vibes: list[VibeShareStat]
    recent_orders: list[AdminOrderSummary]
    alerts: list[AdminAlertItem]


class AdminAuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_id: UUID | None
    action: str
    resource_type: str
    resource_id: str | None
    before_state: dict[str, Any] | None
    after_state: dict[str, Any] | None
    ip_address: str | None
    created_at: datetime


class AdminCustomerRead(BaseModel):
    id: UUID
    name: str | None
    phone: str | None
    college: str | None
    role: str
    referral_code: str | None
    order_count: int
    total_spent_paise: int
    created_at: datetime
