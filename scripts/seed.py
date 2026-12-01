import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from backend.core.database import _session_factory
from backend.models.coupon import Coupon
from backend.models.drop import Drop, DropItem
from backend.models.product import Product, ProductVibe
from backend.models.vibe import Vibe
from backend.services.inventory import adjust_stock

VIBES = ("cozy", "dark-academia", "minimalist", "kawaii", "neon-gamer")

SEED_VIBES = (
    {
        "id": "cozy",
        "name": "Cozy / Dormcore",
        "tagline": "Warm lights, warmer room.",
        "description": "Soft light, warm chai, and a tiny reset after that 8 AM lecture.",
        "palette": {"bg": "#F9F4EA", "surface": "#FDFBF6", "accent": "#B84E10", "ink": "#3B2A20"},
    },
    {
        "id": "dark-academia",
        "name": "Dark Academia",
        "tagline": "Your desk deserves a library.",
        "description": "Leather notebooks, candlelight, and midnight study energy.",
        "palette": {"bg": "#1A1512", "surface": "#251E19", "accent": "#C59B5F", "ink": "#F2E9DC"},
    },
    {
        "id": "minimalist",
        "name": "Clean Minimalist",
        "tagline": "Less stuff. Better stuff.",
        "description": "A clear desk, useful essentials, and room to think.",
        "palette": {"bg": "#F6F6F4", "surface": "#FFFFFF", "accent": "#2E2E2C", "ink": "#181818"},
    },
    {
        "id": "kawaii",
        "name": "Kawaii Dream",
        "tagline": "A softer kind of play.",
        "description": "Cloud pillows, tiny stars, and cute desk energy for the long week.",
        "palette": {"bg": "#FFF4F7", "surface": "#FFFFFF", "accent": "#E66C95", "ink": "#3F2631"},
    },
    {
        "id": "neon-gamer",
        "name": "Neon Gamer / Cyber",
        "tagline": "Level up your cave.",
        "description": "Headphones on, cables managed, ranked queue ready.",
        "palette": {"bg": "#0C0F18", "surface": "#151A28", "accent": "#2EE6B8", "ink": "#F0F6FF"},
    },
)

