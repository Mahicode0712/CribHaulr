import hashlib
import json
import logging
from typing import Any

import httpx

from backend.core.config import get_settings

logger = logging.getLogger(__name__)

CATALOG_VERSION_KEY = "cribhaulr:catalog:version"
VIBES_CACHE_KEY = "cribhaulr:vibes:v1"


class UpstashCache:
    """Async Upstash Redis REST client with graceful no-op fallback."""

    def __init__(self, rest_url: str | None, rest_token: str | None) -> None:
        self.rest_url = rest_url.rstrip("/") if rest_url else None
        self.rest_token = rest_token

    @property
    def enabled(self) -> bool:
        return bool(self.rest_url and self.rest_token)

    async def _command(self, *args: object) -> Any:
        if not self.enabled:
            return None
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                response = await client.post(
                    f"{self.rest_url}",
                    headers={"Authorization": f"Bearer {self.rest_token}"},
                    json=list(args),
                )
                response.raise_for_status()
                return response.json().get("result")
        except Exception as exc:
            logger.warning("Redis cache command failed (%s): %s", args[0] if args else "", exc)
            return None

    async def get_json(self, key: str) -> Any | None:
        raw = await self._command("GET", key)
        if not raw or not isinstance(raw, str):
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        encoded = json.dumps(value, default=str)
        await self._command("SET", key, encoded, "EX", ttl_seconds)

    async def delete(self, *keys: str) -> None:
        if keys:
            await self._command("DEL", *keys)

    async def incr(self, key: str) -> int:
        result = await self._command("INCR", key)
        return int(result) if result is not None else 1

    async def get_catalog_version(self) -> int:
        raw = await self._command("GET", CATALOG_VERSION_KEY)
        try:
            return int(raw) if raw is not None else 1
        except (TypeError, ValueError):
            return 1

    async def invalidate_catalog(self) -> None:
        await self.delete(VIBES_CACHE_KEY)
        await self.incr(CATALOG_VERSION_KEY)


def get_cache() -> UpstashCache:
    settings = get_settings()
    return UpstashCache(settings.upstash_redis_rest_url, settings.upstash_redis_rest_token)


def make_products_cache_key(version: int, params: dict[str, Any]) -> str:
    digest = hashlib.sha256(
        json.dumps(params, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:16]
    return f"cribhaulr:products:v{version}:{digest}"
