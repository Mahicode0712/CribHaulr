from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.api.deps import AuthenticatedUser, get_current_user, get_optional_user
from backend.core.database import get_session
from backend.main import app
from backend.models import Base
from backend.models.drop import Drop, DropItem
from backend.models.product import Product, ProductVibe
from backend.models.profile import UserRole
from backend.services.inventory import adjust_stock
from scripts.seed import PRODUCTS, VIBES


@pytest_asyncio.fixture
async def collab_client(tmp_path) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'collab.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    seeded_products: list[Product] = []
    async with factory() as session:
        for sku, name, category, price_paise, weights in PRODUCTS[:12]:
            product = Product(
                sku=sku,
                name=name,
                description=f"{name} for cozy hostel rooms",
                category=category,
                price_paise=price_paise,
                mrp_paise=price_paise,
                cost_paise=price_paise // 2,
                images=[],
                is_active=True,
            )
            session.add(product)
            await session.flush()
            await adjust_stock(session, product.id, 20, "correction", "test")
            session.add_all(
                ProductVibe(product_id=product.id, vibe=vibe, weight=w)
                for vibe, w in zip(VIBES, weights, strict=True)
            )
            seeded_products.append(product)

        now = datetime.now(UTC)
        live_drop = Drop(
            slug="freshers-box",
            title="Freshers' Box",
            vibe_id="cozy",
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(hours=24),
            is_active=True,
        )
        session.add(live_drop)
        await session.flush()
        session.add(
            DropItem(
                drop_id=live_drop.id,
                product_id=seeded_products[0].id,
                drop_price_paise=19900,
                drop_stock=10,
            )
        )
        await session.commit()

    user = AuthenticatedUser(id=uuid4(), role=UserRole.CUSTOMER, email="roomie1@iitd.ac.in")
    current_user = {"user": None}

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_optional_user] = lambda: current_user["user"]
    app.dependency_overrides[get_current_user] = lambda: user

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield {
                "client": client,
                "user": user,
                "current_user": current_user,
                "products": seeded_products,
            }
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_box_autostarter_item_add_remove_recompute_mine_and_delete(
    collab_client: dict[str, object],
) -> None:
    client: AsyncClient = collab_client["client"]  # type: ignore[assignment]
    current_user = collab_client["current_user"]
    user: AuthenticatedUser = collab_client["user"]  # type: ignore[assignment]
    products: list[Product] = collab_client["products"]  # type: ignore[assignment]

    current_user["user"] = user
    created = await client.post(
        "/api/v1/boxes",
        json={"space": "desk", "budget_tier": 1999, "vibe": "cozy"},
    )
    assert created.status_code == 201
    box = created.json()
    assert 4 <= len(box["items"]) <= 5
    assert box["vibe_score"] > 0

    # Add an extra item via POST /boxes/{id}/items/{product_id}
    extra_pid = str(products[-1].id)
    added = await client.post(f"/api/v1/boxes/{box['id']}/items/{extra_pid}", json={"qty": 1})
    assert added.status_code == 200

    recomputed = await client.post(f"/api/v1/boxes/{box['id']}/recompute")
    assert recomputed.status_code == 200
    assert recomputed.json()["budget_status"] in {"under_budget", "on_budget", "over_budget"}

    removed = await client.delete(f"/api/v1/boxes/{box['id']}/items/{extra_pid}")
    assert removed.status_code == 200

    mine = await client.get("/api/v1/boxes/mine")
    assert mine.status_code == 200
    assert len(mine.json()) == 1

    deleted = await client.delete(f"/api/v1/boxes/{box['id']}")
    assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_recommend_roommate_mode_and_drops(
    collab_client: dict[str, object],
) -> None:
    client: AsyncClient = collab_client["client"]  # type: ignore[assignment]
    products: list[Product] = collab_client["products"]  # type: ignore[assignment]

    rec = await client.post(
        "/api/v1/recommend",
        json={
            "vibe": "cozy",
            "budget_tier": 1999,
            "space": "desk",
            "query": "cozy room under 1500 for a small hostel desk",
        },
    )
    assert rec.status_code == 200
    rec_data = rec.json()
    assert 4 <= len(rec_data["items"]) <= 5
    assert rec_data["used_llm"] is False

    # Create guest box, invite roommate, join, vote
    created = await client.post(
        "/api/v1/boxes",
        json={"space": "desk", "budget_tier": 1999, "vibe": "cozy"},
    )
    box = created.json()
    owner_token = box["guest_token"]

    invite = await client.post(
        f"/api/v1/boxes/{box['id']}/invite",
        headers={"X-Guest-Token": owner_token},
    )
    assert invite.status_code == 200
    invite_token = invite.json()["invite_token"]

    joined = await client.post(
        "/api/v1/boxes/join",
        json={"invite_token": invite_token, "display_name": "Roomie B"},
    )
    assert joined.status_code == 200
    roomie_token = joined.json()["guest_token"]
    assert roomie_token is not None

    collabs = await client.get(
        f"/api/v1/boxes/{box['id']}/collaborators",
        headers={"X-Guest-Token": roomie_token},
    )
    assert collabs.status_code == 200
    assert len(collabs.json()) == 1

    pid = str(products[0].id)
    v1_res = await client.post(
        f"/api/v1/boxes/{box['id']}/votes",
        headers={"X-Guest-Token": roomie_token},
        json={"product_id": pid, "value": 1},
    )
    assert v1_res.status_code == 200
    assert v1_res.json()[0]["net_score"] == 1

    # Drops
    drops_res = await client.get("/api/v1/drops")
    assert drops_res.status_code == 200
    assert len(drops_res.json()) == 1
    assert drops_res.json()[0]["status"] == "live"
    assert drops_res.json()[0]["countdown_seconds"] > 0

    single_drop = await client.get("/api/v1/drops/freshers-box")
    assert single_drop.status_code == 200
    assert single_drop.json()["items"][0]["drop_price_paise"] == 19900
