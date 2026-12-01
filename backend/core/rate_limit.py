import math
import time
from collections import defaultdict, deque

import httpx
from fastapi import HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from backend.core.config import get_settings


class SlidingWindowRateLimiter:
    """Sliding-window rate limiter using Upstash Redis REST or in-memory fallback."""

    def __init__(self) -> None:
        self._local_windows: dict[str, deque[float]] = defaultdict(deque)

    async def check(
        self, key: str, *, limit: int, window_seconds: int = 60
    ) -> tuple[bool, int]:
        settings = get_settings()
        now = time.time()
        window_start = now - window_seconds

        if settings.upstash_redis_rest_url and settings.upstash_redis_rest_token:
            try:
                base = settings.upstash_redis_rest_url.rstrip("/")
                headers = {"Authorization": f"Bearer {settings.upstash_redis_rest_token}"}
                member = f"{now}:{id(self)}"
                pipeline = [
                    ["ZREMRANGEBYSCORE", key, 0, window_start],
                    ["ZCARD", key],
                    ["ZADD", key, now, member],
                    ["EXPIRE", key, window_seconds + 1],
                ]
                async with httpx.AsyncClient(timeout=2.0) as client:
                    res = await client.post(f"{base}/pipeline", headers=headers, json=pipeline)
                    res.raise_for_status()
                    results = res.json()
                    count = int(results[1]["result"])
                    if count >= limit:
                        return False, max(1, window_seconds)
                    return True, 0
            except Exception:
                # Fall back to local sliding window if Redis is temporarily unreachable
                pass

        dq = self._local_windows[key]
        while dq and dq[0] <= window_start:
            dq.popleft()
        if len(dq) >= limit:
            retry_after = max(1, math.ceil(dq[0] + window_seconds - now))
            return False, retry_after
        dq.append(now)
        return True, 0


rate_limiter = SlidingWindowRateLimiter()


def _policy_for_request(request: Request) -> tuple[str, int, int] | None:
    path = request.url.path
    if path in {"/health", "/ready"} or not path.startswith("/api/"):
        return None
    if path.startswith("/api/v1/payments/") or path.startswith("/api/v1/auth/"):
        return "strict_auth_pay", 20, 60
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and (
        path.startswith("/api/v1/orders") or path.startswith("/api/v1/checkout")
    ):
        return "strict_checkout", 20, 60
    if request.method == "GET" and (
        path.startswith("/api/v1/products") or path.startswith("/api/v1/vibes") or path.startswith("/api/v1/drops")
    ):
        return "catalog_read", 120, 60
    return "api_default", 60, 60


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        policy = _policy_for_request(request)
        if policy is None:
            return await call_next(request)

        bucket, limit, window = policy
        client_ip = request.client.host if request.client else "unknown"
        key = f"rl:{bucket}:{client_ip}"
        allowed, retry_after = await rate_limiter.check(
            key, limit=limit, window_seconds=window
        )
        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(retry_after)},
                content={
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "Too many requests. Please slow down and try again.",
                    }
                },
            )
        return await call_next(request)


async def enforce_rate_limit(key: str, *, limit: int = 10, window_seconds: int = 60) -> None:
    allowed, retry_after = await rate_limiter.check(
        key, limit=limit, window_seconds=window_seconds
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(retry_after)},
            detail={
                "code": "RATE_LIMITED",
                "message": "Too many requests. Please retry shortly.",
            },
        )
