import secrets
from collections import defaultdict
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import AuthenticatedUser, get_optional_user
from backend.api.v1 import _box_read, _not_found, _owned_box, _product_read
from backend.core.config import get_settings
from backend.core.database import get_session
from backend.core.security import generate_signed_guest_token
from backend.models.box import Box
from backend.models.box_collaboration import BoxCollaborator, BoxVote
from backend.models.drop import Drop, DropItem
from backend.models.product import Product, ProductVibe
from backend.schemas.boxes import (
    BoxCollaboratorRead,
    BoxInviteRead,
    BoxJoinInput,
    BoxJoinResult,
    BoxVoteInput,
    ProductVoteSummary,
    RecommendRequest,
    RecommendResponse,
)
from backend.schemas.drops import DropItemRead, DropRead
from backend.services.recommender import select_recommended_products
from backend.services.vibe_score import calculate_vibe_score

router = APIRouter(prefix="/api/v1")
DbSession = Annotated[AsyncSession, Depends(get_session)]


@router.post("/recommend", response_model=RecommendResponse, tags=["recommendations"])
async def recommend_box(
    payload: RecommendRequest,
    session: DbSession,
) -> RecommendResponse:
    products, parsed = await select_recommended_products(
        session,
        vibe=payload.vibe,
        budget_tier_inr=payload.budget_tier,
        space=payload.space,
        query_text=payload.query,
    )
    effective_vibe = parsed.vibe if parsed and parsed.vibe else payload.vibe
    effective_space = parsed.space if parsed and parsed.space else payload.space

    product_ids = [p.id for p in products]
    weights_by_id: dict[UUID, float] = {}
    if product_ids:
        rows = (
            await session.execute(
                select(ProductVibe.product_id, ProductVibe.weight).where(
                    ProductVibe.product_id.in_(product_ids),
                    ProductVibe.vibe == effective_vibe,
                )
            )
        ).all()
        weights_by_id = {pid: float(w) for pid, w in rows}

    total_paise = sum(p.price_paise for p in products)
    vibe_score = calculate_vibe_score(
        weights=[weights_by_id.get(p.id, 0.4) for p in products],
        categories=[p.category for p in products],
        total_paise=total_paise,
        budget_paise=payload.budget_tier * 100,
    )
    return RecommendResponse(
        vibe=effective_vibe,
        budget_tier=payload.budget_tier,
        space=effective_space,
        total_paise=total_paise,
        vibe_score=vibe_score,
        used_llm=bool(get_settings().enable_llm_recommend and get_settings().llm_api_key),
        items=[await _product_read(session, p) for p in products],
    )


@router.post("/boxes/{box_id}/invite", response_model=BoxInviteRead, tags=["roommate"])
async def create_box_invite(
    box_id: UUID,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxInviteRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=False)
    if box.invite_token is None:
        box.invite_token = secrets.token_urlsafe(12)
        await session.commit()
        await session.refresh(box)
    return BoxInviteRead(
        box_id=box.id,
        invite_token=box.invite_token,
        invite_path=f"/builder?invite={box.invite_token}",
    )


