from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.api.deps import AuthenticatedUser, get_current_user, get_optional_user
from backend.core.database import get_session
from backend.main import app
from backend.models import Base
from backend.models.order import Order
from backend.models.profile import Profile, UserRole


@pytest_asyncio.fixture
async def account_client(tmp_path) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'account.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    current = {"user": AuthenticatedUser(id=uuid4(), role=UserRole.CUSTOMER, email="ananya@iitd.ac.in")}

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_current_user] = lambda: current["user"]
    app.dependency_overrides[get_optional_user] = lambda: current["user"]

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield {"client": client, "factory": factory, "current": current}
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_me_profile_and_addresses_crud(account_client: dict[str, object]) -> None:
    client: AsyncClient = account_client["client"]  # type: ignore[assignment]

    me_res = await client.get("/api/v1/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "ananya@iitd.ac.in"
    assert me_res.json()["referral_code"].startswith("CRIB")

    patch_res = await client.patch(
        "/api/v1/me",
        json={"name": "Ananya Rao", "phone": "9876543210", "college": "IIT Delhi"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["college"] == "IIT Delhi"

    addr1 = await client.post(
        "/api/v1/me/addresses",
        json={
            "name": "Ananya Rao",
            "phone": "9876543210",
            "line1": "Nilgiri Hostel",
            "hostel_block": "Block B",
            "room_no": "304",
            "city": "New Delhi",
            "state": "Delhi",
            "pincode": "110016",
            "is_default": True,
        },
    )
    assert addr1.status_code == 201
    addr1_id = addr1.json()["id"]
    assert addr1.json()["is_default"] is True

    addr2 = await client.post(
        "/api/v1/me/addresses",
        json={
            "name": "Ananya Home",
            "phone": "9876543210",
            "line1": "12 MG Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "pincode": "560001",
            "is_default": True,
        },
    )
    assert addr2.status_code == 201

    list_res = await client.get("/api/v1/me/addresses")
    assert list_res.status_code == 200
    items = list_res.json()
    assert len(items) == 2
    by_id = {item["id"]: item for item in items}
    assert by_id[addr1_id]["is_default"] is False
    assert by_id[addr2.json()["id"]]["is_default"] is True

    del_res = await client.delete(f"/api/v1/me/addresses/{addr1_id}")
    assert del_res.status_code == 204


@pytest.mark.asyncio
async def test_referrals_and_claim_guest_data(account_client: dict[str, object]) -> None:
    client: AsyncClient = account_client["client"]  # type: ignore[assignment]
    factory = account_client["factory"]
    current = account_client["current"]

    # Create referrer profile
    referrer_id = uuid4()
    async with factory() as session:
        session.add(
            Profile(
                id=referrer_id,
                name="Senior",
                role=UserRole.CUSTOMER.value,
                referral_code="CRIB9999",
            )
        )
        await session.commit()

    # Apply referral code
    apply_res = await client.post("/api/v1/referrals/apply", json={"code": "crib9999"})
    assert apply_res.status_code == 200
    assert apply_res.json()["referred_by"] == str(referrer_id)

    # Create a guest box and guest order while anonymous
    app.dependency_overrides[get_optional_user] = lambda: None
    box_res = await client.post(
        "/api/v1/boxes",
        json={"space": "desk", "budget_tier": 999, "vibe": "cozy"},
    )
    assert box_res.status_code == 201
    guest_token = box_res.json()["guest_token"]
    box_id = box_res.json()["id"]

    async with factory() as session:
        session.add(
            Order(
                guest_token=guest_token,
                guest_email="ananya@iitd.ac.in",
                guest_phone="9876543210",
                address_snapshot={"city": "Delhi"},
                subtotal_paise=99900,
                total_paise=99900,
                payment_method="upi",
                idempotency_key=f"guest-{uuid4()}",
            )
        )
        await session.commit()

    # Restore authenticated user and claim guest data
    app.dependency_overrides[get_optional_user] = lambda: current["user"]
    claim_res = await client.post(
        "/api/v1/auth/claim-guest-data",
        json={"guest_token": guest_token},
    )
    assert claim_res.status_code == 200
    assert claim_res.json()["claimed_boxes"] == 1
    assert claim_res.json()["claimed_orders"] >= 1

    # Now authenticated user owns the box
    owned_box = await client.get(f"/api/v1/boxes/{box_id}")
    assert owned_box.status_code == 200
