import hmac
import json
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import AuthenticatedUser, get_current_user, get_optional_user
from backend.core.config import get_settings
from backend.core.database import get_session
from backend.core.security import generate_signed_guest_token
from backend.models.box import Box, BoxItem
from backend.models.coupon import Coupon
from backend.models.drop import DropItem
from backend.models.order import Order, OrderItem
from backend.models.order_event import OrderEvent
from backend.models.payment import Payment
from backend.models.product import Product
from backend.models.referral import Referral
from backend.models.stock_reservation import StockReservation
from backend.schemas.checkout import (
    CheckoutItemInput,
    CheckoutQuoteRead,
    CheckoutQuoteRequest,
    OrderCreateRequest,
    OrderItemRead,
    OrderRead,
    PaymentRead,
    PaymentVerifyRequest,
    QuotedLineItemRead,
    ShippingCheckRead,
)
from backend.services.inventory import adjust_stock, reserve_order_stock
from backend.services.notifications import notify_order_event
from backend.services.pricing import price_items
from backend.services.razorpay_client import (
    get_razorpay_gateway,
    verify_payment_signature,
    verify_webhook_signature,
)
from backend.services.shipping import get_shipping_provider

router = APIRouter(prefix="/api/v1", tags=["checkout"])
DbSession = Annotated[AsyncSession, Depends(get_session)]


async def _resolve_requested_items(
    session: AsyncSession,
    *,
    box_id: UUID | None,
    items: list[CheckoutItemInput] | None,
    user: AuthenticatedUser | None,
    guest_token: str | None,
) -> list[tuple[UUID, int]]:
    if items:
        aggregated: dict[UUID, int] = {}
        for item in items:
            aggregated[item.product_id] = aggregated.get(item.product_id, 0) + item.qty
        return list(aggregated.items())

    if box_id is not None:
        box = await session.get(Box, box_id)
        if box is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Box not found"},
            )
        if box.owner_id is not None:
            if user is None or user.id != box.owner_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"code": "NOT_FOUND", "message": "Box not found"},
                )
        elif (
            guest_token is None
            or box.guest_token is None
            or not hmac.compare_digest(guest_token, box.guest_token)
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "NOT_FOUND", "message": "Box not found"},
            )
        box_items = (
            await session.scalars(select(BoxItem).where(BoxItem.box_id == box.id))
        ).all()
        return [(bi.product_id, bi.qty) for bi in box_items]

    return []