@router.post("/boxes/join", response_model=BoxJoinResult, tags=["roommate"])
async def join_box(
    payload: BoxJoinInput,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxJoinResult:
    box = await session.scalar(
        select(Box).where(Box.invite_token == payload.invite_token)
    )
    if box is None:
        raise _not_found("Box invite")

    issued_guest_token: str | None = None
    if user is not None:
        existing = await session.scalar(
            select(BoxCollaborator).where(
                BoxCollaborator.box_id == box.id,
                BoxCollaborator.user_id == user.id,
            )
        )
        if existing is None:
            session.add(
                BoxCollaborator(
                    box_id=box.id,
                    user_id=user.id,
                    display_name=payload.display_name or (user.email.split("@")[0] if user.email else "Roommate"),
                    role="editor",
                )
            )
    else:
        token = x_guest_token or generate_signed_guest_token()
        if x_guest_token is None:
            issued_guest_token = token
        existing = await session.scalar(
            select(BoxCollaborator).where(
                BoxCollaborator.box_id == box.id,
                BoxCollaborator.guest_token == token,
            )
        )
        if existing is None:
            session.add(
                BoxCollaborator(
                    box_id=box.id,
                    guest_token=token,
                    display_name=payload.display_name or "Roommate",
                    role="editor",
                )
            )

    await session.commit()
    return BoxJoinResult(
        box=await _box_read(session, box),
        guest_token=issued_guest_token,
        role="editor",
    )


@router.get("/boxes/{box_id}/collaborators", response_model=list[BoxCollaboratorRead], tags=["roommate"])
async def list_box_collaborators(
    box_id: UUID,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> list[BoxCollaboratorRead]:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    collaborators = (
        await session.scalars(
            select(BoxCollaborator)
            .where(BoxCollaborator.box_id == box.id)
            .order_by(BoxCollaborator.created_at)
        )
    ).all()
    return [BoxCollaboratorRead.model_validate(c) for c in collaborators]


@router.post("/boxes/{box_id}/votes", response_model=list[ProductVoteSummary], tags=["roommate"])
async def vote_box_product(
    box_id: UUID,
    payload: BoxVoteInput,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> list[ProductVoteSummary]:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    product = await session.get(Product, payload.product_id)
    if product is None or product.deleted_at is not None:
        raise _not_found("Product")

    voter_id = f"user:{user.id}" if user is not None else f"guest:{x_guest_token}"
    vote = await session.scalar(
        select(BoxVote).where(
            BoxVote.box_id == box.id,
            BoxVote.product_id == payload.product_id,
            BoxVote.voter_id == voter_id,
        )
    )
    if vote is None:
        session.add(
            BoxVote(
                box_id=box.id,
                product_id=payload.product_id,
                voter_id=voter_id,
                value=payload.value,
            )
        )
    else:
        vote.value = payload.value
    await session.commit()
    return await get_box_votes(box_id, session, user, x_guest_token)


@router.get("/boxes/{box_id}/votes", response_model=list[ProductVoteSummary], tags=["roommate"])
async def get_box_votes(
    box_id: UUID,
    session: DbSession,
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> list[ProductVoteSummary]:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    votes = (
        await session.scalars(select(BoxVote).where(BoxVote.box_id == box.id))
    ).all()
    counts: dict[UUID, dict[str, int]] = defaultdict(lambda: {"up": 0, "down": 0})
    for vote in votes:
        if vote.value > 0:
            counts[vote.product_id]["up"] += 1
        else:
            counts[vote.product_id]["down"] += 1

    summaries = []
    for product_id, tally in counts.items():
        up, down = tally["up"], tally["down"]
        summaries.append(
            ProductVoteSummary(
                product_id=product_id,
                upvotes=up,
                downvotes=down,
                net_score=up - down,
                total_votes=up + down,
            )
        )
    summaries.sort(key=lambda s: (-s.net_score, -s.total_votes))
    return summaries


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


async def _drop_read(session: AsyncSession, drop: Drop) -> DropRead:
    now = datetime.now(UTC)
    starts = _as_utc(drop.starts_at)
    ends = _as_utc(drop.ends_at)
    if now < starts:
        drop_status = "upcoming"
        countdown = int((starts - now).total_seconds())
    elif now <= ends:
        drop_status = "live"
        countdown = int((ends - now).total_seconds())
    else:
        drop_status = "ended"
        countdown = 0

    rows = (
        await session.execute(
            select(DropItem, Product)
            .join(Product, Product.id == DropItem.product_id)
            .where(DropItem.drop_id == drop.id)
            .order_by(DropItem.created_at)
        )
    ).all()
    items = [
        DropItemRead(
            id=di.id,
            product_id=di.product_id,
            drop_price_paise=di.drop_price_paise,
            drop_stock=di.drop_stock,
            product=await _product_read(session, product),
        )
        for di, product in rows
    ]
    return DropRead(
        id=drop.id,
        slug=drop.slug,
        title=drop.title,
        subtitle=drop.subtitle,
        badge=drop.badge,
        description=drop.description,
        vibe_id=drop.vibe_id,
        bundle_price_paise=drop.bundle_price_paise,
        banner_image=drop.banner_image,
        starts_at=starts,
        ends_at=ends,
        is_active=drop.is_active,
        status=drop_status,  # type: ignore[arg-type]
        countdown_seconds=max(0, countdown),
        items=items,
    )


@router.get("/drops", response_model=list[DropRead], tags=["drops"])
async def list_drops(session: DbSession) -> list[DropRead]:
    now = datetime.now(UTC)
    drops = (
        await session.scalars(
            select(Drop)
            .where(Drop.is_active.is_(True), Drop.ends_at >= now)
            .order_by(Drop.starts_at.asc())
        )
    ).all()
    return [await _drop_read(session, d) for d in drops]


@router.get("/drops/{slug}", response_model=DropRead, tags=["drops"])
async def get_drop(slug: str, session: DbSession) -> DropRead:
    drop = await session.scalar(
        select(Drop).where(Drop.slug == slug, Drop.is_active.is_(True))
    )
    if drop is None:
        raise _not_found("Drop")
    return await _drop_read(session, drop)
