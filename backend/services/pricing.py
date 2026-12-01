from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.models.coupon import Coupon
from backend.models.drop import Drop, DropItem
from backend.models.product import Product


@dataclass(frozen=True)
class PricedLineItem:
    product_id: UUID
    name: str
    qty: int
    unit_price_paise: int
    gst_rate: int
    line_total_paise: int
    gst_paise: int
    drop_item_id: UUID | None = None


@dataclass(frozen=True)
class PricingBreakdown:
    subtotal_paise: int
    discount_paise: int
    shipping_paise: int
    cod_fee_paise: int
    gst_paise: int
    total_paise: int
    coupon: Coupon | None
    line_items: list[PricedLineItem]


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


async def validate_coupon(
    session: AsyncSession, code: str | None, subtotal_paise: int
) -> Coupon | None:
    if not code or not code.strip():
        return None
    normalized = code.strip().upper()
    coupon = await session.scalar(select(Coupon).where(Coupon.code == normalized))
    if coupon is None or not coupon.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_COUPON", "message": "Coupon code is invalid or inactive"},
        )
    now = datetime.now(UTC)
    if coupon.starts_at and now < _as_utc(coupon.starts_at):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "COUPON_NOT_STARTED", "message": "Coupon is not active yet"},
        )
    if coupon.expires_at and now > _as_utc(coupon.expires_at):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "COUPON_EXPIRED", "message": "Coupon has expired"},
        )
    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "COUPON_EXHAUSTED", "message": "Coupon usage limit reached"},
        )
    if subtotal_paise < coupon.min_order_paise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "COUPON_MIN_ORDER",
                "message": f"Minimum order of ₹{coupon.min_order_paise // 100} required for this coupon",
            },
        )
    return coupon


def compute_coupon_discount(coupon: Coupon | None, subtotal_paise: int) -> int:
    if coupon is None or subtotal_paise <= 0:
        return 0
    if coupon.type == "percent":
        discount = (subtotal_paise * coupon.value) // 100
    else:
        discount = coupon.value
    if coupon.max_discount_paise is not None:
        discount = min(discount, coupon.max_discount_paise)
    return min(max(discount, 0), subtotal_paise)


async def price_items(
    session: AsyncSession,
    *,
    requested_items: list[tuple[UUID, int]],
    payment_method: str = "upi",
    coupon_code: str | None = None,
    drop_slug: str | None = None,
) -> PricingBreakdown:
    if not requested_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_CART", "message": "At least one item is required"},
        )

    settings = get_settings()
    drop_items_by_product: dict[UUID, DropItem] = {}
    if drop_slug:
        now = datetime.now(UTC)
        drop = await session.scalar(
            select(Drop).where(Drop.slug == drop_slug, Drop.is_active.is_(True))
        )
        if drop is None or now < _as_utc(drop.starts_at) or now > _as_utc(drop.ends_at):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "DROP_UNAVAILABLE", "message": "This seasonal drop is not currently live"},
            )
        drop_rows = (
            await session.scalars(select(DropItem).where(DropItem.drop_id == drop.id))
        ).all()
        drop_items_by_product = {di.product_id: di for di in drop_rows}

    product_ids = [pid for pid, _ in requested_items]
    products = (
        await session.scalars(
            select(Product).where(
                Product.id.in_(product_ids),
                Product.is_active.is_(True),
                Product.deleted_at.is_(None),
            )
        )
    ).all()
    products_by_id = {p.id: p for p in products}
    if len(products_by_id) != len(set(product_ids)):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "One or more products are unavailable"},
        )

    line_items: list[PricedLineItem] = []
    subtotal_paise = 0
    total_gst_paise = 0

    for pid, qty in requested_items:
        product = products_by_id[pid]
        drop_item = drop_items_by_product.get(pid)
        unit_price = drop_item.drop_price_paise if drop_item else product.price_paise
        line_total = unit_price * qty
        rate = product.gst_rate if product.gst_rate is not None else settings.default_gst_rate
        if settings.gst_inclusive:
            gst = round(line_total * rate / (100 + rate)) if rate > 0 else 0
        else:
            gst = round(line_total * rate / 100) if rate > 0 else 0

        subtotal_paise += line_total
        total_gst_paise += gst
        line_items.append(
            PricedLineItem(
                product_id=pid,
                name=product.name,
                qty=qty,
                unit_price_paise=unit_price,
                gst_rate=rate,
                line_total_paise=line_total,
                gst_paise=gst,
                drop_item_id=drop_item.id if drop_item else None,
            )
        )

    coupon = await validate_coupon(session, coupon_code, subtotal_paise)
    discount_paise = compute_coupon_discount(coupon, subtotal_paise)
    shipping_paise = (
        0
        if subtotal_paise >= settings.free_shipping_threshold_paise
        else settings.flat_shipping_fee_paise
    )
    cod_fee_paise = settings.cod_fee_paise if payment_method == "cod" else 0
    additive_gst = 0 if settings.gst_inclusive else total_gst_paise
    total_paise = max(0, subtotal_paise - discount_paise + shipping_paise + cod_fee_paise + additive_gst)

    if payment_method == "cod" and total_paise > settings.cod_max_order_paise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "COD_LIMIT_EXCEEDED",
                "message": f"Cash on Delivery is available up to ₹{settings.cod_max_order_paise // 100}",
            },
        )

    return PricingBreakdown(
        subtotal_paise=subtotal_paise,
        discount_paise=discount_paise,
        shipping_paise=shipping_paise,
        cod_fee_paise=cod_fee_paise,
        gst_paise=total_gst_paise,
        total_paise=total_paise,
        coupon=coupon,
        line_items=line_items,
    )
