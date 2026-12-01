from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.api import admin as admin_api
from backend.api.deps import AuthenticatedUser, get_current_user
from backend.core.database import get_session
from backend.core.rate_limit import SlidingWindowRateLimiter
from backend.main import app
from backend.models import Base
from backend.models.admin_audit_log import AdminAuditLog
from backend.models.order import Order, OrderItem
from backend.models.product import Product
from backend.models.profile import Profile, UserRole
from backend.services.inventory import adjust_stock


class FakeStorage:
    async def upload_product_image(self, *, filename: str, content: bytes, content_type: str) -> str:
        return f"https://cdn.example.test/{filename}"


@pytest_asyncio.fixture
async def admin_full_ctx(tmp_path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'admin_full.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    monkeypatch.setattr(admin_api, "get_storage_provider", lambda: FakeStorage())

    admin_id = uuid4()
    customer_id = uuid4()
    prod_id = uuid4()
    order_id = uuid4()

    async with factory() as session:
        session.add_all([
            Profile(id=admin_id, name="Store Admin", role=UserRole.ADMIN.value, referral_code="CRIBADM1"),
            Profile(id=customer_id, name="Nayna", role=UserRole.CUSTOMER.value, college="IITD", referral_code="CRIBSTU1"),
        ])
        p = Product(
            id=prod_id,
            sku="ADM-101",
            name="Cozy Lamp",
            category="Decor",
            price_paise=49900,
            mrp_paise=59900,
            cost_paise=25000,
            low_stock_threshold=5,
            images=[],
            is_active=True,
        )
        session.add(p)
        await session.flush()
        await adjust_stock(session, prod_id, 4, "correction", "init")

        order = Order(
            id=order_id,
            user_id=customer_id,
            guest_email="nayna@iitd.ac.in",
            guest_phone="9876543210",
            address_snapshot={"name": "Nayna", "hostel_block": "Breeze 6", "room_no": "304"},
            subtotal_paise=49900,
            discount_paise=0,
            shipping_paise=0,
            gst_paise=7612,
            total_paise=49900,
            status="pending",
            payment_method="cod",
            idempotency_key=f"adm-ord-{order_id}",
        )
        session.add(order)
        await session.flush()
        session.add(
            OrderItem(
                order_id=order_id,
                product_id=prod_id,
                name_snapshot="Cozy Lamp",
                unit_price_paise=49900,
                qty=1,
            )
        )
        await session.commit()

    admin_user = AuthenticatedUser(id=admin_id, role=UserRole.ADMIN, email="admin@cribhaulr.in")

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_user] = lambda: admin_user

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield {
                "client": client,
                "factory": factory,
                "product_id": str(prod_id),
                "order_id": str(order_id),
            }
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_admin_products_csv_drops_coupons_orders_and_stats(
    admin_full_ctx: dict[str, object],
) -> None:
    client: AsyncClient = admin_full_ctx["client"]  # type: ignore[assignment]
    factory = admin_full_ctx["factory"]
    prod_id: str = admin_full_ctx["product_id"]  # type: ignore[assignment]
    order_id: str = admin_full_ctx["order_id"]  # type: ignore[assignment]

    # Create product
    created_prod = await client.post(
        "/api/v1/admin/products",
        json={
            "sku": "NEW-001",
            "name": "Velvet Cushion",
            "category": "Comfort",
            "price_paise": 39900,
            "mrp_paise": 49900,
            "cost_paise": 18000,
            "stock": 12,
            "vibes": [{"vibe": "cozy", "weight": 0.95}],
        },
    )
    assert created_prod.status_code == 201
    new_pid = created_prod.json()["id"]

    # Patch product
    patched = await client.patch(
        f"/api/v1/admin/products/{new_pid}",
        json={"price_paise": 34900, "vibes": [{"vibe": "cozy", "weight": 0.99}]},
    )
    assert patched.status_code == 200
    assert patched.json()["price_paise"] == 34900

    # Upload product image
    img_res = await client.post(
        f"/api/v1/admin/products/{new_pid}/image",
        files={"file": ("cushion.png", b"png-bytes", "image/png")},
    )
    assert img_res.status_code == 200
    assert "https://cdn.example.test/cushion.png" in img_res.json()["images"]

    # CSV bulk import
    csv_data = "sku,name,category,price_paise,mrp_paise,cost_paise,stock\nCSV-01,Desk Mat,Desk,29900,34900,14000,8\n"
    csv_res = await client.post(
        "/api/v1/admin/products/import",
        files={"file": ("catalog.csv", csv_data.encode("utf-8"), "text/csv")},
    )
    assert csv_res.status_code == 200
    assert csv_res.json()["created"] == 1

    # Soft delete product
    del_prod = await client.delete(f"/api/v1/admin/products/{new_pid}")
    assert del_prod.status_code == 204

    # Drops CRUD
    now = datetime.now(UTC)
    drop_res = await client.post(
        "/api/v1/admin/drops",
        json={
            "slug": "midsem-drop",
            "title": "Midsem Survival",
            "starts_at": (now - timedelta(hours=1)).isoformat(),
            "ends_at": (now + timedelta(days=2)).isoformat(),
            "items": [{"product_id": prod_id, "drop_price_paise": 39900, "drop_stock": 5}],
        },
    )
    assert drop_res.status_code == 201

    # Coupons CRUD
    coupon_res = await client.post(
        "/api/v1/admin/coupons",
        json={"code": "ADMIN20", "type": "percent", "value": 20, "max_discount_paise": 20000},
    )
    assert coupon_res.status_code == 201

    # Orders list + COD status update + ship + refund
    orders_res = await client.get("/api/v1/admin/orders", params={"status": "pending"})
    assert orders_res.status_code == 200
    assert orders_res.json()["total"] == 1

    confirm_res = await client.patch(
        f"/api/v1/admin/orders/{order_id}/status",
        json={"status": "packed", "note": "COD confirmed over phone"},
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "packed"

    ship_res = await client.post(
        f"/api/v1/admin/orders/{order_id}/ship",
        json={"tracking_id": "DELHIVERY-9988", "courier": "Delhivery"},
    )
    assert ship_res.status_code == 200
    assert ship_res.json()["status"] == "shipped"
    assert ship_res.json()["tracking_id"] == "DELHIVERY-9988"

    refund_res = await client.post(
        f"/api/v1/admin/orders/{order_id}/refund",
        json={"reason": "Student requested cancellation", "restock": True},
    )
    assert refund_res.status_code == 200
    assert refund_res.json()["status"] == "refunded"

    # Stats, audit logs, customers, security headers
    stats_res = await client.get("/api/v1/admin/stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["low_stock_count"] >= 1
    assert "X-Content-Type-Options" in stats_res.headers
    assert stats_res.headers["X-Frame-Options"] == "DENY"

    audits = await client.get("/api/v1/admin/audit-logs")
    assert audits.status_code == 200
    assert len(audits.json()) >= 5

    customers = await client.get("/api/v1/admin/customers")
    assert customers.status_code == 200
    assert len(customers.json()) == 2

    async with factory() as session:
        audit_count = len((await session.scalars(select(AdminAuditLog))).all())
        assert audit_count >= 5


@pytest.mark.asyncio
async def test_rate_limiter_returns_429_with_retry_after(monkeypatch: pytest.MonkeyPatch) -> None:
    limiter = SlidingWindowRateLimiter()
    for _ in range(3):
        allowed, _ = await limiter.check("test:key", limit=3, window_seconds=60)
        assert allowed is True
    allowed, retry_after = await limiter.check("test:key", limit=3, window_seconds=60)
    assert allowed is False
    assert retry_after >= 1

    from backend.core import rate_limit as rl_mod

    async def always_block(key: str, *, limit: int, window_seconds: int = 60):
        return False, 42

    monkeypatch.setattr(rl_mod.rate_limiter, "check", always_block)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/vibes")
        assert res.status_code == 429
        assert res.headers["Retry-After"] == "42"
        assert res.json()["error"]["code"] == "RATE_LIMITED"
