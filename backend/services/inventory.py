from collections import defaultdict
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.product import Product
from backend.models.stock_movement import StockMovement
from backend.models.stock_reservation import StockReservation

RESERVATION_TTL = timedelta(minutes=15)
MOVEMENT_TYPES = frozenset(
    {"sale", "restock", "return", "damage", "loss", "correction"}
)


def _http_error(code: str, message: str, status_code: int) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"code": code, "message": message},
    )


async def _release_expired(
    session: AsyncSession, product_id: UUID | None = None
) -> int:
    statement = (
        update(StockReservation)
        .where(
            StockReservation.released_at.is_(None),
            StockReservation.expires_at <= func.now(),
        )
        .values(released_at=func.now())
        .returning(StockReservation.product_id, StockReservation.qty)
    )
    if product_id is not None:
        statement = statement.where(StockReservation.product_id == product_id)

    released = (await session.execute(statement)).all()
    quantities: defaultdict[UUID, int] = defaultdict(int)
    for reserved_product_id, qty in released:
        quantities[reserved_product_id] += qty

    for reserved_product_id, qty in quantities.items():
        product = await session.scalar(
            update(Product)
            .where(
                Product.id == reserved_product_id,
                Product.reserved_stock >= qty,
            )
            .values(reserved_stock=Product.reserved_stock - qty)
            .returning(Product.id)
        )
        if product is None:
            raise RuntimeError(
                f"Reservation counter mismatch for product {reserved_product_id}"
            )
    return len(released)


async def release_expired_reservations(
    session: AsyncSession, product_id: UUID | None = None
) -> int:
    async with session.begin_nested():
        return await _release_expired(session, product_id)


async def get_available_stock(session: AsyncSession, product_id: UUID) -> int:
    active_reserved = (
        select(func.coalesce(func.sum(StockReservation.qty), 0))
        .where(
            StockReservation.product_id == Product.id,
            StockReservation.released_at.is_(None),
            StockReservation.expires_at > func.now(),
        )
        .correlate(Product)
        .scalar_subquery()
    )
    available = await session.scalar(
        select(Product.stock - active_reserved).where(Product.id == product_id)
    )
    if available is None:
        raise _http_error("NOT_FOUND", "Product not found", status.HTTP_404_NOT_FOUND)
    return available


async def _reserve_stock(
    session: AsyncSession,
    product_id: UUID,
    qty: int,
    order_id: UUID,
    user_id: UUID | None,
) -> StockReservation:
    if qty <= 0:
        raise ValueError("Reservation quantity must be greater than zero")

    await _release_expired(session, product_id)
    existing = await session.scalar(
        select(StockReservation.id).where(
            StockReservation.product_id == product_id,
            StockReservation.order_id == order_id,
        )
    )
    if existing is not None:
        raise _http_error(
            "RESERVATION_EXISTS",
            "This order already has a reservation for the product",
            status.HTTP_409_CONFLICT,
        )

    product_id_result = await session.scalar(
        update(Product)
        .where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.stock - Product.reserved_stock >= qty,
        )
        .values(reserved_stock=Product.reserved_stock + qty)
        .returning(Product.id)
    )
    if product_id_result is None:
        exists = await session.scalar(
            select(Product.id).where(
                Product.id == product_id, Product.is_active.is_(True)
            )
        )
        if exists is None:
            raise _http_error(
                "NOT_FOUND", "Active product not found", status.HTTP_404_NOT_FOUND
            )
        raise _http_error(
            "INSUFFICIENT_STOCK",
            "Insufficient available stock",
            status.HTTP_409_CONFLICT,
        )

    reservation = StockReservation(
        product_id=product_id,
        order_id=order_id,
        user_id=user_id,
        qty=qty,
        expires_at=datetime.now(UTC) + RESERVATION_TTL,
    )
    session.add(reservation)
    await session.flush()
    return reservation


async def reserve_stock(
    session: AsyncSession,
    product_id: UUID,
    qty: int,
    order_id: UUID,
    user_id: UUID | None = None,
) -> StockReservation:
    async with session.begin_nested():
        return await _reserve_stock(session, product_id, qty, order_id, user_id)


async def reserve_order_stock(
    session: AsyncSession,
    order_id: UUID,
    items: Iterable[tuple[UUID, int]],
    user_id: UUID | None = None,
) -> list[StockReservation]:
    requested_items = list(items)
    product_ids = [product_id for product_id, _ in requested_items]
    if len(product_ids) != len(set(product_ids)):
        raise ValueError("Each product may only be reserved once per order")

    async with session.begin_nested():
        reservations = []
        for product_id, qty in requested_items:
            reservations.append(
                await _reserve_stock(session, product_id, qty, order_id, user_id)
            )
        return reservations


async def adjust_stock(
    session: AsyncSession,
    product_id: UUID,
    qty_change: int,
    type: str,
    reason: str,
    order_id: UUID | None = None,
    user_id: UUID | None = None,
    note: str | None = None,
) -> StockMovement:
    if type not in MOVEMENT_TYPES:
        raise ValueError(f"Unsupported stock movement type: {type}")
    if qty_change == 0:
        raise ValueError("qty_change must not be zero")
    if not reason.strip():
        raise ValueError("reason must not be empty")

    async with session.begin_nested():
        await _release_expired(session, product_id)
        reservation: StockReservation | None = None
        if type == "sale" and order_id is not None:
            reservation = await session.scalar(
                select(StockReservation)
                .where(
                    StockReservation.product_id == product_id,
                    StockReservation.order_id == order_id,
                    StockReservation.released_at.is_(None),
                    StockReservation.expires_at > func.now(),
                )
                .with_for_update()
            )

        consumed_reservation_qty = reservation.qty if reservation else 0
        if consumed_reservation_qty and qty_change != -consumed_reservation_qty:
            raise _http_error(
                "RESERVATION_MISMATCH",
                "Sale quantity must match the order's active reservation",
                status.HTTP_409_CONFLICT,
            )

        next_reserved_stock = Product.reserved_stock - consumed_reservation_qty
        result = await session.execute(
            update(Product)
            .where(
                Product.id == product_id,
                Product.stock + qty_change >= next_reserved_stock,
                Product.reserved_stock >= consumed_reservation_qty,
            )
            .values(
                stock=Product.stock + qty_change,
                reserved_stock=next_reserved_stock,
            )
            .returning(Product.stock)
        )
        stock_after = result.scalar_one_or_none()
        if stock_after is None:
            product_exists = await session.scalar(
                select(Product.id).where(Product.id == product_id)
            )
            if product_exists is None:
                raise _http_error(
                    "NOT_FOUND", "Product not found", status.HTTP_404_NOT_FOUND
                )
            raise _http_error(
                "INSUFFICIENT_STOCK",
                "Stock adjustment would consume reserved or unavailable stock",
                status.HTTP_409_CONFLICT,
            )

        if reservation is not None:
            reservation.released_at = datetime.now(UTC)

        movement = StockMovement(
            product_id=product_id,
            type=type,
            qty_change=qty_change,
            stock_after=stock_after,
            reason=reason,
            note=note,
            order_id=order_id,
            user_id=user_id,
        )
        session.add(movement)
        await session.flush()
        return movement
