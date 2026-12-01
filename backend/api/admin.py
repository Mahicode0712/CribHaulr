import csv
import io
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import AuthenticatedUser, require_admin
from backend.api.drops_collab import _drop_read
from backend.api.v1 import _product_read
from backend.core.database import get_session
from backend.models.admin_audit_log import AdminAuditLog
from backend.models.box import Box, BoxItem
from backend.models.coupon import Coupon
from backend.models.drop import Drop, DropItem
from backend.models.order import Order, OrderItem
from backend.models.order_event import OrderEvent
from backend.models.payment import Payment
from backend.models.product import Product, ProductVibe
from backend.models.profile import Profile, UserRole
from backend.schemas.admin import (
    AdminAlertItem,
    AdminAuditLogRead,
    AdminCouponCreate,
    AdminCouponPatch,
    AdminCouponRead,
    AdminCustomerRead,
    AdminDropCreate,
    AdminDropPatch,
    AdminInventoryItem,
    AdminInventoryPage,
    AdminOrderPage,
    AdminOrderRefundInput,
    AdminOrderShipInput,
    AdminOrderStatusPatch,
    AdminOrderSummary,
    AdminProductCreate,
    AdminProductPatch,
    AdminStatsRead,
    CSVImportResult,
    DailyRevenuePoint,
    OrderEventRead,
    StockAdjustmentInput,
    StockAdjustmentResult,
    TopProductStat,
    VibeShareStat,
)
from backend.schemas.catalog import ProductPage, ProductRead
from backend.schemas.drops import DropRead
from backend.services.audit import record_admin_write
from backend.services.cache import get_cache
from backend.services.inventory import adjust_stock, get_available_stock
from backend.services.notifications import notify_order_event
from backend.services.razorpay_client import get_razorpay_gateway
from backend.services.storage import get_storage_provider

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])
AdminUser = Annotated[AuthenticatedUser, Depends(require_admin)]
AdminSession = Annotated[AsyncSession, Depends(get_session)]


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _order_customer_fields(order: Order) -> tuple[str, str]:
    snap = order.address_snapshot if isinstance(order.address_snapshot, dict) else {}
    name = str(snap.get("name") or order.guest_email or "Student")
    parts = [
        str(snap.get("hostel_block") or snap.get("line1") or ""),
        str(snap.get("room_no") or snap.get("city") or ""),
    ]
    location = ", ".join(p for p in parts if p) or "Campus delivery"
    return name, location


@router.get("/inventory", response_model=AdminInventoryPage)
async def list_inventory(
    session: AdminSession,
    user: AdminUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    category: str | None = None,
    search: str | None = Query(default=None, max_length=120),
) -> AdminInventoryPage:
    filters = [Product.deleted_at.is_(None)]
    if category:
        filters.append(func.lower(Product.category) == category.strip().lower())
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(Product.name.ilike(pattern) | Product.sku.ilike(pattern))

    total = await session.scalar(
        select(func.count()).select_from(Product).where(*filters)
    )
    products = (
        await session.scalars(
            select(Product)
            .where(*filters)
            .order_by(Product.name, Product.id)
            .limit(limit)
            .offset(offset)
        )
    ).all()
    include_prices = user.role != UserRole.STAFF
    items = [
        AdminInventoryItem(
            id=product.id,
            sku=product.sku,
            name=product.name,
            category=product.category,
            price_paise=product.price_paise if include_prices else None,
            cost_paise=product.cost_paise if include_prices else None,
            stock=product.stock,
            reserved=product.reserved_stock,
            available=await get_available_stock(session, product.id),
            low_stock_threshold=product.low_stock_threshold,
            is_active=product.is_active,
        )
        for product in products
    ]
    return AdminInventoryPage(
        items=items, total=total or 0, limit=limit, offset=offset
    )


