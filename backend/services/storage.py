import secrets
from pathlib import Path
from typing import Protocol

import httpx

from backend.core.config import get_settings


class StorageProvider(Protocol):
    async def upload_product_image(
        self, *, filename: str, content: bytes, content_type: str
    ) -> str: ...


class SupabaseStorageProvider:
    async def upload_product_image(
        self, *, filename: str, content: bytes, content_type: str
    ) -> str:
        settings = get_settings()
        safe_ext = Path(filename).suffix.lower() or ".png"
        object_path = f"products/{secrets.token_hex(12)}{safe_ext}"

        if not settings.supabase_url or not settings.supabase_secret_key:
            return f"/uploads/{object_path}"

        base = settings.supabase_url.rstrip("/")
        bucket = settings.supabase_storage_bucket
        upload_url = f"{base}/storage/v1/object/{bucket}/{object_path}"

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                upload_url,
                headers={
                    "Authorization": f"Bearer {settings.supabase_secret_key}",
                    "apikey": settings.supabase_secret_key,
                    "Content-Type": content_type,
                    "x-upsert": "true",
                },
                content=content,
            )
            response.raise_for_status()

        return f"{base}/storage/v1/object/public/{bucket}/{object_path}"


def get_storage_provider() -> StorageProvider:
    return SupabaseStorageProvider()