async def _order_read(
    session: AsyncSession, order: Order, *, include_guest_token: str | None = None
) -> OrderRead:
    items = (
        await session.scalars(
            select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id)
        )
    ).all()
    payment = await session.scalar(select(Payment).where(Payment.order_id == order.id))
    return OrderRead(
        id=order.id,
        user_id=order.user_id,
        guest_email=order.guest_email,
        guest_phone=order.guest_phone,
        box_id=order.box_id,
        address_snapshot=order.address_snapshot,
        subtotal_paise=order.subtotal_paise,
        discount_paise=order.discount_paise,
        shipping_paise=order.shipping_paise,
        gst_paise=order.gst_paise,
        total_paise=order.total_paise,
        status=order.status,
        payment_method=order.payment_method,
        tracking_id=order.tracking_id,
        courier=order.courier,
        items=[OrderItemRead.model_validate(i) for i in items],
        payment=PaymentRead.model_validate(payment) if payment else None,
        razorpay_key_id=get_settings().razorpay_key_id,
        guest_token=include_guest_token,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


async def _confirm_order_paid(
    session: AsyncSession,
    order: Order,
    payment: Payment,
    *,
    razorpay_payment_id: str,
    razorpay_signature: str | None = None,
    raw_payload: dict | None = None,
) -> None:
    if order.status == "paid":
        return

    order_items = (
        await session.scalars(select(OrderItem).where(OrderItem.order_id == order.id))
    ).all()
    for item in order_items:
        if item.product_id is not None:
            await adjust_stock(
                session,
                item.product_id,
                -item.qty,
                "sale",
                reason="Order payment captured",
                order_id=order.id,
                user_id=order.user_id,
            )

    payment.razorpay_payment_id = razorpay_payment_id
    if razorpay_signature is not None:
        payment.razorpay_signature = razorpay_signature
    if raw_payload is not None:
        payment.raw_payload = raw_payload
    payment.status = "captured"
    order.status = "paid"

    if order.box_id is not None:
        box = await session.get(Box, order.box_id)
        if box is not None:
            box.status = "ordered"

    if order.user_id is not None:
        pending_ref = await session.scalar(
            select(Referral).where(
                Referral.referred_id == order.user_id,
                Referral.status == "pending",
            )
        )
        if pending_ref is not None:
            pending_ref.status = "rewarded"

    session.add(
        OrderEvent(
            order_id=order.id,
            type="payment.captured",
            data={"razorpay_payment_id": razorpay_payment_id, "amount_paise": order.total_paise},
            user_id=order.user_id,
        )
    )

    email = order.guest_email or (
        order.address_snapshot.get("email") if isinstance(order.address_snapshot, dict) else None
    )
    phone = order.guest_phone or (
        order.address_snapshot.get("phone") if isinstance(order.address_snapshot, dict) else None
    )
    await notify_order_event(
        session,
        order_id=order.id,
        template="order_confirmed",
        email=email,
        phone=phone,
        payload={"order_id": str(order.id), "total_paise": order.total_paise},
    )


async def _release_order_reservations(session: AsyncSession, order: Order) -> None:
    reservations = (
        await session.scalars(
            select(StockReservation).where(
                StockReservation.order_id == order.id,
                StockReservation.released_at.is_(None),
            )
        )
    ).all()
    now = datetime.now(UTC)
    for res in reservations:
        await session.execute(
            update(Product)
            .where(Product.id == res.product_id, Product.reserved_stock >= res.qty)
            .values(reserved_stock=Product.reserved_stock - res.qty)
        )
        res.released_at = now


@router.get("/shipping/check", response_model=ShippingCheckRead)
async def check_shipping(
    pincode: Annotated[str, Query(min_length=4, max_length=16)],
    subtotal_paise: Annotated[int, Query(ge=0)] = 0,
) -> ShippingCheckRead:
    result = await get_shipping_provider().check_pincode(pincode, subtotal_paise)
    return ShippingCheckRead(
        pincode=result.pincode,
        serviceable=result.serviceable,
        cod_available=result.cod_available,
        estimated_days=result.estimated_days,
        zone=result.zone,
        shipping_fee_paise=result.shipping_fee_paise,
        message=result.message,
    )


@router.post("/checkout/quote", response_model=CheckoutQuoteRead)
async def checkout_quote(
    payload: CheckoutQuoteRequest,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> CheckoutQuoteRead:
    requested = await _resolve_requested_items(
        session,
        box_id=payload.box_id,
        items=payload.items,
        user=user,
        guest_token=x_guest_token,
    )
    if payload.pincode:
        ship = await get_shipping_provider().check_pincode(payload.pincode)
        if not ship.serviceable:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "PINCODE_NOT_SERVICEABLE", "message": ship.message},
            )

    breakdown = await price_items(
        session,
        requested_items=requested,
        payment_method=payload.payment_method,
        coupon_code=payload.coupon_code,
        drop_slug=payload.drop_slug,
    )
    return CheckoutQuoteRead(
        subtotal_paise=breakdown.subtotal_paise,
        discount_paise=breakdown.discount_paise,
        shipping_paise=breakdown.shipping_paise,
        cod_fee_paise=breakdown.cod_fee_paise,
        gst_paise=breakdown.gst_paise,
        total_paise=breakdown.total_paise,
        coupon_code=breakdown.coupon.code if breakdown.coupon else None,
        free_shipping_applied=(breakdown.shipping_paise == 0),
        line_items=[
            QuotedLineItemRead(
                product_id=li.product_id,
                name=li.name,
                qty=li.qty,
                unit_price_paise=li.unit_price_paise,
                gst_rate=li.gst_rate,
                line_total_paise=li.line_total_paise,
                gst_paise=li.gst_paise,
            )
            for li in breakdown.line_items
        ],
    )


