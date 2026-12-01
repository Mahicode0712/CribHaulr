import hashlib
import hmac
import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.api import checkout as checkout_api
from backend.api.deps import AuthenticatedUser, get_current_user, get_optional_user
from backend.core.config import Settings
from backend.core.database import get_session
from backend.main import app
from backend.models import Base
from backend.models.coupon import Coupon
from backend.models.drop import Drop, DropItem
from backend.models.notification import NotificationLog
from backend.models.product import Product
from backend.models.profile import Profile, UserRole
from backend.services import pricing, razorpay_client
from backend.services.inventory import adjust_stock, get_available_stock


class FakeRazorpayGateway:
    def __init__(self) -> None:
        self.counter = 0

    async def create_order(self, *, amount_paise: int, receipt: str, notes=None):
        self.counter += 1
        return {
            "id": f"order_fake_{self.counter}",
            "amount": amount_paise,
            "currency": "INR",
            "receipt": receipt,
            "status": "created",
        }

    async def refund_payment(self, *, razorpay_payment_id: str, amount_paise: int):
        return {"id": "rfnd_fake_1", "payment_id": razorpay_payment_id, "amount": amount_paise}


@pytest_asyncio.fixture
async def checkout_ctx(tmp_path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'checkout.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    settings = Settings(
        razorpay_key_id="rzp_test_12345",
        razorpay_key_secret="rzp_test_secret_67890",
        razorpay_webhook_secret="whsec_test_11111",
    )
    monkeypatch.setattr(razorpay_client, "get_settings", lambda: settings)
    monkeypatch.setattr(pricing, "get_settings", lambda: settings)
    monkeypatch.setattr(checkout_api, "get_settings", lambda: settings)
    monkeypatch.setattr(checkout_api, "get_razorpay_gateway", lambda: FakeRazorpayGateway())

    user_id = uuid4()
    prod_id = uuid4()
    expensive_id = uuid4()
    now = datetime.now(UTC)

    async with factory() as session:
        session.add(Profile(id=user_id, name="Student", role=UserRole.CUSTOMER.value, referral_code="CRIBTEST1"))
        p1 = Product(
            id=prod_id,
            sku="CHK-001",
            name="Warm Fairy Lights",
            category="Decor",
            price_paise=30000,
            mrp_paise=35000,
            cost_paise=15000,
            gst_rate=18,
            images=[],
            is_active=True,
        )
        p2 = Product(
            id=expensive_id,
            sku="CHK-002",
            name="Deluxe Desk Bundle",
            category="Desk",
            price_paise=600000,
            mrp_paise=650000,
            cost_paise=300000,
            gst_rate=18,
            images=[],
            is_active=True,
        )
        session.add_all([p1, p2])
        await session.flush()
        await adjust_stock(session, prod_id, 5, "correction", "init")
        await adjust_stock(session, expensive_id, 5, "correction", "init")

        session.add(
            Coupon(
                code="SAVE100",
                type="flat",
                value=10000,
                min_order_paise=25000,
                usage_limit=5,
                starts_at=now - timedelta(days=1),
                expires_at=now + timedelta(days=7),
                is_active=True,
            )
        )
        drop = Drop(
            slug="flash-drop",
            title="Flash Drop",
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(hours=5),
            is_active=True,
        )
        session.add(drop)
        await session.flush()
        session.add(
            DropItem(
                drop_id=drop.id,
                product_id=prod_id,
                drop_price_paise=19900,
                drop_stock=2,
            )
        )
        await session.commit()

    user = AuthenticatedUser(id=user_id, role=UserRole.CUSTOMER, email="student@iitd.ac.in")

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_optional_user] = lambda: user
    app.dependency_overrides[get_current_user] = lambda: user

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield {
                "client": client,
                "factory": factory,
                "product_id": str(prod_id),
                "expensive_id": str(expensive_id),
                "settings": settings,
            }
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_shipping_quote_idempotency_and_razorpay_verify(
    checkout_ctx: dict[str, object],
) -> None:
    client: AsyncClient = checkout_ctx["client"]  # type: ignore[assignment]
    factory = checkout_ctx["factory"]
    pid: str = checkout_ctx["product_id"]  # type: ignore[assignment]
    settings: Settings = checkout_ctx["settings"]  # type: ignore[assignment]

    ship_ok = await client.get("/api/v1/shipping/check", params={"pincode": "110016"})
    assert ship_ok.status_code == 200
    assert ship_ok.json()["serviceable"] is True

    ship_bad = await client.get("/api/v1/shipping/check", params={"pincode": "790001"})
    assert ship_bad.status_code == 200
    assert ship_bad.json()["serviceable"] is False

    quote = await client.post(
        "/api/v1/checkout/quote",
        json={
            "items": [{"product_id": pid, "qty": 2}],
            "coupon_code": "SAVE100",
            "pincode": "110016",
            "payment_method": "upi",
        },
    )
    assert quote.status_code == 200
    q = quote.json()
    assert q["subtotal_paise"] == 60000
    assert q["discount_paise"] == 10000
    assert q["shipping_paise"] == 0
    assert q["total_paise"] == 50000

    address = {
        "name": "Ananya",
        "phone": "9876543210",
        "line1": "Nilgiri Hostel",
        "hostel_block": "B",
        "room_no": "304",
        "city": "New Delhi",
        "state": "Delhi",
        "pincode": "110016",
    }

    # Missing Idempotency-Key -> 400
    no_idem = await client.post(
        "/api/v1/orders",
        json={"items": [{"product_id": pid, "qty": 2}], "address": address, "payment_method": "upi"},
    )
    assert no_idem.status_code == 400

    # Create order with Idempotency-Key
    order_req = {
        "items": [{"product_id": pid, "qty": 2}],
        "address": address,
        "coupon_code": "SAVE100",
        "payment_method": "upi",
    }
    o1 = await client.post("/api/v1/orders", headers={"Idempotency-Key": "idem-1"}, json=order_req)
    assert o1.status_code == 201
    o2 = await client.post("/api/v1/orders", headers={"Idempotency-Key": "idem-1"}, json=order_req)
    assert o2.status_code == 201
    assert o1.json()["id"] == o2.json()["id"]

    order_data = o1.json()
    rp_order_id = order_data["payment"]["razorpay_order_id"]

    # Invalid signature rejected
    bad_verify = await client.post(
        "/api/v1/payments/verify",
        json={
            "order_id": order_data["id"],
            "razorpay_order_id": rp_order_id,
            "razorpay_payment_id": "pay_test_1",
            "razorpay_signature": "bad-sig",
        },
    )
    assert bad_verify.status_code == 400

    # Valid signature succeeds and confirms stock decrement + notification
    sig = hmac.new(
        settings.razorpay_key_secret.encode("utf-8"),  # type: ignore[union-attr]
        f"{rp_order_id}|pay_test_1".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    ok_verify = await client.post(
        "/api/v1/payments/verify",
        json={
            "order_id": order_data["id"],
            "razorpay_order_id": rp_order_id,
            "razorpay_payment_id": "pay_test_1",
            "razorpay_signature": sig,
        },
    )
    assert ok_verify.status_code == 200
    assert ok_verify.json()["status"] == "paid"

    async with factory() as session:
        avail = await get_available_stock(session, uuid4() if False else __import__("uuid").UUID(pid))
        assert avail == 3
        notif = await session.scalar(select(NotificationLog))
        assert notif is not None
        assert notif.template == "order_confirmed"


@pytest.mark.asyncio
async def test_webhook_drop_stock_and_cod_cap(
    checkout_ctx: dict[str, object],
) -> None:
    client: AsyncClient = checkout_ctx["client"]  # type: ignore[assignment]
    pid: str = checkout_ctx["product_id"]  # type: ignore[assignment]
    expensive_id: str = checkout_ctx["expensive_id"]  # type: ignore[assignment]
    settings: Settings = checkout_ctx["settings"]  # type: ignore[assignment]

    address = {
        "name": "Kabir",
        "phone": "9876543210",
        "line1": "Patel Wing",
        "city": "New Delhi",
        "state": "Delhi",
        "pincode": "110016",
    }

    # COD exceeding cap -> 400
    cod_too_big = await client.post(
        "/api/v1/orders",
        headers={"Idempotency-Key": "idem-cod-big"},
        json={
            "items": [{"product_id": expensive_id, "qty": 1}],
            "address": address,
            "payment_method": "cod",
        },
    )
    assert cod_too_big.status_code == 400
    assert cod_too_big.json()["error"]["code"] == "COD_LIMIT_EXCEEDED"

    # Drop order respects drop_stock=2
    drop_order = await client.post(
        "/api/v1/orders",
        headers={"Idempotency-Key": "idem-drop-1"},
        json={
            "items": [{"product_id": pid, "qty": 2}],
            "drop_slug": "flash-drop",
            "address": address,
            "payment_method": "upi",
        },
    )
    assert drop_order.status_code == 201
    assert drop_order.json()["subtotal_paise"] == 39800

    # Third drop item fails with DROP_STOCK_EXHAUSTED
    drop_over = await client.post(
        "/api/v1/orders",
        headers={"Idempotency-Key": "idem-drop-2"},
        json={
            "items": [{"product_id": pid, "qty": 1}],
            "drop_slug": "flash-drop",
            "address": address,
            "payment_method": "upi",
        },
    )
    assert drop_over.status_code == 409

    # Webhook signature check + idempotent payment.captured
    rp_order_id = drop_order.json()["payment"]["razorpay_order_id"]
    body = json.dumps({
        "event": "payment.captured",
        "payload": {"payment": {"entity": {"id": "pay_wh_1", "order_id": rp_order_id}}},
    }).encode("utf-8")

    bad_wh = await client.post(
        "/api/v1/payments/webhook/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": "wrong"},
    )
    assert bad_wh.status_code == 400

    wh_sig = hmac.new(
        settings.razorpay_webhook_secret.encode("utf-8"),  # type: ignore[union-attr]
        body,
        hashlib.sha256,
    ).hexdigest()
    ok_wh = await client.post(
        "/api/v1/payments/webhook/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": wh_sig},
    )
    assert ok_wh.status_code == 200
    # Idempotent replay
    ok_wh2 = await client.post(
        "/api/v1/payments/webhook/razorpay",
        content=body,
        headers={"X-Razorpay-Signature": wh_sig},
    )
    assert ok_wh2.status_code == 200
