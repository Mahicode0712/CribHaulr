import re
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.models.product import Product, ProductVibe
from backend.models.stock_reservation import StockReservation


@dataclass(frozen=True)
class ParsedRecommendationQuery:
    vibe: str | None = None
    space: str | None = None
    max_budget_paise: int | None = None
    keywords: tuple[str, ...] = ()


class QueryParserInterface(Protocol):
    async def parse(self, query: str) -> ParsedRecommendationQuery: ...


class DeterministicKeywordParser:
    """Zero-network deterministic parser for natural-language dorm queries."""

    VIBE_KEYWORDS = {
        "cozy": ("cozy", "warm", "fairy", "chai", "soft"),
        "dark-academia": ("dark", "academia", "vintage", "library", "brass", "study"),
        "minimalist": ("minimal", "minimalist", "clean", "sleek", "simple"),
        "kawaii": ("kawaii", "cute", "pastel", "pink", "plush", "cloud"),
        "neon-gamer": ("neon", "gamer", "gaming", "cyber", "rgb", "led"),
    }
    SPACE_KEYWORDS = {
        "desk": ("desk", "study table", "laptop"),
        "bed": ("bed", "pillow", "blanket", "sleep"),
        "room": ("room", "full room", "hostel", "wall"),
    }

    async def parse(self, query: str) -> ParsedRecommendationQuery:
        lower = query.lower()
        detected_vibe: str | None = None
        for vibe_id, kws in self.VIBE_KEYWORDS.items():
            if any(kw in lower for kw in kws):
                detected_vibe = vibe_id
                break

        detected_space: str | None = None
        for space_id, kws in self.SPACE_KEYWORDS.items():
            if any(kw in lower for kw in kws):
                detected_space = space_id
                break

        budget_match = re.search(r"(?:under|below|max|within|rs\.?|₹)\s*(\d{3,5})", lower)
        max_budget_paise = int(budget_match.group(1)) * 100 if budget_match else None

        words = tuple(
            w for w in re.findall(r"[a-z0-9]{3,}", lower)
            if w not in {"under", "below", "room", "hostel", "small", "for", "with"}
        )
        return ParsedRecommendationQuery(
            vibe=detected_vibe,
            space=detected_space,
            max_budget_paise=max_budget_paise,
            keywords=words[:5],
        )


def get_query_parser() -> QueryParserInterface:
    settings = get_settings()
    if settings.enable_llm_recommend and settings.llm_api_key:
        # Hook for future LLM parser; deterministic fallback guarantees availability.
        return DeterministicKeywordParser()
    return DeterministicKeywordParser()


async def select_recommended_products(
    session: AsyncSession,
    *,
    vibe: str,
    budget_tier_inr: int,
    space: str = "desk",
    query_text: str | None = None,
    target_count: int = 5,
) -> tuple[list[Product], ParsedRecommendationQuery | None]:
    parsed: ParsedRecommendationQuery | None = None
    effective_vibe = vibe
    budget_paise = budget_tier_inr * 100

    if query_text and query_text.strip():
        parsed = await get_query_parser().parse(query_text)
        if parsed.vibe:
            effective_vibe = parsed.vibe
        if parsed.max_budget_paise:
            budget_paise = min(budget_paise, parsed.max_budget_paise)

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

    rows = (
        await session.execute(
            select(Product, ProductVibe.weight)
            .outerjoin(
                ProductVibe,
                (ProductVibe.product_id == Product.id)
                & (or_(ProductVibe.vibe == effective_vibe, ProductVibe.vibe == vibe)),
            )
            .where(
                Product.is_active.is_(True),
                Product.deleted_at.is_(None),
                (Product.stock - active_reserved) > 0,
            )
        )
    ).all()

    if not rows:
        return [], parsed

    # Score deterministically: vibe weight + keyword boost + affordability
    scored: list[tuple[float, Product]] = []
    keywords = parsed.keywords if parsed else ()
    for product, raw_weight in rows:
        weight = float(raw_weight) if raw_weight is not None else 0.4
        haystack = f"{product.name} {product.description or ''}".lower()
        kw_bonus = 0.15 if any(kw in haystack for kw in keywords) else 0.0
        space_bonus = 0.05 if space in (product.space_anchors or {}) else 0.0
        # Slight preference for items that leave room for 4-5 items within budget
        ideal_item_price = max(budget_paise / target_count, 100)
        price_fit = max(0.0, 1.0 - abs(product.price_paise - ideal_item_price) / (budget_paise + 1))
        score = weight * 0.75 + price_fit * 0.2 + kw_bonus + space_bonus
        scored.append((score, product))

    scored.sort(key=lambda pair: (-pair[0], pair[1].price_paise, pair[1].name))

    selected: list[Product] = []
    seen_categories: set[str] = set()
    used_ids: set[UUID] = set()
    running_total = 0

    # Pass 1: maximize category diversity within budget
    for _, product in scored:
        if len(selected) >= target_count:
            break
        cat = product.category.lower()
        if cat in seen_categories:
            continue
        if running_total + product.price_paise <= budget_paise or len(selected) < 2:
            selected.append(product)
            seen_categories.add(cat)
            used_ids.add(product.id)
            running_total += product.price_paise

    # Pass 2: fill up to 4-5 items within budget
    for _, product in scored:
        if len(selected) >= target_count:
            break
        if product.id in used_ids:
            continue
        if running_total + product.price_paise <= budget_paise:
            selected.append(product)
            used_ids.add(product.id)
            running_total += product.price_paise

    # Pass 3: ensure at least 4 items if catalog has enough affordable/available items
    if len(selected) < min(4, len(scored)):
        by_cheapest = sorted(scored, key=lambda pair: (pair[1].price_paise, -pair[0]))
        for _, product in by_cheapest:
            if len(selected) >= min(4, len(scored)):
                break
            if product.id in used_ids:
                continue
            selected.append(product)
            used_ids.add(product.id)

    return selected, parsed
