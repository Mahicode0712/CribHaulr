from collections.abc import AsyncIterator

from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.core.database import get_session
from backend.main import app
from backend.models import Base


def test_health_endpoint_and_request_id() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "X-Request-ID" in response.headers


def test_ready_endpoint_checks_database(tmp_path) -> None:
    import asyncio

    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'ready.db'}")
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        response = TestClient(app).get("/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ready", "database": "ok"}
    finally:
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())


def test_http_errors_use_the_api_error_shape() -> None:
    response = TestClient(app).get("/missing")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "HTTP_ERROR", "message": "Not Found"}
    }


def test_expected_tables_have_timestamps_and_indexed_foreign_keys() -> None:
    expected_tables = {
        "profiles",
        "addresses",
        "vibes",
        "products",
        "product_vibes",
        "boxes",
        "box_items",
        "box_collaborators",
        "box_votes",
        "drops",
        "drop_items",
        "coupons",
        "orders",
        "order_items",
        "order_events",
        "payments",
        "stock_movements",
        "stock_reservations",
        "referrals",
        "notifications_log",
        "admin_audit_logs",
    }
    assert expected_tables <= set(Base.metadata.tables)

    for table_name in expected_tables:
        table = Base.metadata.tables[table_name]
        assert {"created_at", "updated_at"} <= set(table.columns.keys()), table_name
        indexed_columns = {
            column.name
            for index in table.indexes
            for column in index.columns
        }
        unique_columns = {
            column.name
            for constraint in table.constraints
            if getattr(constraint, "unique", False)
            for column in constraint.columns
        }
        for column in table.columns:
            if column.foreign_keys:
                assert column.index or column.name in indexed_columns | unique_columns, (
                    f"{table_name}.{column.name} FK missing index"
                )
