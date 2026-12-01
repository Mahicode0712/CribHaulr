from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.schemas.catalog import ProductRead


class DropItemRead(BaseModel):
    id: UUID
    product_id: UUID
    drop_price_paise: int
    drop_stock: int
    product: ProductRead


class DropRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    title: str
    subtitle: str | None = None
    badge: str | None = None
    description: str | None = None
    vibe_id: str | None = None
    bundle_price_paise: int | None = None
    banner_image: str | None = None
    starts_at: datetime
    ends_at: datetime
    is_active: bool
    status: Literal["live", "upcoming", "ended"]
    countdown_seconds: int
    items: list[DropItemRead]
