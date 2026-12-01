import hmac
import secrets
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import AuthenticatedUser, get_current_user, get_optional_user
from backend.core.database import get_session
from backend.core.security import generate_signed_guest_token
from backend.models.box import Box, BoxItem
from backend.models.box_collaboration import BoxCollaborator
from backend.models.product import Product, ProductVibe
from backend.models.stock_reservation import StockReservation
from backend.models.vibe import Vibe
from backend.schemas.boxes import (
    BoxCreated,
    BoxCreate,
    BoxItemAddInput,
    BoxItemRead,
    BoxItemsReplace,
    BoxPatch,
    BoxRead,
    BoxRecomputeRead,
)
from backend.schemas.catalog import ProductPage, ProductRead, ProductVibeRead, VibeRead
from backend.services.cache import VIBES_CACHE_KEY, get_cache, make_products_cache_key
from backend.services.inventory import get_available_stock
from backend.services.recommender import select_recommended_products
from backend.services.vibe_score import calculate_vibe_score

router = APIRouter(prefix="/api/v1")

_CATEGORY_ALIASES = {
    "desk_study": "desk",
    "fun_extras": "fun",
}
_VIBE_ALIASES = {
    "clean-minimalist": "minimalist",
    "kawaii-dream": "kawaii",
}


def _normalize_category(category: str) -> str:
    lower = category.strip().lower()
    return _CATEGORY_ALIASES.get(lower, lower)


def _normalize_vibe(vibe: str) -> str:
    lower = vibe.strip().lower()
    return _VIBE_ALIASES.get(lower, lower)


def _not_found(resource: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "NOT_FOUND", "message": f"{resource} not found"},
    )


async def _product_read(session: AsyncSession, product: Product) -> ProductRead:
    vibes = (
        await session.execute(
            select(ProductVibe.vibe, ProductVibe.weight)
            .where(ProductVibe.product_id == product.id)
            .order_by(ProductVibe.vibe)
        )
    ).all()
    return ProductRead(
        id=product.id,
        sku=product.sku,
        name=product.name,
        description=product.description,
        category=product.category,
        price_paise=product.price_paise,
        mrp_paise=product.mrp_paise,
        gst_rate=product.gst_rate,
        stock=product.stock,
        available_stock=await get_available_stock(session, product.id),
        images=product.images,
        sprite_url=product.sprite_url,
        space_anchors=product.space_anchors or {},
        tags=list(product.tags or []),
        is_popular=product.is_popular,
        is_active=product.is_active,
        vibes=[ProductVibeRead(vibe=vibe, weight=float(weight)) for vibe, weight in vibes],
    )


async def _box_read(
    session: AsyncSession, box: Box, *, hide_owner: bool = False
) -> BoxRead:
    rows = (
        await session.execute(
            select(BoxItem, Product)
            .join(Product, Product.id == BoxItem.product_id)
            .where(BoxItem.box_id == box.id)
            .order_by(BoxItem.created_at, BoxItem.id)
        )
    ).all()
    items = [
        BoxItemRead(
            qty=item.qty,
            added_by=None if hide_owner else item.added_by,
            product=await _product_read(session, product),
        )
        for item, product in rows
    ]
    return BoxRead(
        id=box.id,
        owner_id=None if hide_owner else box.owner_id,
        name=box.name,
        status=box.status,
        space=box.space,
        budget_tier=box.budget_tier,
        vibe=box.vibe,
        total_paise=box.total_paise,
        vibe_score=box.vibe_score,
        share_slug=box.share_slug,
        items=items,
        created_at=box.created_at,
        updated_at=box.updated_at,
    )


async def _owned_box(
    session: AsyncSession,
    box_id: UUID,
    user: AuthenticatedUser | None,
    guest_token: str | None,
    *,
    allow_collaborator: bool = False,
) -> Box:
    box = await session.get(Box, box_id)
    if box is None:
        raise _not_found("Box")
    authorized = False
    if box.owner_id is not None and user is not None and user.id == box.owner_id:
        authorized = True
    elif (
        box.owner_id is None
        and guest_token is not None
        and box.guest_token is not None
        and hmac.compare_digest(guest_token, box.guest_token)
    ):
        authorized = True
    elif allow_collaborator:
        collab_filters = [BoxCollaborator.box_id == box.id]
        if user is not None:
            collab_filters.append(BoxCollaborator.user_id == user.id)
        elif guest_token:
            collab_filters.append(BoxCollaborator.guest_token == guest_token)
        else:
            collab_filters = []
        if collab_filters:
            collab = await session.scalar(
                select(BoxCollaborator.id).where(*collab_filters)
            )
            authorized = collab is not None
    if not authorized:
        raise _not_found("Box")
    return box