# Prices are integer paise. Each product has one weight for every supported vibe.
PRODUCTS = (
    ("DEC-001", "Warm String Lights", "Decor", 29900, (0.95, 0.55, 0.72, 0.88, 0.78)),
    ("DEC-002", "Moon Phase Wall Tapestry", "Decor", 49900, (0.86, 0.94, 0.48, 0.78, 0.82)),
    ("DEC-003", "Mini Photo Clip Garland", "Decor", 24900, (0.92, 0.58, 0.76, 0.95, 0.74)),
    ("DEC-004", "Desk Plant in Ceramic Pot", "Decor", 34900, (0.88, 0.62, 0.94, 0.81, 0.62)),
    ("DEC-005", "Retro Art Print Set", "Decor", 39900, (0.72, 0.96, 0.68, 0.86, 0.90)),
    ("DEC-006", "Pastel Desk Calendar", "Decor", 19900, (0.80, 0.60, 0.88, 0.96, 0.82)),
    ("DSK-001", "Adjustable Study Lamp", "Desk", 79900, (0.88, 0.90, 0.94, 0.82, 0.96)),
    ("DSK-002", "Soft Touch Mouse Pad", "Desk", 29900, (0.86, 0.70, 0.90, 0.92, 0.96)),
    ("DSK-003", "A5 Study Planner", "Desk", 24900, (0.78, 0.92, 0.96, 0.88, 0.78)),
    ("DSK-004", "Desktop Cable Organizer", "Desk", 14900, (0.72, 0.70, 0.98, 0.74, 0.90)),
    ("DSK-005", "Cork Notice Board", "Desk", 59900, (0.90, 0.95, 0.76, 0.82, 0.72)),
    ("DSK-006", "Compact Laptop Stand", "Desk", 69900, (0.78, 0.75, 0.98, 0.80, 0.94)),
    ("COM-001", "Fleece Throw Blanket", "Comfort", 89900, (0.98, 0.86, 0.70, 0.96, 0.72)),
    ("COM-002", "Memory Foam Seat Cushion", "Comfort", 79900, (0.92, 0.74, 0.90, 0.94, 0.80)),
    ("COM-003", "Cotton Eye Mask", "Comfort", 19900, (0.94, 0.70, 0.86, 0.98, 0.78)),
    ("COM-004", "Plush Cloud Pillow", "Comfort", 59900, (0.98, 0.72, 0.82, 0.96, 0.74)),
    ("COM-005", "Reusable Hot Water Bottle", "Comfort", 39900, (0.96, 0.78, 0.78, 0.90, 0.70)),
    ("COM-006", "Foldable Laundry Hamper", "Comfort", 49900, (0.76, 0.72, 0.90, 0.82, 0.72)),
    ("UTL-001", "Insulated Steel Bottle", "Utility", 49900, (0.82, 0.78, 0.94, 0.88, 0.86)),
    ("UTL-002", "Multi-Port USB Charger", "Utility", 69900, (0.72, 0.72, 0.92, 0.82, 0.96)),
    ("UTL-003", "Compact First Aid Kit", "Utility", 39900, (0.76, 0.76, 0.90, 0.82, 0.78)),
    ("UTL-004", "Foldable Storage Cube", "Utility", 29900, (0.82, 0.78, 0.94, 0.90, 0.76)),
    ("UTL-005", "Microfiber Towel Set", "Utility", 34900, (0.86, 0.78, 0.94, 0.88, 0.76)),
    ("UTL-006", "Door Hook Organizer", "Utility", 19900, (0.80, 0.76, 0.92, 0.86, 0.78)),
    ("FUN-001", "Colorful Card Game", "Fun", 29900, (0.84, 0.76, 0.72, 0.96, 0.94)),
    ("FUN-002", "Mini Bluetooth Speaker", "Fun", 99900, (0.82, 0.78, 0.76, 0.90, 0.98)),
    ("FUN-003", "Snack-Time Bento Box", "Fun", 39900, (0.86, 0.66, 0.90, 0.96, 0.82)),
    ("FUN-004", "Pixel Art LED Sign", "Fun", 59900, (0.72, 0.74, 0.64, 0.88, 0.99)),
    ("FUN-005", "Pocket Journal and Pen Set", "Fun", 24900, (0.86, 0.96, 0.88, 0.92, 0.80)),
    ("FUN-006", "Mini Puzzle Cube", "Fun", 19900, (0.76, 0.82, 0.82, 0.90, 0.96)),
)

