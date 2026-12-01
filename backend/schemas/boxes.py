from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.schemas.catalog import ProductRead


class BoxCreate(BaseModel):
    space: str = Field(min_length=1, max_length=80)
    budget_tier: int = Field(gt=0, description="Budget tier in whole INR")
    vibe: str = Field(min_length=1, max_length=80)
    name: str | None = Field(default=None, max_length=160)
    auto_populate: bool = True


class BoxPatch(BaseModel):
    space: str | None = Field(default=None, min_length=1, max_length=80)
    budget_tier: int | None = Field(default=None, gt=0)
    vibe: str | None = Field(default=None, min_length=1, max_length=80)
    name: str | None = Field(default=None, max_length=160)
    status: Literal["draft", "saved", "ordered"] | None = None

    @model_validator(mode="after")
    def reject_null_values(self) -> "BoxPatch":
        non_nullable = {"space", "budget_tier", "vibe", "status"}
        dumped = self.model_dump(exclude_unset=True)
        if any(value is None for field, value in dumped.items() if field in non_nullable):
            raise ValueError("Box fields cannot be null")
        return self


class BoxItemInput(BaseModel):
    product_id: UUID
    qty: int = Field(ge=1, le=99)


class BoxItemAddInput(BaseModel):
    qty: int = Field(default=1, ge=1, le=99)


class BoxItemsReplace(BaseModel):
    items: list[BoxItemInput] = Field(max_length=50)

    @model_validator(mode="after")
    def reject_duplicate_products(self) -> "BoxItemsReplace":
        product_ids = [item.product_id for item in self.items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Each product may only appear once")
        return self


class BoxItemRead(BaseModel):
    qty: int
    added_by: str | None = None
    product: ProductRead


class BoxRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID | None = None
    name: str | None = None
    status: str = "draft"
    space: str
    budget_tier: int
    vibe: str
    total_paise: int
    vibe_score: int
    share_slug: str | None
    items: list[BoxItemRead]
    created_at: datetime
    updated_at: datetime


class BoxCreated(BoxRead):
    guest_token: str | None = None


class BoxRecomputeRead(BaseModel):
    box_id: UUID
    total_paise: int
    budget_tier_paise: int
    vibe_score: int
    budget_status: Literal["under_budget", "on_budget", "over_budget"]
    over_budget_paise: int
    warnings: list[str]


class RecommendRequest(BaseModel):
    vibe: str = Field(min_length=1, max_length=80)
    budget_tier: int = Field(gt=0)
    space: str = Field(default="desk", min_length=1, max_length=80)
    query: str | None = Field(default=None, max_length=300)


class RecommendResponse(BaseModel):
    vibe: str
    budget_tier: int
    space: str
    total_paise: int
    vibe_score: int
    used_llm: bool = False
    items: list[ProductRead]


class BoxInviteRead(BaseModel):
    box_id: UUID
    invite_token: str
    invite_path: str


class BoxJoinInput(BaseModel):
    invite_token: str = Field(min_length=4, max_length=100)
    display_name: str | None = Field(default=None, max_length=120)


class BoxJoinResult(BaseModel):
    box: BoxRead
    guest_token: str | None = None
    role: str


class BoxCollaboratorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    box_id: UUID
    user_id: UUID | None
    display_name: str | None
    role: str
    created_at: datetime


class BoxVoteInput(BaseModel):
    product_id: UUID
    value: Literal[-1, 1]


class ProductVoteSummary(BaseModel):
    product_id: UUID
    upvotes: int
    downvotes: int
    net_score: int
    total_votes: int