async def _recalculate_box(session: AsyncSession, box: Box) -> None:
    rows = (
        await session.execute(
            select(BoxItem, Product)
            .join(Product, Product.id == BoxItem.product_id)
            .where(BoxItem.box_id == box.id)
        )
    ).all()
    total_paise = sum(product.price_paise * item.qty for item, product in rows)
    product_ids = [product.id for _, product in rows]
    weights_by_product: dict[UUID, float] = {}
    if product_ids:
        norm_vibe = _normalize_vibe(box.vibe)
        weight_rows = (
            await session.execute(
                select(ProductVibe.product_id, ProductVibe.weight).where(
                    ProductVibe.product_id.in_(product_ids),
                    or_(ProductVibe.vibe == box.vibe, ProductVibe.vibe == norm_vibe),
                )
            )
        ).all()
        weights_by_product = {
            product_id: float(weight) for product_id, weight in weight_rows
        }

    box.total_paise = total_paise
    box.vibe_score = calculate_vibe_score(
        weights=[weights_by_product.get(product.id, 0.0) for _, product in rows],
        categories=[product.category for _, product in rows],
        total_paise=total_paise,
        budget_paise=box.budget_tier * 100,
    )


@router.get("/vibes", response_model=list[VibeRead], tags=["catalogue"])
async def list_vibes(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[VibeRead]:
    cache = get_cache()
    cached = await cache.get_json(VIBES_CACHE_KEY)
    if isinstance(cached, list):
        return [VibeRead.model_validate(item) for item in cached]

    vibes = (
        await session.scalars(
            select(Vibe).where(Vibe.is_active.is_(True)).order_by(Vibe.name)
        )
    ).all()
    result = [VibeRead.model_validate(vibe) for vibe in vibes]
    await cache.set_json(
        VIBES_CACHE_KEY,
        [item.model_dump(mode="json") for item in result],
        ttl_seconds=300,
    )
    return result


@router.get("/products", response_model=ProductPage, tags=["catalogue"])
async def list_products(
    session: Annotated[AsyncSession, Depends(get_session)],
    category: str | None = None,
    vibe: str | None = None,
    min_price: Annotated[int | None, Query(ge=0)] = None,
    max_price: Annotated[int | None, Query(ge=0)] = None,
    min_price_paise: Annotated[int | None, Query(ge=0)] = None,
    max_price_paise: Annotated[int | None, Query(ge=0)] = None,
    in_stock: bool | None = None,
    search: Annotated[str | None, Query(max_length=120)] = None,
    sort: str = "name",
    page: Annotated[int | None, Query(ge=1)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProductPage:
    effective_min = min_price_paise if min_price_paise is not None else min_price
    effective_max = max_price_paise if max_price_paise is not None else max_price
    if (
        effective_min is not None
        and effective_max is not None
        and effective_min > effective_max
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_PRICE_RANGE",
                "message": "Minimum price cannot exceed maximum price",
            },
        )

    effective_offset = (page - 1) * limit if page is not None else offset
    effective_page = page if page is not None else (effective_offset // limit) + 1

    cache_params = {
        "category": category,
        "vibe": vibe,
        "min": effective_min,
        "max": effective_max,
        "in_stock": in_stock,
        "search": search,
        "sort": sort,
        "limit": limit,
        "offset": effective_offset,
    }
    cache = get_cache()
    if cache.enabled:
        version = await cache.get_catalog_version()
        cache_key = make_products_cache_key(version, cache_params)
        cached = await cache.get_json(cache_key)
        if isinstance(cached, dict):
            return ProductPage.model_validate(cached)
    else:
        cache_key = ""

    filters = [Product.is_active.is_(True), Product.deleted_at.is_(None)]
    if category is not None and category.lower() != "all":
        norm_cat = _normalize_category(category)
        filters.append(func.lower(Product.category) == norm_cat)
    if effective_min is not None:
        filters.append(Product.price_paise >= effective_min)
    if effective_max is not None:
        filters.append(Product.price_paise <= effective_max)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
                Product.sku.ilike(pattern),
            )
        )
    if in_stock is not None:
        active_reserved = (
            select(func.coalesce(func.sum(StockReservation.qty), 0))
            .where(
                StockReservation.product_id == Product.id,
                StockReservation.released_at.is_(None),
                StockReservation.expires_at > func.now(),
            )
            .correlate(Product)
            .scalar_subquery()
        )
        available_stock = Product.stock - active_reserved
        filters.append(available_stock > 0 if in_stock else available_stock <= 0)
    if vibe is not None and vibe.lower() != "all":
        norm_vibe = _normalize_vibe(vibe)
        filters.append(
            select(ProductVibe.product_id)
            .where(
                ProductVibe.product_id == Product.id,
                or_(ProductVibe.vibe == vibe, ProductVibe.vibe == norm_vibe),
                ProductVibe.weight >= 0.7,
            )
            .exists()
        )

    order_clauses = {
        "popular": (Product.is_popular.desc(), Product.name, Product.id),
        "price_asc": (Product.price_paise.asc(), Product.name, Product.id),
        "price-asc": (Product.price_paise.asc(), Product.name, Product.id),
        "price_desc": (Product.price_paise.desc(), Product.name, Product.id),
        "price-desc": (Product.price_paise.desc(), Product.name, Product.id),
        "name": (Product.name.asc(), Product.id),
    }.get(sort, (Product.name.asc(), Product.id))

    total = await session.scalar(select(func.count()).select_from(Product).where(*filters))
    products = (
        await session.scalars(
            select(Product)
            .where(*filters)
            .order_by(*order_clauses)
            .limit(limit)
            .offset(effective_offset)
        )
    ).all()
    page_result = ProductPage(
        items=[await _product_read(session, product) for product in products],
        total=total or 0,
        limit=limit,
        offset=effective_offset,
        page=effective_page,
    )
    if cache.enabled and cache_key:
        await cache.set_json(cache_key, page_result.model_dump(mode="json"), ttl_seconds=60)
    return page_result


@router.get("/products/{product_id}", response_model=ProductRead, tags=["catalogue"])
async def get_product(
    product_id: UUID, session: Annotated[AsyncSession, Depends(get_session)]
) -> ProductRead:
    product = await session.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.deleted_at.is_(None),
        )
    )
    if product is None:
        raise _not_found("Product")
    return await _product_read(session, product)


