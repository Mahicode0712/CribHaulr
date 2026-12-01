# CribHaulr API Reference

Base URL: `http://localhost:8000` (API prefix: `/api/v1`)
Interactive OpenAPI Docs: `GET /docs` and `GET /redoc`

## Conventions

- **Money**: All monetary values are integer **paise** (`100` paise = `₹1`). Never floats.
- **Auth**:
  - Authenticated endpoints accept `Authorization: Bearer <supabase_access_token>`.
  - Guest box/order endpoints accept `X-Guest-Token: <signed_guest_token>`.
  - Admin endpoints require a Supabase user whose `profiles.role` is one of `admin`, `staff`, `manager`, or `owner`.
- **Idempotency**: `POST /api/v1/orders` requires `Idempotency-Key: <unique-key>`.
- **Error Envelope**:
  ```json
  {
    "error": {
      "code": "VALIDATION_ERROR",
      "message": "Request validation failed",
      "details": []
    }
  }
  ```

---

## System

### `GET /health`
Response `200`:
```json
{ "status": "ok" }
```

### `GET /ready`
Verifies Postgres connectivity (`SELECT 1`). Response `200`:
```json
{ "status": "ready", "database": "ok" }
```

---

## Catalogue

### `GET /api/v1/vibes`
Lists active room vibes (cached in Upstash Redis).
Response `200`:
```json
[
  {
    "id": "cozy",
    "name": "Cozy / Dormcore",
    "tagline": "Warm lights, warmer room.",
    "description": "Soft light, warm chai, and a tiny reset after that 8 AM lecture.",
    "palette": { "bg": "#F9F4EA", "accent": "#B84E10" },
    "is_active": true
  }
]
```

### `GET /api/v1/products`
Query params: `category`, `vibe`, `min_price_paise`, `max_price_paise`, `in_stock`, `search`, `sort` (`popular` | `price_asc` | `price_desc` | `name`), `page`, `limit`, `offset`.
Response `200`:
```json
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "sku": "DEC-001",
      "name": "Warm String Lights",
      "category": "Decor",
      "price_paise": 29900,
      "mrp_paise": 35880,
      "gst_rate": 18,
      "stock": 25,
      "available_stock": 24,
      "images": ["/products/warm-string-lights.svg"],
      "tags": ["decor", "dorm"],
      "is_popular": true,
      "is_active": true,
      "vibes": [{ "vibe": "cozy", "weight": 0.95 }]
    }
  ],
  "total": 45,
  "limit": 20,
  "offset": 0,
  "page": 1
}
```

### `GET /api/v1/products/{product_id}`
Returns single active product `200` or `404`.

---

## Box Builder

### `POST /api/v1/boxes`
Creates a box (for authenticated user or guest) and auto-populates 4–5 starter items when `auto_populate: true`.
Request:
```json
{ "space": "desk", "budget_tier": 999, "vibe": "cozy", "auto_populate": true }
```
Response `201`:
```json
{
  "id": "a1b2c3d4-...",
  "space": "desk",
  "budget_tier": 999,
  "vibe": "cozy",
  "status": "draft",
  "total_paise": 94600,
  "vibe_score": 89,
  "share_slug": null,
  "guest_token": "raw.sig",
  "items": []
}
```

### `GET /api/v1/boxes/mine` *(Auth required)*
Lists boxes owned by the current user.

### `GET /api/v1/boxes/{box_id}` *(Owner, guest token, or collaborator)*
### `PATCH /api/v1/boxes/{box_id}`
Updates `name`, `space`, `budget_tier`, `vibe`, or `status` (`draft` | `saved` | `ordered`) and recomputes totals + vibe score.
### `DELETE /api/v1/boxes/{box_id}` *(Owner or guest token)*

### `PUT /api/v1/boxes/{box_id}/items`
Replaces all box items: `{ "items": [{ "product_id": "...", "qty": 1 }] }`.

### `POST /api/v1/boxes/{box_id}/items/{product_id}`
Adds/increments item: `{ "qty": 1 }`.

### `DELETE /api/v1/boxes/{box_id}/items/{product_id}`
Removes item from box.

### `POST /api/v1/boxes/{box_id}/recompute`
Returns server-verified `total_paise`, `vibe_score`, `budget_status` (`under_budget` | `on_budget` | `over_budget`), `over_budget_paise`, and `warnings`.

### `POST /api/v1/boxes/{box_id}/share`
Generates a short `share_slug`.

### `GET /api/v1/shared/{slug}`
Public read-only view of a shared box with private owner fields stripped.

---

## Recommendations

### `POST /api/v1/recommend`
Deterministic ranking by vibe weight, category diversity, and budget fit (optional feature-flagged LLM query parser).
Request:
```json
{
  "vibe": "cozy",
  "budget_tier": 1499,
  "space": "desk",
  "query": "cozy room under 1500 for a small hostel desk"
}
```
Response `200`:
```json
{
  "vibe": "cozy",
  "budget_tier": 1499,
  "space": "desk",
  "total_paise": 134500,
  "vibe_score": 92,
  "used_llm": false,
  "items": []
}
```