EXTRA_PRODUCTS = (
    ("DEC-007", "Antique Brass Arch Bookend", "Decor", 34900, (0.60, 0.98, 0.75, 0.45, 0.40)),
    ("DEC-008", "Cyber Neon Bolt LED Sign", "Decor", 49900, (0.45, 0.40, 0.50, 0.70, 0.99)),
    ("DEC-009", "Matte Terracotta Vase", "Decor", 27900, (0.92, 0.78, 0.92, 0.62, 0.45)),
    ("DEC-010", "Moon Phase Wooden Wall Shelf", "Decor", 37900, (0.76, 0.96, 0.68, 0.74, 0.58)),
    ("DEC-011", "LED Infinity Mirror Desk Panel", "Decor", 44900, (0.48, 0.42, 0.76, 0.68, 0.99)),
    ("DEC-012", "Woven Macrame Hanging Organizer", "Decor", 32900, (0.92, 0.64, 0.90, 0.78, 0.52)),
    ("DEC-013", "Kawaii Cloud Shaped Wall Clock", "Decor", 28900, (0.90, 0.58, 0.68, 0.99, 0.64)),
    ("DEC-014", "Ribbed Glass Bubble Vase", "Decor", 25900, (0.88, 0.72, 0.94, 0.70, 0.52)),
    ("DEC-015", "Enamel Constellation Desk Lamp", "Decor", 47900, (0.68, 0.96, 0.88, 0.58, 0.74)),
    ("DEC-016", "Pastel Photo Polaroid Stand Set", "Decor", 18900, (0.88, 0.56, 0.64, 0.98, 0.60)),
    ("DEC-017", "Cork Constellation Pin Map", "Decor", 34900, (0.72, 0.90, 0.92, 0.66, 0.84)),
    ("DSK-007", "Brass Fountain Pen Holder", "Desk", 29900, (0.72, 0.96, 0.85, 0.55, 0.50)),
    ("DSK-008", "RGB Headphone Stand", "Desk", 54900, (0.50, 0.42, 0.65, 0.72, 0.98)),
    ("DSK-009", "Mesh Under-Desk Tray", "Desk", 32900, (0.78, 0.74, 0.95, 0.70, 0.88)),
    ("COM-007", "Knitted Chenille Throw", "Comfort", 74900, (0.98, 0.84, 0.78, 0.88, 0.55)),
    ("COM-008", "Strawberry Milk Plush Cushion", "Comfort", 44900, (0.82, 0.45, 0.55, 0.99, 0.68)),
    ("COM-009", "Weighted Sleep Mask", "Comfort", 29900, (0.90, 0.76, 0.88, 0.92, 0.72)),
    ("UTL-007", "Braided 6-Slot Cable Dock", "Utility", 22900, (0.74, 0.68, 0.96, 0.74, 0.94)),
    ("UTL-008", "Magnetic Key & ID Tray", "Utility", 17900, (0.80, 0.82, 0.95, 0.78, 0.75)),
    ("UTL-009", "Electric Chai Kettle 0.8L", "Utility", 89900, (0.95, 0.86, 0.84, 0.82, 0.78)),
    ("FUN-007", "2 AM Ramen Ceramic Bowl", "Fun", 34900, (0.92, 0.72, 0.78, 0.95, 0.86)),
    ("FUN-008", "Holo Sticker Pack (30 pcs)", "Fun", 14900, (0.80, 0.68, 0.60, 0.96, 0.95)),
    ("FUN-009", "Vintage Wax Seal Kit", "Fun", 39900, (0.74, 0.98, 0.62, 0.78, 0.48)),
)

ALL_SEED_PRODUCTS = PRODUCTS + EXTRA_PRODUCTS

SEED_PRODUCT_PHOTOS = {
    "DEC-001": "dec-01",
    "DEC-002": "dec-04",
    "DEC-003": "dec-17",
    "DEC-004": "dec-06",
    "DEC-005": "dec-07",
    "DEC-006": "dec-17",
    "DEC-007": "dec-02",
    "DEC-008": "dec-03",
    "DEC-009": "dec-15",
    "DEC-010": "dec-11",
    "DEC-011": "dec-12",
    "DEC-012": "dec-13",
    "DEC-013": "dec-14",
    "DEC-014": "dec-15",
    "DEC-015": "dec-16",
    "DEC-016": "dec-17",
    "DEC-017": "dec-18",
    "DSK-001": "dsk-09",
    "DSK-002": "dsk-01",
    "DSK-003": "dsk-08",
    "DSK-004": "dsk-06",
    "DSK-005": "dec-18",
    "DSK-006": "dsk-03",
    "DSK-007": "dsk-04",
    "DSK-008": "dsk-05",
    "DSK-009": "dsk-06",
    "COM-001": "com-01",
    "COM-002": "com-03",
    "COM-003": "com-04",
    "COM-004": "com-02",
    "COM-005": "com-07",
    "COM-006": "utl-04",
    "COM-007": "com-01",
    "COM-008": "com-02",
    "COM-009": "com-04",
    "UTL-001": "utl-02",
    "UTL-002": "utl-06",
    "UTL-003": "backend-utl-003",
    "UTL-004": "utl-04",
    "UTL-005": "backend-utl-005",
    "UTL-006": "utl-03",
    "UTL-007": "utl-06",
    "UTL-008": "utl-07",
    "UTL-009": "backend-utl-009",
    "FUN-001": "fun-08",
    "FUN-002": "dec-03",
    "FUN-003": "fun-02",
    "FUN-004": "dec-03",
    "FUN-005": "dsk-08",
    "FUN-006": "fun-08",
    "FUN-007": "fun-02",
    "FUN-008": "fun-01",
    "FUN-009": "fun-06",
}