@router.post(
    "/boxes",
    response_model=BoxCreated,
    status_code=status.HTTP_201_CREATED,
    tags=["boxes"],
)
async def create_box(
    payload: BoxCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
) -> BoxCreated:
    guest_token = generate_signed_guest_token() if user is None else None
    box = Box(
        owner_id=user.id if user is not None else None,
        guest_token=guest_token,
        name=payload.name or f"{payload.vibe.title()} {payload.space.title()} Box",
        status="draft",
        space=payload.space,
        budget_tier=payload.budget_tier,
        vibe=payload.vibe,
        total_paise=0,
        vibe_score=0,
    )
    session.add(box)
    await session.flush()

    if payload.auto_populate:
        starter_products, _ = await select_recommended_products(
            session,
            vibe=_normalize_vibe(payload.vibe),
            budget_tier_inr=payload.budget_tier,
            space=payload.space,
        )
        actor = str(user.id) if user is not None else "starter"
        for product in starter_products:
            session.add(
                BoxItem(box_id=box.id, product_id=product.id, qty=1, added_by=actor)
            )
        await session.flush()
        await _recalculate_box(session, box)

    await session.commit()
    await session.refresh(box)
    result = await _box_read(session, box)
    return BoxCreated(**result.model_dump(), guest_token=guest_token)


