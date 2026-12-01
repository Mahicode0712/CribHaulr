from collections.abc import AsyncIterator
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.api import v1
from backend.core.database import get_session
from backend.main import app
from backend.models import Base
from backend.models.product import Product, ProductVibe
from backend.models.vibe import Vibe
from backend.services.inventory import adjust_stock
from scripts.seed import ALL_SEED_PRODUCTS, SEED_COUPONS, SEED_VIBES, VIBES


class InMemoryCache:
    enabled = True

    def __init__(self) -> None:
        self.store: dict[str, object] = {}
        self.version = 1
        self.hits = 0

    async def get_json(self, key: str):
        if key in self.store:
            self.hits += 1
            return self.store[key]
        return None

    async def set_json(self, key: str, value: object, ttl_seconds: int = 60) -> None:
        self.store[key] = value

    async def get_catalog_version(self) -> int:
        return self.version

    async def invalidate_catalog(self) -> None:
        self.store.pop("cribhaulr:vibes:v1", None)
        self.version += 1


@pytest_asyncio.fixture
async def catalog_client(tmp_path, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[dict[str, object]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'catalog.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    cache = InMemoryCache()
    monkeypatch.setattr(v1, "get_cache", lambda: cache)

    async with factory() as session:
        for vibe_data in SEED_VIBES:
            session.add(Vibe(**vibe_data, is_active=True))
        for idx, (sku, name, category, price_paise, weights) in enumerate(ALL_SEED_PRODUCTS[:10]):
            product = Product(
                sku=sku,
                name=name,
                description=f"{name} dorm essential",
                category=category,
                price_paise=price_paise,
                mrp_paise=price_paise,
                cost_paise=price_paise // 2,
                images=[],
                tags=[category.lower()],
                is_popular=(idx == 0),
                is_active=True,
            )
            session.add(product)
            await session.flush()
            await adjust_stock(session, product.id, 10, "correction", "seed")
            session.add_all(
                ProductVibe(product_id=product.id, vibe=vibe, weight=w)
                for vibe, w in zip(VIBES, weights, strict=True)
            )
        # Soft-deleted product must never appear
        session.add(
            Product(
                sku="DEL-001",
                name="Deleted Item",
                category="Decor",
                price_paise=10000,
                mrp_paise=10000,
                cost_paise=5000,
                images=[],
                is_active=True,
                deleted_at=datetime.now(UTC),
            )
        )
        await session.commit()

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield {"client": client, "cache": cache}
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_vibes_and_products_search_sort_pagination_and_cache(
    catalog_client: dict[str, object],
) -> None:
    client: AsyncClient = catalog_client["client"]  # type: ignore[assignment]
    cache: InMemoryCache = catalog_client["cache"]  # type: ignore[assignment]

    vibes_res = await client.get("/api/v1/vibes")
    assert vibes_res.status_code == 200
    assert len(vibes_res.json()) == 5
    # Second request hits cache
    vibes_res2 = await client.get("/api/v1/vibes")
    assert vibes_res2.status_code == 200
    assert cache.hits >= 1

    # Search excludes soft-deleted product
    del_search = await client.get("/api/v1/products", params={"search": "Deleted"})
    assert del_search.status_code == 200
    assert del_search.json()["total"] == 0

    # Price sort and page pagination
    p1 = await client.get(
        "/api/v1/products",
        params={"sort": "price_asc", "page": 1, "limit": 3},
    )
    assert p1.status_code == 200
    data1 = p1.json()
    assert data1["page"] == 1
    assert data1["total"] == 10
    prices = [item["price_paise"] for item in data1["items"]]
    assert prices == sorted(prices)

    # Cache hit on identical query
    prev_hits = cache.hits
    await client.get("/api/v1/products", params={"sort": "price_asc", "page": 1, "limit": 3})
    assert cache.hits == prev_hits + 1


def test_seed_catalog_has_45_products_5_vibes_and_coupons() -> None:
    assert len(ALL_SEED_PRODUCTS) == 45
    assert len(SEED_VIBES) == 5
    assert len(SEED_COUPONS) >= 4