@router.post(
    "/orders",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    payload: OrderCreateRequest,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
    x_guest_token: Annotated[str | None, Header()] = None,
) -> OrderRead:
    if not idempotency_key or not idempotency_key.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "IDEMPOTENCY_KEY_REQUIRED",
                "message": "Idempotency-Key header is required",
            },
        )
    idem_key = idempotency_key.strip()

    existing_order = await session.scalar(
        select(Order).where(Order.idempotency_key == idem_key)
    )
    if existing_order is not None:
        return await _order_read(session, existing_order)

    if user is None and (not payload.guest_email or not payload.guest_phone):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "GUEST_CONTACT_REQUIRED",
                "message": "Guest checkout requires guest_email and guest_phone",
            },
        )

    ship = await get_shipping_provider().check_pincode(payload.address.pincode)
    if not ship.serviceable:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "PINCODE_NOT_SERVICEABLE", "message": ship.message},
        )

    requested = await _resolve_requested_items(
        session,
        box_id=payload.box_id,
        items=payload.items,
        user=user,
        guest_token=x_guest_token,
    )
    breakdown = await price_items(
        session,
        requested_items=requested,
        payment_method=payload.payment_method,
        coupon_code=payload.coupon_code,
        drop_slug=payload.drop_slug,
    )

    guest_tok = x_guest_token or (generate_signed_guest_token() if user is None else None)
    address_snap = payload.address.model_dump()
    if user and user.email:
        address_snap["email"] = user.email
    elif payload.guest_email:
        address_snap["email"] = payload.guest_email

    # Atomic coupon increment if coupon used
    if breakdown.coupon is not None:
        updated_coupon = await session.scalar(
            update(Coupon)
            .where(
                Coupon.id == breakdown.coupon.id,
                (Coupon.usage_limit.is_(None)) | (Coupon.used_count < Coupon.usage_limit),
            )
            .values(used_count=Coupon.used_count + 1)
            .returning(Coupon.id)
        )
        if updated_coupon is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "COUPON_EXHAUSTED", "message": "Coupon usage limit reached"},
            )

    # Atomic drop_stock decrement if purchasing from a seasonal drop
    for li in breakdown.line_items:
        if li.drop_item_id is not None:
            updated_di = await session.scalar(
                update(DropItem)
                .where(DropItem.id == li.drop_item_id, DropItem.drop_stock >= li.qty)
                .values(drop_stock=DropItem.drop_stock - li.qty)
                .returning(DropItem.id)
            )
            if updated_di is None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "DROP_STOCK_EXHAUSTED",
                        "message": f"{li.name} is sold out in this drop",
                    },
                )

    order = Order(
        user_id=user.id if user is not None else None,
        guest_token=guest_tok if user is None else None,
        guest_email=payload.guest_email or (user.email if user else None),
        guest_phone=payload.guest_phone or payload.address.phone,
        box_id=payload.box_id,
        address_snapshot=address_snap,
        subtotal_paise=breakdown.subtotal_paise,
        discount_paise=breakdown.discount_paise,
        shipping_paise=breakdown.shipping_paise + breakdown.cod_fee_paise,
        gst_paise=breakdown.gst_paise,
        total_paise=breakdown.total_paise,
        coupon_id=breakdown.coupon.id if breakdown.coupon else None,
        status="pending",
        payment_method=payload.payment_method,
        idempotency_key=idem_key,
    )
    session.add(order)
    await session.flush()

    for li in breakdown.line_items:
        session.add(
            OrderItem(
                order_id=order.id,
                product_id=li.product_id,
                name_snapshot=li.name,
                unit_price_paise=li.unit_price_paise,
                qty=li.qty,
            )
        )

    await reserve_order_stock(
        session,
        order.id,
        [(li.product_id, li.qty) for li in breakdown.line_items],
        user_id=user.id if user is not None else None,
    )

    rp_order_id: str | None = None
    rp_raw: dict = {}
    if payload.payment_method in {"upi", "card"}:
        rp_order = await get_razorpay_gateway().create_order(
            amount_paise=order.total_paise,
            receipt=str(order.id),
            notes={"order_id": str(order.id), "method": payload.payment_method},
        )
        rp_order_id = rp_order.get("id")
        rp_raw = rp_order

    payment = Payment(
        order_id=order.id,
        razorpay_order_id=rp_order_id,
        amount_paise=order.total_paise,
        status="created",
        raw_payload=rp_raw,
    )
    session.add(payment)
    session.add(
        OrderEvent(
            order_id=order.id,
            type="order.created",
            data={
                "payment_method": payload.payment_method,
                "total_paise": order.total_paise,
            },
            user_id=user.id if user is not None else None,
        )
    )
    await session.commit()
    await session.refresh(order)
    return await _order_read(
        session, order, include_guest_token=guest_tok if user is None else None
    )