@router.post(
    "/inventory/{product_id}/adjustments",
    response_model=StockAdjustmentResult,
)
async def adjust_inventory(
    product_id: UUID,
    payload: StockAdjustmentInput,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> StockAdjustmentResult:
    product = await session.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Product not found"},
        )

    before = {"stock": product.stock, "reserved_stock": product.reserved_stock}
    movement = await adjust_stock(
        session,
        product_id,
        payload.qty_change,
        payload.type,
        payload.reason.strip(),
        user_id=user.id,
        note=payload.note,
    )
    await session.refresh(product)
    record_admin_write(
        session,
        actor_id=user.id,
        action="inventory.adjust",
        resource_type="product",
        resource_id=product.id,
        before_state=before,
        after_state={
            "stock": movement.stock_after,
            "reserved_stock": product.reserved_stock,
            "movement_id": str(movement.id),
            "qty_change": movement.qty_change,
            "reason": movement.reason,
        },
        ip_address=_client_ip(request),
    )
    await session.commit()
    await get_cache().invalidate_catalog()
    await session.refresh(movement)
    return StockAdjustmentResult.model_validate(movement)


@router.get("/products", response_model=ProductPage)
async def admin_list_products(
    session: AdminSession,
    user: AdminUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    category: str | None = None,
    search: str | None = Query(default=None, max_length=120),
    include_inactive: bool = True,
) -> ProductPage:
    filters = [Product.deleted_at.is_(None)]
    if not include_inactive:
        filters.append(Product.is_active.is_(True))
    if category:
        filters.append(func.lower(Product.category) == category.strip().lower())
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))

    total = await session.scalar(select(func.count()).select_from(Product).where(*filters))
    products = (
        await session.scalars(
            select(Product)
            .where(*filters)
            .order_by(Product.created_at.desc(), Product.name)
            .limit(limit)
            .offset(offset)
        )
    ).all()
    return ProductPage(
        items=[await _product_read(session, p) for p in products],
        total=total or 0,
        limit=limit,
        offset=offset,
        page=(offset // limit) + 1,
    )


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def admin_create_product(
    payload: AdminProductCreate,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> ProductRead:
    existing = await session.scalar(select(Product.id).where(Product.sku == payload.sku.strip()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DUPLICATE_SKU", "message": "A product with this SKU already exists"},
        )
    product = Product(
        sku=payload.sku.strip(),
        name=payload.name.strip(),
        description=payload.description,
        category=payload.category.strip(),
        price_paise=payload.price_paise,
        mrp_paise=payload.mrp_paise,
        cost_paise=payload.cost_paise,
        gst_rate=payload.gst_rate,
        low_stock_threshold=payload.low_stock_threshold,
        images=payload.images,
        sprite_url=payload.sprite_url,
        space_anchors=payload.space_anchors,
        tags=payload.tags,
        is_popular=payload.is_popular,
        is_active=payload.is_active,
    )
    session.add(product)
    await session.flush()

    if payload.stock > 0:
        await adjust_stock(
            session,
            product.id,
            payload.stock,
            "restock",
            "Initial admin product stock",
            user_id=user.id,
        )

    for vw in payload.vibes:
        session.add(ProductVibe(product_id=product.id, vibe=vw.vibe, weight=vw.weight))

    record_admin_write(
        session,
        actor_id=user.id,
        action="product.create",
        resource_type="product",
        resource_id=product.id,
        before_state=None,
        after_state={"sku": product.sku, "name": product.name, "price_paise": product.price_paise},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await get_cache().invalidate_catalog()
    await session.refresh(product)
    return await _product_read(session, product)


@router.patch("/products/{product_id}", response_model=ProductRead)
async def admin_update_product(
    product_id: UUID,
    payload: AdminProductPatch,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> ProductRead:
    product = await session.get(Product, product_id)
    if product is None or product.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Product not found"},
        )
    before = {"name": product.name, "price_paise": product.price_paise, "is_active": product.is_active}
    updates = payload.model_dump(exclude_unset=True)
    vibes = updates.pop("vibes", None)
    for field, value in updates.items():
        setattr(product, field, value.strip() if isinstance(value, str) else value)

    if vibes is not None:
        await session.execute(delete(ProductVibe).where(ProductVibe.product_id == product.id))
        for vw in vibes:
            session.add(ProductVibe(product_id=product.id, vibe=vw["vibe"], weight=vw["weight"]))

    record_admin_write(
        session,
        actor_id=user.id,
        action="product.update",
        resource_type="product",
        resource_id=product.id,
        before_state=before,
        after_state={"name": product.name, "price_paise": product.price_paise, "is_active": product.is_active},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await get_cache().invalidate_catalog()
    await session.refresh(product)
    return await _product_read(session, product)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_product(
    product_id: UUID,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> None:
    product = await session.get(Product, product_id)
    if product is None or product.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Product not found"},
        )
    product.deleted_at = datetime.now(UTC)
    product.is_active = False
    record_admin_write(
        session,
        actor_id=user.id,
        action="product.soft_delete",
        resource_type="product",
        resource_id=product.id,
        before_state={"is_active": True},
        after_state={"is_active": False, "deleted_at": product.deleted_at.isoformat()},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await get_cache().invalidate_catalog()


@router.post("/products/{product_id}/image", response_model=ProductRead)
async def admin_upload_product_image(
    product_id: UUID,
    request: Request,
    session: AdminSession,
    user: AdminUser,
    file: UploadFile = File(...),
) -> ProductRead:
    product = await session.get(Product, product_id)
    if product is None or product.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Product not found"},
        )
    content = await file.read()
    url = await get_storage_provider().upload_product_image(
        filename=file.filename or "product.png",
        content=content,
        content_type=file.content_type or "image/png",
    )
    product.images = [*list(product.images or []), url]
    record_admin_write(
        session,
        actor_id=user.id,
        action="product.image_upload",
        resource_type="product",
        resource_id=product.id,
        before_state=None,
        after_state={"url": url},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await get_cache().invalidate_catalog()
    await session.refresh(product)
    return await _product_read(session, product)


@router.post("/products/import", response_model=CSVImportResult)
async def admin_import_products_csv(
    request: Request,
    session: AdminSession,
    user: AdminUser,
    file: UploadFile = File(...),
) -> CSVImportResult:
    raw = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    created = 0
    updated = 0
    errors: list[str] = []

    for row_num, row in enumerate(reader, start=2):
        sku = (row.get("sku") or "").strip()
        name = (row.get("name") or "").strip()
        category = (row.get("category") or "Decor").strip()
        if not sku or not name:
            errors.append(f"Row {row_num}: missing sku or name")
            continue
        try:
            price_paise = int(row.get("price_paise") or 0)
            mrp_paise = int(row.get("mrp_paise") or price_paise)
            cost_paise = int(row.get("cost_paise") or price_paise // 2)
            stock_val = int(row.get("stock") or 0)
        except ValueError:
            errors.append(f"Row {row_num}: invalid integer column")
            continue

        product = await session.scalar(select(Product).where(Product.sku == sku))
        if product is None:
            product = Product(
                sku=sku,
                name=name,
                category=category,
                description=row.get("description"),
                price_paise=price_paise,
                mrp_paise=mrp_paise,
                cost_paise=cost_paise,
                images=[],
                is_active=True,
            )
            session.add(product)
            await session.flush()
            if stock_val > 0:
                await adjust_stock(
                    session, product.id, stock_val, "restock", "CSV import", user_id=user.id
                )
            created += 1
        else:
            product.name = name
            product.category = category
            product.price_paise = price_paise
            product.mrp_paise = mrp_paise
            product.cost_paise = cost_paise
            product.deleted_at = None
            updated += 1

    record_admin_write(
        session,
        actor_id=user.id,
        action="product.csv_import",
        resource_type="product",
        resource_id=None,
        before_state=None,
        after_state={"created": created, "updated": updated, "errors": len(errors)},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await get_cache().invalidate_catalog()
    return CSVImportResult(created=created, updated=updated, errors=errors)


@router.get("/orders", response_model=AdminOrderPage)
async def admin_list_orders(
    session: AdminSession,
    user: AdminUser,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    payment_method: str | None = None,
    search: str | None = Query(default=None, max_length=120),
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AdminOrderPage:
    filters = []
    if status_filter and status_filter.lower() != "all":
        filters.append(Order.status == status_filter)
    if payment_method and payment_method.lower() != "all":
        filters.append(Order.payment_method == payment_method)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Order.guest_email.ilike(pattern),
                Order.guest_phone.ilike(pattern),
                Order.tracking_id.ilike(pattern),
            )
        )

    total = await session.scalar(select(func.count()).select_from(Order).where(*filters))
    orders = (
        await session.scalars(
            select(Order)
            .where(*filters)
            .order_by(Order.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()

    summaries: list[AdminOrderSummary] = []
    for order in orders:
        item_count = await session.scalar(
            select(func.coalesce(func.sum(OrderItem.qty), 0)).where(OrderItem.order_id == order.id)
        )
        cname, cloc = _order_customer_fields(order)
        summaries.append(
            AdminOrderSummary(
                id=order.id,
                user_id=order.user_id,
                customer_name=cname,
                customer_location=cloc,
                guest_email=order.guest_email,
                guest_phone=order.guest_phone,
                item_count=int(item_count or 0),
                subtotal_paise=order.subtotal_paise,
                discount_paise=order.discount_paise,
                shipping_paise=order.shipping_paise,
                gst_paise=order.gst_paise,
                total_paise=order.total_paise,
                status=order.status,
                payment_method=order.payment_method,
                tracking_id=order.tracking_id,
                courier=order.courier,
                created_at=order.created_at,
            )
        )
    return AdminOrderPage(items=summaries, total=total or 0, limit=limit, offset=offset)


@router.patch("/orders/{order_id}/status", response_model=AdminOrderSummary)
async def admin_update_order_status(
    order_id: UUID,
    payload: AdminOrderStatusPatch,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> AdminOrderSummary:
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )

    before_status = order.status
    # Confirm COD stock decrement when admin transitions COD pending -> paid/packed
    if order.payment_method == "cod" and before_status == "pending" and payload.status in {"paid", "packed"}:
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
                    reason="COD order confirmed by admin",
                    order_id=order.id,
                    user_id=user.id,
                )

    order.status = payload.status
    session.add(
        OrderEvent(
            order_id=order.id,
            type="order.status_changed",
            data={"from": before_status, "to": payload.status, "note": payload.note},
            user_id=user.id,
        )
    )
    record_admin_write(
        session,
        actor_id=user.id,
        action="order.status_update",
        resource_type="order",
        resource_id=order.id,
        before_state={"status": before_status},
        after_state={"status": payload.status},
        ip_address=_client_ip(request),
    )
    if payload.status == "delivered":
        await notify_order_event(
            session,
            order_id=order.id,
            template="order_delivered",
            email=order.guest_email,
            phone=order.guest_phone,
            payload={"order_id": str(order.id)},
        )
    await session.commit()
    await session.refresh(order)

    item_count = await session.scalar(
        select(func.coalesce(func.sum(OrderItem.qty), 0)).where(OrderItem.order_id == order.id)
    )
    cname, cloc = _order_customer_fields(order)
    return AdminOrderSummary(
        id=order.id,
        user_id=order.user_id,
        customer_name=cname,
        customer_location=cloc,
        guest_email=order.guest_email,
        guest_phone=order.guest_phone,
        item_count=int(item_count or 0),
        subtotal_paise=order.subtotal_paise,
        discount_paise=order.discount_paise,
        shipping_paise=order.shipping_paise,
        gst_paise=order.gst_paise,
        total_paise=order.total_paise,
        status=order.status,
        payment_method=order.payment_method,
        tracking_id=order.tracking_id,
        courier=order.courier,
        created_at=order.created_at,
    )


@router.post("/orders/{order_id}/ship", response_model=AdminOrderSummary)
async def admin_ship_order(
    order_id: UUID,
    payload: AdminOrderShipInput,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> AdminOrderSummary:
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )
    before = {"status": order.status, "tracking_id": order.tracking_id, "courier": order.courier}
    order.tracking_id = payload.tracking_id.strip()
    order.courier = payload.courier.strip()
    order.status = "shipped"
    session.add(
        OrderEvent(
            order_id=order.id,
            type="order.shipped",
            data={"tracking_id": order.tracking_id, "courier": order.courier},
            user_id=user.id,
        )
    )
    record_admin_write(
        session,
        actor_id=user.id,
        action="order.ship",
        resource_type="order",
        resource_id=order.id,
        before_state=before,
        after_state={"status": "shipped", "tracking_id": order.tracking_id, "courier": order.courier},
        ip_address=_client_ip(request),
    )
    await notify_order_event(
        session,
        order_id=order.id,
        template="order_shipped",
        email=order.guest_email,
        phone=order.guest_phone,
        payload={"tracking_id": order.tracking_id, "courier": order.courier},
    )
    await session.commit()
    await session.refresh(order)
    item_count = await session.scalar(
        select(func.coalesce(func.sum(OrderItem.qty), 0)).where(OrderItem.order_id == order.id)
    )
    cname, cloc = _order_customer_fields(order)
    return AdminOrderSummary(
        id=order.id,
        user_id=order.user_id,
        customer_name=cname,
        customer_location=cloc,
        guest_email=order.guest_email,
        guest_phone=order.guest_phone,
        item_count=int(item_count or 0),
        subtotal_paise=order.subtotal_paise,
        discount_paise=order.discount_paise,
        shipping_paise=order.shipping_paise,
        gst_paise=order.gst_paise,
        total_paise=order.total_paise,
        status=order.status,
        payment_method=order.payment_method,
        tracking_id=order.tracking_id,
        courier=order.courier,
        created_at=order.created_at,
    )


@router.post("/orders/{order_id}/refund", response_model=AdminOrderSummary)
async def admin_refund_order(
    order_id: UUID,
    payload: AdminOrderRefundInput,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> AdminOrderSummary:
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )
    payment = await session.scalar(select(Payment).where(Payment.order_id == order.id))
    if payment and payment.razorpay_payment_id and payment.status == "captured":
        await get_razorpay_gateway().refund_payment(
            razorpay_payment_id=payment.razorpay_payment_id,
            amount_paise=order.total_paise,
        )
        payment.status = "refunded"

    if payload.restock and order.status in {"paid", "packed", "shipped", "delivered"}:
        order_items = (
            await session.scalars(select(OrderItem).where(OrderItem.order_id == order.id))
        ).all()
        for item in order_items:
            if item.product_id is not None:
                await adjust_stock(
                    session,
                    item.product_id,
                    item.qty,
                    "return",
                    reason=f"Refund restock: {payload.reason}",
                    order_id=order.id,
                    user_id=user.id,
                )

    before_status = order.status
    order.status = "refunded"
    session.add(
        OrderEvent(
            order_id=order.id,
            type="order.refunded",
            data={"reason": payload.reason, "restock": payload.restock},
            user_id=user.id,
        )
    )
    record_admin_write(
        session,
        actor_id=user.id,
        action="order.refund",
        resource_type="order",
        resource_id=order.id,
        before_state={"status": before_status},
        after_state={"status": "refunded", "reason": payload.reason},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await session.refresh(order)
    item_count = await session.scalar(
        select(func.coalesce(func.sum(OrderItem.qty), 0)).where(OrderItem.order_id == order.id)
    )
    cname, cloc = _order_customer_fields(order)
    return AdminOrderSummary(
        id=order.id,
        user_id=order.user_id,
        customer_name=cname,
        customer_location=cloc,
        guest_email=order.guest_email,
        guest_phone=order.guest_phone,
        item_count=int(item_count or 0),
        subtotal_paise=order.subtotal_paise,
        discount_paise=order.discount_paise,
        shipping_paise=order.shipping_paise,
        gst_paise=order.gst_paise,
        total_paise=order.total_paise,
        status=order.status,
        payment_method=order.payment_method,
        tracking_id=order.tracking_id,
        courier=order.courier,
        created_at=order.created_at,
    )


@router.get("/orders/{order_id}/events", response_model=list[OrderEventRead])
async def list_order_events(
    order_id: UUID,
    session: AdminSession,
    user: AdminUser,
) -> list[OrderEventRead]:
    exists = await session.scalar(select(Order.id).where(Order.id == order_id))
    if exists is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Order not found"},
        )
    events = (
        await session.scalars(
            select(OrderEvent)
            .where(OrderEvent.order_id == order_id)
            .order_by(OrderEvent.created_at, OrderEvent.id)
        )
    ).all()
    return [OrderEventRead.model_validate(event) for event in events]


@router.get("/drops", response_model=list[DropRead])
async def admin_list_drops(session: AdminSession, user: AdminUser) -> list[DropRead]:
    drops = (await session.scalars(select(Drop).order_by(Drop.starts_at.desc()))).all()
    return [await _drop_read(session, d) for d in drops]


@router.post("/drops", response_model=DropRead, status_code=status.HTTP_201_CREATED)
async def admin_create_drop(
    payload: AdminDropCreate,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> DropRead:
    drop = Drop(
        slug=payload.slug.strip(),
        title=payload.title.strip(),
        subtitle=payload.subtitle,
        badge=payload.badge,
        description=payload.description,
        vibe_id=payload.vibe_id,
        bundle_price_paise=payload.bundle_price_paise,
        banner_image=payload.banner_image,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        is_active=payload.is_active,
    )
    session.add(drop)
    await session.flush()
    for item in payload.items:
        session.add(
            DropItem(
                drop_id=drop.id,
                product_id=item.product_id,
                drop_price_paise=item.drop_price_paise,
                drop_stock=item.drop_stock,
            )
        )
    record_admin_write(
        session,
        actor_id=user.id,
        action="drop.create",
        resource_type="drop",
        resource_id=drop.id,
        before_state=None,
        after_state={"slug": drop.slug, "title": drop.title},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await session.refresh(drop)
    return await _drop_read(session, drop)


@router.patch("/drops/{drop_id}", response_model=DropRead)
async def admin_update_drop(
    drop_id: UUID,
    payload: AdminDropPatch,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> DropRead:
    drop = await session.get(Drop, drop_id)
    if drop is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Drop not found"},
        )
    updates = payload.model_dump(exclude_unset=True)
    items = updates.pop("items", None)
    for field, value in updates.items():
        setattr(drop, field, value)
    if items is not None:
        await session.execute(delete(DropItem).where(DropItem.drop_id == drop.id))
        for item in items:
            session.add(
                DropItem(
                    drop_id=drop.id,
                    product_id=item["product_id"],
                    drop_price_paise=item["drop_price_paise"],
                    drop_stock=item["drop_stock"],
                )
            )
    record_admin_write(
        session,
        actor_id=user.id,
        action="drop.update",
        resource_type="drop",
        resource_id=drop.id,
        before_state=None,
        after_state={"title": drop.title, "is_active": drop.is_active},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await session.refresh(drop)
    return await _drop_read(session, drop)


@router.delete("/drops/{drop_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_drop(
    drop_id: UUID,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> None:
    drop = await session.get(Drop, drop_id)
    if drop is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Drop not found"},
        )
    record_admin_write(
        session,
        actor_id=user.id,
        action="drop.delete",
        resource_type="drop",
        resource_id=drop.id,
        before_state={"slug": drop.slug},
        after_state=None,
        ip_address=_client_ip(request),
    )
    await session.delete(drop)
    await session.commit()


@router.get("/coupons", response_model=list[AdminCouponRead])
async def admin_list_coupons(session: AdminSession, user: AdminUser) -> list[AdminCouponRead]:
    coupons = (await session.scalars(select(Coupon).order_by(Coupon.created_at.desc()))).all()
    return [AdminCouponRead.model_validate(c) for c in coupons]


@router.post("/coupons", response_model=AdminCouponRead, status_code=status.HTTP_201_CREATED)
async def admin_create_coupon(
    payload: AdminCouponCreate,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> AdminCouponRead:
    code = payload.code.strip().upper()
    if await session.scalar(select(Coupon.id).where(Coupon.code == code)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DUPLICATE_COUPON", "message": "Coupon code already exists"},
        )
    coupon = Coupon(
        code=code,
        type=payload.type,
        value=payload.value,
        min_order_paise=payload.min_order_paise,
        max_discount_paise=payload.max_discount_paise,
        usage_limit=payload.usage_limit,
        starts_at=payload.starts_at,
        expires_at=payload.expires_at,
        is_active=payload.is_active,
    )
    session.add(coupon)
    await session.flush()
    record_admin_write(
        session,
        actor_id=user.id,
        action="coupon.create",
        resource_type="coupon",
        resource_id=coupon.id,
        before_state=None,
        after_state={"code": coupon.code, "type": coupon.type, "value": coupon.value},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await session.refresh(coupon)
    return AdminCouponRead.model_validate(coupon)


@router.patch("/coupons/{coupon_id}", response_model=AdminCouponRead)
async def admin_update_coupon(
    coupon_id: UUID,
    payload: AdminCouponPatch,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> AdminCouponRead:
    coupon = await session.get(Coupon, coupon_id)
    if coupon is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Coupon not found"},
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(coupon, field, value)
    record_admin_write(
        session,
        actor_id=user.id,
        action="coupon.update",
        resource_type="coupon",
        resource_id=coupon.id,
        before_state=None,
        after_state={"is_active": coupon.is_active, "value": coupon.value},
        ip_address=_client_ip(request),
    )
    await session.commit()
    await session.refresh(coupon)
    return AdminCouponRead.model_validate(coupon)


@router.delete("/coupons/{coupon_id}", status_code=status.HTTP_204_NO_CONTENT)
async def admin_delete_coupon(
    coupon_id: UUID,
    request: Request,
    session: AdminSession,
    user: AdminUser,
) -> None:
    coupon = await session.get(Coupon, coupon_id)
    if coupon is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Coupon not found"},
        )
    record_admin_write(
        session,
        actor_id=user.id,
        action="coupon.delete",
        resource_type="coupon",
        resource_id=coupon.id,
        before_state={"code": coupon.code},
        after_state=None,
        ip_address=_client_ip(request),
    )
    await session.delete(coupon)
    await session.commit()


@router.get("/stats", response_model=AdminStatsRead)
async def admin_stats(session: AdminSession, user: AdminUser) -> AdminStatsRead:
    now = datetime.now(UTC)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    orders = (await session.scalars(select(Order).order_by(Order.created_at.desc()))).all()
    today_orders_list = [
        o for o in orders
        if (o.created_at if o.created_at.tzinfo else o.created_at.replace(tzinfo=UTC)) >= today_start
    ]
    non_cancelled = [o for o in orders if o.status not in {"cancelled", "refunded"}]

    today_revenue = sum(
        o.total_paise for o in today_orders_list if o.status not in {"cancelled", "refunded"}
    )
    total_revenue = sum(o.total_paise for o in non_cancelled)
    aov = total_revenue // len(non_cancelled) if non_cancelled else 0

    orders_by_status: dict[str, int] = defaultdict(int)
    for o in orders:
        orders_by_status[o.status] += 1

    pending_orders = orders_by_status.get("pending", 0)
    cod_pending = sum(
        1 for o in orders if o.status == "pending" and o.payment_method == "cod"
    )

    # 14-day / 30-day daily series
    daily_buckets: dict[str, dict[str, int]] = {}
    for offset_days in range(13, -1, -1):
        day = (today_start - timedelta(days=offset_days)).date().isoformat()
        daily_buckets[day] = {"orders": 0, "revenue_paise": 0}
    for o in non_cancelled:
        day = o.created_at.date().isoformat()
        if day in daily_buckets:
            daily_buckets[day]["orders"] += 1
            daily_buckets[day]["revenue_paise"] += o.total_paise

    # Inventory alerts
    products = (
        await session.scalars(select(Product).where(Product.deleted_at.is_(None)))
    ).all()
    low_stock_products = [p for p in products if 0 < p.stock <= p.low_stock_threshold]
    out_of_stock_products = [p for p in products if p.stock <= 0]

    # Top products
    top_rows = (
        await session.execute(
            select(
                OrderItem.product_id,
                OrderItem.name_snapshot,
                func.sum(OrderItem.qty).label("units"),
                func.sum(OrderItem.unit_price_paise * OrderItem.qty).label("rev"),
            )
            .group_by(OrderItem.product_id, OrderItem.name_snapshot)
            .order_by(func.sum(OrderItem.qty).desc())
            .limit(5)
        )
    ).all()
    top_products = [
        TopProductStat(
            product_id=pid,
            name=name,
            units_sold=int(units or 0),
            revenue_paise=int(rev or 0),
        )
        for pid, name, units, rev in top_rows
    ]

    # Boxes & vibes
    boxes = (await session.scalars(select(Box))).all()
    total_boxes = len(boxes)
    shared_boxes = sum(1 for b in boxes if b.share_slug is not None)
    share_rate = round((shared_boxes / total_boxes) * 100, 1) if total_boxes else 0.0
    total_box_items = await session.scalar(select(func.coalesce(func.sum(BoxItem.qty), 0)))
    avg_box_size = round(int(total_box_items or 0) / total_boxes, 1) if total_boxes else 0.0

    vibe_counts: dict[str, int] = defaultdict(int)
    for b in boxes:
        vibe_counts[b.vibe] += 1
    top_vibes = [
        VibeShareStat(
            vibe=v,
            boxes=c,
            share_percent=round((c / total_boxes) * 100) if total_boxes else 0,
        )
        for v, c in sorted(vibe_counts.items(), key=lambda x: -x[1])
    ]

    recent_orders: list[AdminOrderSummary] = []
    for o in orders[:8]:
        icount = await session.scalar(
            select(func.coalesce(func.sum(OrderItem.qty), 0)).where(OrderItem.order_id == o.id)
        )
        cname, cloc = _order_customer_fields(o)
        recent_orders.append(
            AdminOrderSummary(
                id=o.id,
                user_id=o.user_id,
                customer_name=cname,
                customer_location=cloc,
                guest_email=o.guest_email,
                guest_phone=o.guest_phone,
                item_count=int(icount or 0),
                subtotal_paise=o.subtotal_paise,
                discount_paise=o.discount_paise,
                shipping_paise=o.shipping_paise,
                gst_paise=o.gst_paise,
                total_paise=o.total_paise,
                status=o.status,
                payment_method=o.payment_method,
                tracking_id=o.tracking_id,
                courier=o.courier,
                created_at=o.created_at,
            )
        )

    alerts: list[AdminAlertItem] = []
    if low_stock_products:
        alerts.append(
            AdminAlertItem(
                severity="warning",
                title=f"{len(low_stock_products)} product(s) low on stock",
                detail=f"{low_stock_products[0].name} has {low_stock_products[0].stock} left.",
                href="/admin/inventory",
            )
        )
    if out_of_stock_products:
        alerts.append(
            AdminAlertItem(
                severity="critical",
                title=f"{len(out_of_stock_products)} product(s) out of stock",
                detail="Restock to bring them back to the box builder.",
                href="/admin/inventory",
            )
        )
    if cod_pending:
        alerts.append(
            AdminAlertItem(
                severity="warning",
                title=f"{cod_pending} COD order(s) awaiting confirmation",
                detail="Verify and confirm before packing.",
                href="/admin/orders",
            )
        )
    if pending_orders:
        alerts.append(
            AdminAlertItem(
                severity="info",
                title=f"{pending_orders} pending order(s)",
                detail="Review payment or dispatch status.",
                href="/admin/orders",
            )
        )

    return AdminStatsRead(
        today_orders=len(today_orders_list),
        today_revenue_paise=today_revenue,
        total_revenue_paise=total_revenue,
        aov_paise=aov,
        pending_orders=pending_orders,
        cod_pending_orders=cod_pending,
        low_stock_count=len(low_stock_products),
        out_of_stock_count=len(out_of_stock_products),
        total_boxes=total_boxes,
        shared_boxes=shared_boxes,
        share_rate_percent=share_rate,
        avg_box_size=avg_box_size,
        orders_by_status=dict(orders_by_status),
        daily_series=[
            DailyRevenuePoint(date=d, orders=v["orders"], revenue_paise=v["revenue_paise"])
            for d, v in daily_buckets.items()
        ],
        top_products=top_products,
        top_vibes=top_vibes,
        recent_orders=recent_orders,
        alerts=alerts,
    )


@router.get("/audit-logs", response_model=list[AdminAuditLogRead])
async def admin_list_audit_logs(
    session: AdminSession,
    user: AdminUser,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[AdminAuditLogRead]:
    logs = (
        await session.scalars(
            select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(limit)
        )
    ).all()
    return [AdminAuditLogRead.model_validate(log) for log in logs]


@router.get("/customers", response_model=list[AdminCustomerRead])
async def admin_list_customers(
    session: AdminSession,
    user: AdminUser,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[AdminCustomerRead]:
    profiles = (
        await session.scalars(
            select(Profile).order_by(Profile.created_at.desc()).limit(limit)
        )
    ).all()
    result: list[AdminCustomerRead] = []
    for p in profiles:
        row = (
            await session.execute(
                select(
                    func.count(Order.id),
                    func.coalesce(func.sum(Order.total_paise), 0),
                ).where(Order.user_id == p.id)
            )
        ).one()
        result.append(
            AdminCustomerRead(
                id=p.id,
                name=p.name,
                phone=p.phone,
                college=p.college,
                role=p.role,
                referral_code=p.referral_code,
                order_count=int(row[0] or 0),
                total_spent_paise=int(row[1] or 0),
                created_at=p.created_at,
            )
        )
    return result