SEED_COUPONS = (
    {
        "code": "FRESHER100",
        "type": "flat",
        "value": 10000,
        "min_order_paise": 49900,
        "max_discount_paise": 10000,
        "usage_limit": 500,
    },
    {
        "code": "HOSTEL100",
        "type": "flat",
        "value": 10000,
        "min_order_paise": 49900,
        "max_discount_paise": 10000,
        "usage_limit": 500,
    },
    {
        "code": "CRIBVIP",
        "type": "flat",
        "value": 20000,
        "min_order_paise": 99900,
        "max_discount_paise": 20000,
        "usage_limit": 200,
    },
    {
        "code": "WELCOME10",
        "type": "percent",
        "value": 10,
        "min_order_paise": 39900,
        "max_discount_paise": 15000,
        "usage_limit": 1000,
    },
)


def _default_anchors(category: str) -> dict[str, dict[str, float]]:
    if category.lower() == "decor":
        return {"desk": {"x": 50, "y": 18, "scale": 1.0, "zIndex": 3}, "bed": {"x": 45, "y": 14, "scale": 1.1, "zIndex": 3}, "room": {"x": 50, "y": 12, "scale": 1.2, "zIndex": 3}}
    if category.lower() == "desk":
        return {"desk": {"x": 42, "y": 55, "scale": 1.0, "zIndex": 5}, "bed": {"x": 70, "y": 62, "scale": 0.9, "zIndex": 4}, "room": {"x": 65, "y": 54, "scale": 0.9, "zIndex": 4}}
    return {"desk": {"x": 68, "y": 60, "scale": 0.9, "zIndex": 4}, "bed": {"x": 36, "y": 68, "scale": 1.0, "zIndex": 4}, "room": {"x": 38, "y": 65, "scale": 1.0, "zIndex": 4}}


