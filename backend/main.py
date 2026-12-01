import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.account import router as account_router
from backend.api.admin import router as admin_router
from backend.api.checkout import router as checkout_router
from backend.api.drops_collab import router as drops_collab_router
from backend.api.v1 import router as v1_router
from backend.core.config import get_settings
from backend.core.database import get_session
from backend.core.errors import install_error_handlers
from backend.core.logging import RequestContextMiddleware, configure_logging
from backend.core.middleware import RequestBodySizeLimitMiddleware, SecurityHeadersMiddleware
from backend.core.rate_limit import RateLimitMiddleware
from backend.core.reservation_tasks import reservation_cleanup_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    cleanup_task = None
    if settings.database_url:
        cleanup_task = asyncio.create_task(reservation_cleanup_loop())
    try:
        yield
    finally:
        if cleanup_task is not None:
            cleanup_task.cancel()
            try:
                await cleanup_task
            except asyncio.CancelledError:
                pass


settings = get_settings()
app = FastAPI(
    title="CribHaulr API",
    version="1.0.0",
    description="Production backend for CribHaulr build-your-own dorm & hostel box e-commerce.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestBodySizeLimitMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestContextMiddleware)

install_error_handlers(app)
app.include_router(v1_router)
app.include_router(drops_collab_router)
app.include_router(checkout_router)
app.include_router(account_router)
app.include_router(admin_router)


@app.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready", tags=["system"])
async def ready(session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "DATABASE_UNAVAILABLE", "message": "Database readiness check failed"},
        ) from exc
    return {"status": "ready", "database": "ok"}