@router.get("/boxes/mine", response_model=list[BoxRead], tags=["boxes"])
async def list_my_boxes(
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> list[BoxRead]:
    boxes = (
        await session.scalars(
            select(Box)
            .where(Box.owner_id == user.id)
            .order_by(Box.updated_at.desc())
        )
    ).all()
    return [await _box_read(session, box) for box in boxes]


@router.get("/boxes/{box_id}", response_model=BoxRead, tags=["boxes"])
async def get_box(
    box_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    return await _box_read(session, box)


@router.patch("/boxes/{box_id}", response_model=BoxRead, tags=["boxes"])
async def update_box(
    box_id: UUID,
    payload: BoxPatch,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(box, field, value)
    await _recalculate_box(session, box)
    await session.commit()
    await session.refresh(box)
    return await _box_read(session, box)


@router.delete("/boxes/{box_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["boxes"])
async def delete_box(
    box_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> None:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=False)
    await session.delete(box)
    await session.commit()


@router.put("/boxes/{box_id}/items", response_model=BoxRead, tags=["boxes"])
async def replace_box_items(
    box_id: UUID,
    payload: BoxItemsReplace,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    product_ids = [item.product_id for item in payload.items]
    products = (
        await session.scalars(
            select(Product).where(
                Product.id.in_(product_ids) if product_ids else Product.id.is_(None),
                Product.is_active.is_(True),
                Product.deleted_at.is_(None),
            )
        )
    ).all()
    products_by_id = {product.id: product for product in products}
    if len(products_by_id) != len(product_ids):
        raise _not_found("Active product")

    actor = str(user.id) if user is not None else (x_guest_token[:16] if x_guest_token else None)
    await session.execute(delete(BoxItem).where(BoxItem.box_id == box.id))
    for item in payload.items:
        session.add(
            BoxItem(box_id=box.id, product_id=item.product_id, qty=item.qty, added_by=actor)
        )
    await session.flush()
    await _recalculate_box(session, box)
    await session.commit()
    await session.refresh(box)
    return await _box_read(session, box)


@router.post("/boxes/{box_id}/items/{product_id}", response_model=BoxRead, tags=["boxes"])
async def add_box_item(
    box_id: UUID,
    product_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    payload: BoxItemAddInput | None = None,
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    product = await session.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.is_active.is_(True),
            Product.deleted_at.is_(None),
        )
    )
    if product is None:
        raise _not_found("Active product")

    qty = payload.qty if payload else 1
    existing = await session.scalar(
        select(BoxItem).where(BoxItem.box_id == box.id, BoxItem.product_id == product_id)
    )
    actor = str(user.id) if user is not None else (x_guest_token[:16] if x_guest_token else None)
    if existing is not None:
        existing.qty = min(99, existing.qty + qty)
    else:
        session.add(
            BoxItem(box_id=box.id, product_id=product_id, qty=qty, added_by=actor)
        )
    await session.flush()
    await _recalculate_box(session, box)
    await session.commit()
    await session.refresh(box)
    return await _box_read(session, box)


@router.delete("/boxes/{box_id}/items/{product_id}", response_model=BoxRead, tags=["boxes"])
async def remove_box_item(
    box_id: UUID,
    product_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    await session.execute(
        delete(BoxItem).where(BoxItem.box_id == box.id, BoxItem.product_id == product_id)
    )
    await session.flush()
    await _recalculate_box(session, box)
    await session.commit()
    await session.refresh(box)
    return await _box_read(session, box)


@router.post("/boxes/{box_id}/recompute", response_model=BoxRecomputeRead, tags=["boxes"])
async def recompute_box(
    box_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRecomputeRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    await _recalculate_box(session, box)
    await session.commit()
    await session.refresh(box)

    budget_paise = box.budget_tier * 100
    over_paise = max(0, box.total_paise - budget_paise)
    if box.total_paise > budget_paise:
        budget_status = "over_budget"
    elif box.total_paise == budget_paise:
        budget_status = "on_budget"
    else:
        budget_status = "under_budget"

    rows = (
        await session.execute(
            select(BoxItem, Product)
            .join(Product, Product.id == BoxItem.product_id)
            .where(BoxItem.box_id == box.id)
        )
    ).all()
    warnings: list[str] = []
    if len(rows) < 4:
        warnings.append("Add at least 4 items to earn the completeness bonus (+10 vibe score).")
    if over_paise > 0:
        warnings.append(f"Box exceeds your ₹{box.budget_tier} tier by ₹{over_paise // 100}.")
    for item, product in rows:
        avail = await get_available_stock(session, product.id)
        if avail < item.qty:
            warnings.append(f"{product.name} has only {avail} unit(s) available.")

    return BoxRecomputeRead(
        box_id=box.id,
        total_paise=box.total_paise,
        budget_tier_paise=budget_paise,
        vibe_score=box.vibe_score,
        budget_status=budget_status,
        over_budget_paise=over_paise,
        warnings=warnings,
    )


@router.post("/boxes/{box_id}/share", response_model=BoxRead, tags=["boxes"])
async def share_box(
    box_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    user: Annotated[AuthenticatedUser | None, Depends(get_optional_user)],
    x_guest_token: Annotated[str | None, Header()] = None,
) -> BoxRead:
    box = await _owned_box(session, box_id, user, x_guest_token, allow_collaborator=True)
    if box.share_slug is None:
        box.share_slug = secrets.token_urlsafe(12)
        await session.commit()
        await session.refresh(box)
    return await _box_read(session, box)


@router.get("/shared/{slug}", response_model=BoxRead, tags=["boxes"])
async def get_shared_box(
    slug: str, session: Annotated[AsyncSession, Depends(get_session)]
) -> BoxRead:
    box = await session.scalar(select(Box).where(Box.share_slug == slug))
    if box is None:
        raise _not_found("Shared box")
    return await _box_read(session, box, hide_owner=True)
