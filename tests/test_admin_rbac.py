from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.api.deps import AuthenticatedUser, get_current_user
from backend.core.database import get_session
from backend.main import app
from backend.models import Base
from backend.models.admin_audit_log import AdminAuditLog
from backend.models.order import Order
from backend.models.product import Product
from backend.models.profile import UserRole
from backend.services.inventory import adjust_stock


@pytest_asyncio.fixture
async def admin_test_context(tmp_path) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{tmp_path / 'admin.db'}",
        connect_args={"timeout": 30},
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    product_id = uuid4()
    order_id = uuid4()
    async with factory() as session:
        async with session.begin():
            product = Product(
                id=product_id,
                sku="ADMIN-TEST-1",
                name="Admin Test Item",
                category="Desk",
                price_paise=1000,
                mrp_paise=1000,
                cost_paise=500,
                images=[],
            )
            session.add(product)
            session.add(
                Order(
                    id=order_id,
                    address_snapshot={},
                    subtotal_paise=1000,
                    discount_paise=0,
                    shipping_paise=0,
                    total_paise=1000,
                    payment_method="test",
                    idempotency_key=f"admin-{order_id}",
                )
            )
            await session.flush()
            await adjust_stock(
                session, product_id, 3, "correction", "Test starting stock"
            )

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    user = AuthenticatedUser(id=uuid4(), role=UserRole.STAFF)
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield {
                "client": client,
                "factory": factory,
                "product_id": product_id,
                "order_id": order_id,
                "set_role": lambda role: app.dependency_overrides.__setitem__(
                    get_current_user,
                    lambda: AuthenticatedUser(id=user.id, role=role),
                ),
            }
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        (UserRole.CUSTOMER, 403),
        (UserRole.STAFF, 200),
        (UserRole.MANAGER, 200),
        (UserRole.OWNER, 200),
    ],
)
async def test_inventory_endpoint_enforces_roles(
    admin_test_context: dict[str, object],
    role: UserRole,
    expected_status: int,
) -> None:
    client = admin_test_context["client"]
    admin_test_context["set_role"](role)
    response = await client.get("/api/v1/admin/inventory")
    assert response.status_code == expected_status
    if role == UserRole.STAFF:
        assert response.json()["items"][0]["price_paise"] is None
        assert response.json()["items"][0]["cost_paise"] is None
    elif role in (UserRole.MANAGER, UserRole.OWNER):
        assert response.json()["items"][0]["cost_paise"] == 500


@pytest.mark.asyncio
async def test_staff_stock_adjustment_writes_movement_and_audit_log(
    admin_test_context: dict[str, object],
) -> None:
    client = admin_test_context["client"]
    response = await client.post(
        f"/api/v1/admin/inventory/{admin_test_context['product_id']}/adjustments",
        json={
            "qty_change": 2,
            "type": "restock",
            "reason": "Supplier delivery",
            "note": "Box 4",
        },
    )
    assert response.status_code == 200
    assert response.json()["stock_after"] == 5
    assert response.json()["note"] == "Box 4"

    factory = admin_test_context["factory"]
    async with factory() as session:
        audit = await session.scalar(select(AdminAuditLog))
        assert audit is not None
        assert audit.action == "inventory.adjust"
        assert audit.before_state == {"stock": 3, "reserved_stock": 0}
        assert audit.after_state["stock"] == 5
        assert audit.ip_address is not None


@pytest.mark.asyncio
async def test_customers_cannot_adjust_inventory(
    admin_test_context: dict[str, object],
) -> None:
    admin_test_context["set_role"](UserRole.CUSTOMER)
    response = await admin_test_context["client"].post(
        f"/api/v1/admin/inventory/{admin_test_context['product_id']}/adjustments",
        json={
            "qty_change": 1,
            "type": "restock",
            "reason": "Not authorized",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("role", "expected_status"),
    [
        (UserRole.CUSTOMER, 403),
        (UserRole.STAFF, 200),
        (UserRole.MANAGER, 200),
        (UserRole.OWNER, 200),
    ],
)
async def test_order_event_endpoint_enforces_roles(
    admin_test_context: dict[str, object],
    role: UserRole,
    expected_status: int,
) -> None:
    admin_test_context["set_role"](role)
    response = await admin_test_context["client"].get(
        f"/api/v1/admin/orders/{admin_test_context['order_id']}/events"
    )
    assert response.status_code == expected_status