async def seed() -> None:
    async with _session_factory()() as session:
        # 1. Seed Vibes
        for vibe_data in SEED_VIBES:
            existing_vibe = await session.get(Vibe, vibe_data["id"])
            if existing_vibe is None:
                session.add(Vibe(**vibe_data, is_active=True))
            else:
                existing_vibe.name = vibe_data["name"]
                existing_vibe.tagline = vibe_data["tagline"]
                existing_vibe.description = vibe_data["description"]
                existing_vibe.palette = vibe_data["palette"]
                existing_vibe.is_active = True

        # 2. Seed Products + ProductVibes
        products_by_sku: dict[str, Product] = {}
        for idx, (sku, name, category, price_paise, weights) in enumerate(ALL_SEED_PRODUCTS):
            slug = name.lower().replace(" ", "-").replace("(", "").replace(")", "")
            tags = [category.lower(), "dorm", "hostel", sku.split("-")[0].lower()]
            gst_rate = 12 if category.lower() in {"comfort", "fun"} else 18
            product = await session.scalar(select(Product).where(Product.sku == sku))
            if product is None:
                product = Product(
                    sku=sku,
                    name=name,
                    description=f"{name} curated for Indian hostel rooms and late-night campus setups.",
                    category=category,
                    price_paise=price_paise,
                    mrp_paise=int(price_paise * 1.2),
                    cost_paise=price_paise // 2,
                    gst_rate=gst_rate,
                    low_stock_threshold=5,
                    images=[f"/products/photos/{SEED_PRODUCT_PHOTOS[sku]}.jpg"],
                    sprite_url=f"/products/{slug}.svg",
                    space_anchors=_default_anchors(category),
                    tags=tags,
                    is_popular=(idx % 3 == 0),
                    is_active=True,
                )
                session.add(product)
                await session.flush()
                await adjust_stock(
                    session,
                    product.id,
                    25,
                    "correction",
                    "Initial seed stock",
                )
            else:
                product.name = name
                product.description = product.description or f"{name} curated for Indian hostel rooms."
                product.category = category
                product.images = [f"/products/photos/{SEED_PRODUCT_PHOTOS[sku]}.jpg"]
                product.price_paise = price_paise
                product.mrp_paise = int(price_paise * 1.2)
                product.cost_paise = price_paise // 2
                product.gst_rate = gst_rate
                product.tags = tags
                product.is_popular = idx % 3 == 0
                product.is_active = True
                product.deleted_at = None

            products_by_sku[sku] = product

            for vibe, weight in zip(VIBES, weights, strict=True):
                product_vibe = await session.scalar(
                    select(ProductVibe).where(
                        ProductVibe.product_id == product.id,
                        ProductVibe.vibe == vibe,
                    )
                )
                if product_vibe is None:
                    session.add(
                        ProductVibe(
                            product_id=product.id,
                            vibe=vibe,
                            weight=weight,
                        )
                    )
                else:
                    product_vibe.weight = weight

        # 3. Seed Seasonal Drops
        now = datetime.now(UTC)
        drop_defs = (
            {
                "slug": "freshers-survival-haul",
                "title": "Freshers' Survival Haul",
                "subtitle": "Semester 1 Orientation Drop",
                "badge": "High demand",
                "description": "Everything you need to survive 8 AM lectures, mess food, and roommate drama.",
                "vibe_id": "cozy",
                "bundle_price_paise": 99900,
                "banner_image": "/drops/freshers.svg",
                "starts_at": now - timedelta(hours=6),
                "ends_at": now + timedelta(hours=48),
                "skus": ["DEC-001", "DSK-003", "COM-004", "UTL-001", "FUN-003"],
            },
            {
                "slug": "exam-night-all-nighter",
                "title": "Exam Night All-Nighter",
                "subtitle": "Midnight Study Drop",
                "badge": "Limited run",
                "description": "High caffeine, zero-distraction setups for nocturnal syllabus rushing.",
                "vibe_id": "neon-gamer",
                "bundle_price_paise": 199900,
                "banner_image": "/drops/exam.svg",
                "starts_at": now - timedelta(hours=12),
                "ends_at": now + timedelta(hours=96),
                "skus": ["DEC-008", "DSK-001", "DSK-006", "UTL-009", "FUN-004"],
            },
            {
                "slug": "hostel-winter-warmth",
                "title": "Hostel Winter Warmth",
                "subtitle": "North India Campus Drop",
                "badge": "Coming soon",
                "description": "Thermal flasks, knitted chenille blankets, and hot water comfort for chilly hostels.",
                "vibe_id": "cozy",
                "bundle_price_paise": 199900,
                "banner_image": "/drops/winter.svg",
                "starts_at": now + timedelta(days=2),
                "ends_at": now + timedelta(days=9),
                "skus": ["COM-001", "COM-005", "COM-007", "UTL-001", "FUN-007"],
            },
        )
        for drop_def in drop_defs:
            drop = await session.scalar(select(Drop).where(Drop.slug == drop_def["slug"]))
            if drop is None:
                drop = Drop(
                    slug=drop_def["slug"],
                    title=drop_def["title"],
                    subtitle=drop_def["subtitle"],
                    badge=drop_def["badge"],
                    description=drop_def["description"],
                    vibe_id=drop_def["vibe_id"],
                    bundle_price_paise=drop_def["bundle_price_paise"],
                    banner_image=drop_def["banner_image"],
                    starts_at=drop_def["starts_at"],
                    ends_at=drop_def["ends_at"],
                    is_active=True,
                )
                session.add(drop)
                await session.flush()

            for sku in drop_def["skus"]:
                prod = products_by_sku.get(sku)
                if prod is None:
                    continue
                exists = await session.scalar(
                    select(DropItem).where(
                        DropItem.drop_id == drop.id,
                        DropItem.product_id == prod.id,
                    )
                )
                if exists is None:
                    session.add(
                        DropItem(
                            drop_id=drop.id,
                            product_id=prod.id,
                            drop_price_paise=max(9900, int(prod.price_paise * 0.85)),
                            drop_stock=15,
                        )
                    )

        # 4. Seed Coupons
        for c_data in SEED_COUPONS:
            coupon = await session.scalar(select(Coupon).where(Coupon.code == c_data["code"]))
            if coupon is None:
                session.add(
                    Coupon(
                        code=c_data["code"],
                        type=c_data["type"],
                        value=c_data["value"],
                        min_order_paise=c_data["min_order_paise"],
                        max_discount_paise=c_data["max_discount_paise"],
                        usage_limit=c_data["usage_limit"],
                        starts_at=now - timedelta(days=1),
                        expires_at=now + timedelta(days=90),
                        is_active=True,
                    )
                )

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed())