---

## Roommate Mode

- `POST /api/v1/boxes/{box_id}/invite` — Generates `invite_token` and `invite_path`.
- `POST /api/v1/boxes/join` — Request `{ "invite_token": "...", "display_name": "Roomie" }`; adds collaborator.
- `GET /api/v1/boxes/{box_id}/collaborators` — Lists box collaborators.
- `POST /api/v1/boxes/{box_id}/votes` — Upserts `{ "product_id": "...", "value": 1 | -1 }`.
- `GET /api/v1/boxes/{box_id}/votes` — Returns aggregated `{ product_id, upvotes, downvotes, net_score, total_votes }`.

---

## Seasonal Drops

- `GET /api/v1/drops` — Lists active and upcoming drops with `status` (`live` | `upcoming`) and `countdown_seconds`.
- `GET /api/v1/drops/{slug}` — Single drop with `drop_price_paise` and `drop_stock`.

---

## Checkout, Orders & Payments

### `GET /api/v1/shipping/check?pincode=110016&subtotal_paise=99900`
Response `200`:
```json
{
  "pincode": "110016",
  "serviceable": true,
  "cod_available": true,
  "estimated_days": 3,
  "zone": "metro-campus",
  "shipping_fee_paise": 0,
  "message": "Express campus delivery available (2-3 business days)."
}
```

### `POST /api/v1/checkout/quote`
Request:
```json
{
  "items": [{ "product_id": "...", "qty": 1 }],
  "coupon_code": "FRESHER100",
  "pincode": "110016",
  "payment_method": "upi"
}
```
Response `200`: `{ subtotal_paise, discount_paise, shipping_paise, cod_fee_paise, gst_paise, total_paise, coupon_code, free_shipping_applied, line_items }`.

### `POST /api/v1/orders` *(Requires `Idempotency-Key` header)*
Atomically reserves stock (15 min TTL), decrements `drop_stock` if from a drop, validates & increments coupon, snapshots items/address, and creates Razorpay order (for `upi`/`card`) or pending COD order.

### `GET /api/v1/orders/mine` *(Auth required)*
### `GET /api/v1/orders/{order_id}` *(Owner or `X-Guest-Token`)*

### `POST /api/v1/payments/verify`
Verifies Razorpay HMAC SHA256 signature, marks order `paid`, confirms stock decrement (`type='sale'`), triggers confirmation notification, and rewards pending referral.
Request:
```json
{
  "order_id": "...",
  "razorpay_order_id": "order_...",
  "razorpay_payment_id": "pay_...",
  "razorpay_signature": "hex_hmac"
}
```

### `POST /api/v1/payments/webhook/razorpay`
Verifies `X-Razorpay-Signature` against raw request body and idempotently handles `payment.captured`, `payment.failed`, and `refund.processed`.

---

## Account & Referrals *(Auth required)*

- `GET /api/v1/me` — Returns (and auto-creates) profile with unique `referral_code`.
- `PATCH /api/v1/me` — Updates `name`, `phone`, `college`.
- `GET /api/v1/me/addresses`, `POST /api/v1/me/addresses`, `PATCH /api/v1/me/addresses/{id}`, `DELETE /api/v1/me/addresses/{id}`
- `GET /api/v1/me/referral` — Referral summary and rewards.
- `POST /api/v1/referrals/apply` — `{ "code": "CRIB9A2F" }`.
- `POST /api/v1/auth/claim-guest-data` — `{ "guest_tokens": ["..."] }`; attaches guest boxes and orders to authenticated user.

---

## Admin *(Requires `admin` | `staff` | `manager` | `owner` role)*

Every write logs an immutable row in `admin_audit_logs` and invalidates Redis catalogue cache on catalogue updates.

- `GET /api/v1/admin/stats` — Today/total revenue, AOV, orders by status, top products, vibe distribution, share rate, alerts, recent orders.
- `GET /api/v1/admin/inventory`, `POST /api/v1/admin/inventory/{product_id}/adjustments`
- `GET /api/v1/admin/products`, `POST /api/v1/admin/products`, `PATCH /api/v1/admin/products/{id}`, `DELETE /api/v1/admin/products/{id}` (soft delete), `POST /api/v1/admin/products/{id}/image`, `POST /api/v1/admin/products/import` (CSV)
- `GET /api/v1/admin/orders`, `PATCH /api/v1/admin/orders/{id}/status`, `POST /api/v1/admin/orders/{id}/ship`, `POST /api/v1/admin/orders/{id}/refund`, `GET /api/v1/admin/orders/{id}/events`
- `GET /api/v1/admin/drops`, `POST /api/v1/admin/drops`, `PATCH /api/v1/admin/drops/{id}`, `DELETE /api/v1/admin/drops/{id}`
- `GET /api/v1/admin/coupons`, `POST /api/v1/admin/coupons`, `PATCH /api/v1/admin/coupons/{id}`, `DELETE /api/v1/admin/coupons/{id}`
- `GET /api/v1/admin/audit-logs`
- `GET /api/v1/admin/customers`
