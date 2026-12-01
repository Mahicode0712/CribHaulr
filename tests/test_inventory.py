import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.models import Base
from backend.models.order import Order
from backend.models.product import Product
from backend.models.stock_movement import StockMovement
from backend.models.stock_reservation import StockReservation
from backend.services.inventory import (
    adjust_stock,
    get_available_stock,
    release_expired_reservations,
    reserve_order_stock,
    reserve_stock,
)


@pytest_asyncio.fixture
async def inventory_sessions(tmp_path) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'inventory.db'}",
        connect_args={"timeout": 30},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


async def create_product(
    sessions: async_sessionmaker[AsyncSession], stock: int
) -> UUID:
    async with sessions() as session:
        async with session.begin():
            product = Product(
                sku=f"TEST-{uuid4()}",
                name="Inventory Test Item",
                category="Test",
                price_paise=100,
                mrp_paise=100,
                cost_paise=50,
                images=[],
            )
            session.add(product)
            await session.flush()
            if stock:
                await adjust_stock(
                    session,
                    product.id,
                    stock,
                    "correction",
                    "Inventory test opening balance",
                )
            product_id = product.id
    return product_id


async def create_orders(
    sessions: async_sessionmaker[AsyncSession], count: int
) -> list[UUID]:
    order_ids = [uuid4() for _ in range(count)]
    async with sessions() as session:
        async with session.begin():
            session.add_all(
                Order(
                    id=order_id,
                    address_snapshot={},
                    subtotal_paise=100,
                    discount_paise=0,
                    shipping_paise=0,
                    total_paise=100,
                    payment_method="test",
                    idempotency_key=f"test-{order_id}",
                )
                for order_id in order_ids
            )
    return order_ids


@pytest.mark.asyncio
async def test_concurrent_orders_reserve_and_sell_only_available_stock(
    inventory_sessions: async_sessionmaker[AsyncSession],
) -> None:
    product_id = await create_product(inventory_sessions, stock=5)
    order_ids = await create_orders(inventory_sessions, count=20)

    async def attempt_reservation(order_id: UUID) -> bool:
        try:
            async with inventory_sessions() as session:
                async with session.begin():
                    await reserve_order_stock(
                        session, order_id, [(product_id, 1)]
                    )
            return True
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
            return False

    results = await asyncio.gather(
        *(attempt_reservation(order_id) for order_id in order_ids)
    )
    successful_orders = [
        order_id for order_id, succeeded in zip(order_ids, results, strict=True) if succeeded
    ]
    assert sum(results) == 5

    async def sell_reserved_unit(order_id: UUID) -> None:
        async with inventory_sessions() as session:
            async with session.begin():
                await adjust_stock(
                    session,
                    product_id,
                    -1,
                    "sale",
                    "Concurrent order sale",
                    order_id=order_id,
                )

    await asyncio.gather(*(sell_reserved_unit(order_id) for order_id in successful_orders))

    async with inventory_sessions() as session:
        product = await session.get(Product, product_id)
        movement_total = await session.scalar(
            select(func.coalesce(func.sum(StockMovement.qty_change), 0)).where(
                StockMovement.product_id == product_id
            )
        )
        reservation_total = await session.scalar(
            select(func.coalesce(func.sum(StockReservation.qty), 0)).where(
                StockReservation.product_id == product_id,
                StockReservation.released_at.is_(None),
            )
        )
        assert product is not None
        assert product.stock == 0
        assert product.stock >= 0
        assert movement_total == product.stock
        assert reservation_total == 0
        assert await get_available_stock(session, product_id) == 0


@pytest.mark.asyncio
async def test_stock_adjustment_cannot_consume_reserved_units(
    inventory_sessions: async_sessionmaker[AsyncSession],
) -> None:
    product_id = await create_product(inventory_sessions, stock=1)
    order_id = (await create_orders(inventory_sessions, count=1))[0]
    async with inventory_sessions() as session:
        async with session.begin():
            await reserve_stock(session, product_id, 1, order_id)
            assert await get_available_stock(session, product_id) == 0

    with pytest.raises(HTTPException) as exc_info:
        async with inventory_sessions() as session:
            async with session.begin():
                await adjust_stock(
                    session,
                    product_id,
                    -1,
                    "damage",
                    "Damage while reserved",
                )
    assert exc_info.value.status_code == 409

    async with inventory_sessions() as session:
        async with session.begin():
            await adjust_stock(
                session,
                product_id,
                -1,
                "sale",
                "Fulfill reserved order",
                order_id=order_id,
            )
        product = await session.get(Product, product_id)
        ledger_total = await session.scalar(
            select(func.coalesce(func.sum(StockMovement.qty_change), 0)).where(
                StockMovement.product_id == product_id
            )
        )
        assert product is not None
        assert product.stock == 0
        assert product.reserved_stock == 0
        assert ledger_total == product.stock


@pytest.mark.asyncio
async def test_expired_reservations_are_released(
    inventory_sessions: async_sessionmaker[AsyncSession],
) -> None:
    product_id = await create_product(inventory_sessions, stock=2)
    order_id = (await create_orders(inventory_sessions, count=1))[0]
    async with inventory_sessions() as session:
        async with session.begin():
            await reserve_stock(session, product_id, 1, order_id)

    async with inventory_sessions() as session:
        async with session.begin():
            reservation = await session.scalar(
                select(StockReservation).where(
                    StockReservation.product_id == product_id
                )
            )
            assert reservation is not None
            reservation.expires_at = datetime.now(UTC) - timedelta(seconds=1)

    async with inventory_sessions() as session:
        async with session.begin():
            assert await get_available_stock(session, product_id) == 2
            assert await release_expired_reservations(session) == 1

    async with inventory_sessions() as session:
        product = await session.get(Product, product_id)
        assert product is not None
        assert product.reserved_stock == 0
