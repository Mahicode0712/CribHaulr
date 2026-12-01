from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VibeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    tagline: str | None = None
    description: str | None = None
    palette: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class ProductVibeRead(BaseModel):
    vibe: str
    weight: float


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    name: str
    description: str | None = None
    category: str
    price_paise: int
    mrp_paise: int
    gst_rate: int = 18
    stock: int
    available_stock: int
    images: list[object]
    sprite_url: str | None = None
    space_anchors: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    is_popular: bool = False
    is_active: bool
    vibes: list[ProductVibeRead] = Field(default_factory=list)


class ProductPage(BaseModel):
    items: list[ProductRead]
    total: int
    limit: int
    offset: int
    page: int = 1