@router.get("/orders/mine", response_model=list[OrderRead])
async def list_my_orders(
    session: DbSession,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> list[OrderRead]:
    orders = (
        await session.scalars(
            select(Order)
            .where(Order.user_id == user.id)
            .order_by(Order.created_at.desc())
        )
    ).all()
    return [await _order_read(session, order) for order in orders]


@router.get("/orders/{order_id}", response_model=OrderRead)
async def get_order(
    order_id: UUID,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> OrderRead:
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )
    authorized = False
    if order.user_id is not None and user is not None and user.id == order.user_id:
        authorized = True
    elif (
        order.user_id is None
        and x_guest_token is not None
        and order.guest_token is not None
        and hmac.compare_digest(x_guest_token, order.guest_token)
    ):
        authorized = True
    if not authorized:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )
    return await _order_read(session, order)


@router.post("/payments/verify", response_model=OrderRead)
async def verify_payment(
    payload: PaymentVerifyRequest,
    session: DbSession,
) -> OrderRead:
    order = await session.get(Order, payload.order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )
    payment = await session.scalar(select(Payment).where(Payment.order_id == order.id))
    if payment is None or payment.razorpay_order_id != payload.razorpay_order_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "PAYMENT_ORDER_MISMATCH", "message": "Razorpay order mismatch"},
        )

    if not verify_payment_signature(
        razorpay_order_id=payload.razorpay_order_id,
        razorpay_payment_id=payload.razorpay_payment_id,
        razorpay_signature=payload.razorpay_signature,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_SIGNATURE", "message": "Payment signature verification failed"},
        )

    await _confirm_order_paid(
        session,
        order,
        payment,
        razorpay_payment_id=payload.razorpay_payment_id,
        razorpay_signature=payload.razorpay_signature,
    )
    await session.commit()
    await session.refresh(order)
    return await _order_read(session, order)


@router.post("/payments/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    session: DbSession,
    x_razorpay_signature: Annotated[str | None, Header(alias="X-Razorpay-Signature")] = None,
) -> dict[str, str]:
    raw_body = await request.body()
    if not verify_webhook_signature(raw_body=raw_body, signature=x_razorpay_signature):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_WEBHOOK_SIGNATURE", "message": "Invalid webhook signature"},
        )

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_WEBHOOK_PAYLOAD", "message": "Malformed JSON payload"},
        ) from exc

    event_name = event.get("event")
    payment_entity = (
        event.get("payload", {}).get("payment", {}).get("entity", {})
    )
    refund_entity = (
        event.get("payload", {}).get("refund", {}).get("entity", {})
    )

    rp_order_id = payment_entity.get("order_id")
    rp_payment_id = payment_entity.get("id") or refund_entity.get("payment_id")

    payment: Payment | None = None
    if rp_order_id:
        payment = await session.scalar(
            select(Payment).where(Payment.razorpay_order_id == rp_order_id)
        )
    if payment is None and rp_payment_id:
        payment = await session.scalar(
            select(Payment).where(Payment.razorpay_payment_id == rp_payment_id)
        )
    if payment is None:
        return {"status": "ignored"}

    order = await session.get(Order, payment.order_id)
    if order is None:
        return {"status": "ignored"}

    if event_name == "payment.captured" and rp_payment_id:
        await _confirm_order_paid(
            session,
            order,
            payment,
            razorpay_payment_id=rp_payment_id,
            raw_payload=event,
        )
    elif event_name == "payment.failed":
        if order.status == "pending":
            payment.status = "failed"
            payment.raw_payload = event
            order.status = "cancelled"
            await _release_order_reservations(session, order)
            session.add(
                OrderEvent(
                    order_id=order.id,
                    type="payment.failed",
                    data={"razorpay_payment_id": rp_payment_id},
                )
            )
    elif event_name == "refund.processed":
        if order.status != "refunded":
            payment.status = "refunded"
            payment.raw_payload = event
            order.status = "refunded"
            session.add(
                OrderEvent(
                    order_id=order.id,
                    type="refund.processed",
                    data={"razorpay_payment_id": rp_payment_id},
                )
            )

    await session.commit()
    return {"status": "ok"}
