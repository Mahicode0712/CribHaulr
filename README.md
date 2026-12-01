# CribHaulr (Dorm Box Lab)

> Production full-stack platform for CribHaulr — a Gen Z build-your-own dorm & hostel box e-commerce store for Indian students. Pick a space, budget tier (₹499 / ₹999 / ₹1999), and vibe, customize starter items, collaborate with roommates, export a 9:16 story card, and pay via UPI / Razorpay or COD.

---

## Architecture

- **Frontend**: Next.js 16 (App Router, TypeScript, Tailwind CSS v4, Framer Motion, Zustand)
- **Product photography**: Locally bundled Unsplash photos; photographer and source credits are in [credits.json](public/products/photos/credits.json)
- **Backend**: Python 3.12+, FastAPI, Pydantic v2, async SQLAlchemy 2.0, Alembic
- **Database & Auth**: Supabase Postgres + Supabase Auth (JWT JWKS / HS256) + Supabase Storage
- **Caching & Rate Limiting**: Upstash Redis REST
- **Payments**: Razorpay (Orders API + HMAC SHA256 verify & webhook + COD)
- **API Docs**: Auto-generated OpenAPI (`/docs`) + [API.md](API.md)

### Folder Structure

```text
backend/
  api/          # FastAPI v1, checkout, account, drops/collab, admin routers & deps
  core/         # Config, DB session, JWT security, JSON logging, rate limit, middleware
  models/       # SQLAlchemy 2.0 models (profiles, products, boxes, drops, orders, etc.)
  schemas/      # Pydantic v2 request/response schemas
  services/     # Vibe score, inventory reservations, pricing, recommender, Razorpay, cache
migrations/     # Alembic migrations (0001 -> 0004)
scripts/        # seed.py, generate_openapi_types.py, supabase_rls.sql
tests/          # pytest + httpx async test suite
src/            # Next.js App Router storefront + authenticated /admin control room
```

---

## Quick Start (Local Development)

### 1. Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```

Required variables:
- `DATABASE_URL` — Supabase Postgres connection string (`postgresql+asyncpg://...`)
- `SUPABASE_URL`, `SUPABASE_JWT_SECRET` (or JWKS URL), `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`
- `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
- `NEXT_PUBLIC_API_URL` (`http://localhost:8000/api/v1`)
- `NEXT_PUBLIC_USE_MOCKS` (`false` to use live FastAPI backend, `true` for offline mock mode)
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `NEXT_PUBLIC_RAZORPAY_KEY_ID`
- `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` (optional locally; falls back cleanly)

### 2. Backend Setup (FastAPI + Alembic)
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run migrations against Supabase Postgres
alembic upgrade head

# Seed 5 vibes, 45 products, 3 seasonal drops, and sample coupons
python3 -m scripts.seed

# Start FastAPI server
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend Setup (Next.js)
```bash
npm install
npm run dev
```
Open [http://localhost:3000](http://localhost:3000).

### 4. User & Admin Authentication
- **Students**: Visit `/login` to sign up or sign in via Supabase Auth. Any guest boxes or orders created before signing in are automatically attached via `POST /api/v1/auth/claim-guest-data`. Manage addresses, orders, saved boxes, and referrals at `/account`.
- **Admins**: Promote a user in Supabase SQL Editor (`UPDATE profiles SET role = 'admin' WHERE id = '<user-uuid>';`) and sign in at `/admin/login`. Signed-in admins also see a direct **Admin** link in the main storefront Navbar, and a **Main Dashboard** link inside the Admin sidebar/header.
- Apply Row Level Security notes in `scripts/supabase_rls.sql` in the Supabase SQL Editor for defense in depth.

---

## Testing & Quality

```bash
# Backend tests (45 tests covering auth, RBAC, inventory concurrency, pricing, Razorpay, admin)
python3 -m pytest -v

# Backend linting
ruff check backend tests scripts

# Frontend tests, TypeScript check, ESLint, and production build
npm test
npx tsc --noEmit
npm run lint
npm run build

# Regenerate TypeScript API types from OpenAPI
python3 -m scripts.generate_openapi_types
```

---

## Docker & Deployment

### Local Docker Compose
```bash
docker compose up --build
```

### Deploying to Railway or Render
1. Create a Supabase project, copy the Transaction/Session Pooler `DATABASE_URL`, `SUPABASE_URL`, and keys.
2. Add Upstash Redis (`UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN`) and Razorpay Test Keys.
3. Deploy the backend using the root `Dockerfile` (automatically runs `alembic upgrade head && uvicorn backend.main:app`).
4. Set `CORS_ORIGINS` to your deployed Next.js origin (e.g. `https://cribhaulr.vercel.app`) and deploy `src/` to Vercel with `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_*`, and `NEXT_PUBLIC_RAZORPAY_KEY_ID`.

---

## License
MIT © 2026 CribHaulr Team
