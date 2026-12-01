from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from backend.api.deps import get_optional_user
from backend.core.database import get_session
from backend.main import app
from backend.models import Base
from backend.models.product import Product, ProductVibe
from backend.services.inventory import adjust_stock
from scripts.seed import PRODUCTS, VIBES


@pytest_asyncio.fixture
async def test_session_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    yield session_factory
    await engine.dispose()


@pytest_asyncio.fixture
async def api_client(test_session_factory) -> AsyncIterator[AsyncClient]:
    async def override_session() -> AsyncIterator[AsyncSession]:
        async with test_session_factory() as session:
            yield session

    async def anonymous_user():
        return None

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_optional_user] = anonymous_user
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def seeded_client(
    api_client: AsyncClient, test_session_factory
) -> AsyncIterator[AsyncClient]:
    async with test_session_factory() as session:
        for sku, name, category, price_paise, weights in PRODUCTS:
            product = Product(
                sku=sku,
                name=name,
                category=category,
                price_paise=price_paise,
                mrp_paise=price_paise,
                cost_paise=price_paise // 2,
                images=[],
                is_active=True,
            )
            session.add(product)
            await session.flush()
            await adjust_stock(
                session,
                product.id,
                10,
                "correction",
                "Test fixture stock",
            )
            session.add_all(
                ProductVibe(product_id=product.id, vibe=vibe, weight=weight)
                for vibe, weight in zip(VIBES, weights, strict=True)
            )
        await session.commit()
    yield api_client


@pytest.mark.asyncio
async def test_products_support_vibe_price_and_stock_filters(
    seeded_client: AsyncClient,
) -> None:
    response = await seeded_client.get(
        "/api/v1/products",
        params={
            "category": "Desk",
            "vibe": "neon-gamer",
            "min_price_paise": 20_000,
            "max_price_paise": 80_000,
            "in_stock": "true",
            "limit": 1,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] > 0
    assert len(payload["items"]) == 1
    assert payload["items"][0]["category"] == "Desk"
    assert payload["items"][0]["stock"] > 0
    assert payload["limit"] == 1
    product = await seeded_client.get(f"/api/v1/products/{payload['items'][0]['id']}")
    assert product.status_code == 200
    assert product.json()["id"] == payload["items"][0]["id"]


@pytest.mark.asyncio
async def test_box_items_are_repriced_and_shared_from_server_data(
    seeded_client: AsyncClient,
) -> None:
    created = await seeded_client.post(
        "/api/v1/boxes",
        json={"space": "desk", "budget_tier": 1999, "vibe": "cozy"},
    )
    assert created.status_code == 201
    box = created.json()

    product_response = await seeded_client.get("/api/v1/products")
    products = product_response.json()["items"][:4]
    put_items = await seeded_client.put(
        f"/api/v1/boxes/{box['id']}/items",
        headers={"X-Guest-Token": box["guest_token"]},
        json={
            "items": [
                {"product_id": product["id"], "qty": 1}
                for product in products
            ]
        },
    )
    assert put_items.status_code == 200
    saved_box = put_items.json()
    assert saved_box["total_paise"] == sum(
        product["price_paise"] for product in products
    )
    assert saved_box["vibe_score"] > 0

    private_box = await seeded_client.get(
        f"/api/v1/boxes/{box['id']}",
        headers={"X-Guest-Token": box["guest_token"]},
    )
    assert private_box.status_code == 200
    patched = await seeded_client.patch(
        f"/api/v1/boxes/{box['id']}",
        headers={"X-Guest-Token": box["guest_token"]},
        json={"space": "bed", "budget_tier": 100},
    )
    assert patched.status_code == 200
    assert patched.json()["space"] == "bed"
    assert patched.json()["budget_tier"] == 100
    assert patched.json()["total_paise"] == saved_box["total_paise"]

    shared = await seeded_client.post(
        f"/api/v1/boxes/{box['id']}/share",
        headers={"X-Guest-Token": box["guest_token"]},
    )
    assert shared.status_code == 200
    public_box = await seeded_client.get(
        f"/api/v1/shared/{shared.json()['share_slug']}"
    )
    assert public_box.status_code == 200
    assert public_box.json()["total_paise"] == patched.json()["total_paise"]


@pytest.mark.asyncio
async def test_box_access_requires_owner_or_guest_token(
    seeded_client: AsyncClient,
) -> None:
    created = await seeded_client.post(
        "/api/v1/boxes",
        json={"space": "bed", "budget_tier": 999, "vibe": "cozy"},
    )
    response = await seeded_client.get(f"/api/v1/boxes/{created.json()['id']}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_seed_contains_thirty_products_with_five_vibe_weights_each() -> None:
    assert len(PRODUCTS) == 30
    assert len(VIBES) == 5
    assert all(len(weights) == len(VIBES) for *_, weights in PRODUCTS)
