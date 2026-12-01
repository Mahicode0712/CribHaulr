import type { Product, ProductCategory, SpaceType, BudgetTier, Box } from "../types";
import type {
  AddressCreate,
  AddressPatch,
  AddressRead,
  AdminCouponCreate,
  AdminCouponPatch,
  AdminCouponRead,
  AdminCustomerRead,
  AdminDropCreate,
  AdminInventoryPage,
  AdminOrderPage,
  AdminOrderSummary,
  AdminProductCreate,
  AdminProductPatch,
  AdminStatsRead,
  AdminAuditLogRead,
  CheckoutQuoteRead,
  CheckoutQuoteRequest,
  DropRead,
  OrderCreateRequest,
  OrderRead,
  PaymentVerifyRequest,
  ProductRead,
  ProfilePatch,
  ProfileRead,
  ReferralSummaryRead,
  ShippingCheckRead,
  StockAdjustmentInput,
  StockAdjustmentResult,
  VibeRead,
} from "../types/api.generated";
import { PRODUCTS } from "../data/products";
import { VIBES, VIBE_LIST, type VibeId, type VibeInfo } from "../data/vibes";
import { generateStarterBox } from "./starterBox";
import { recordGuestToken, supabaseAuth } from "./supabase";

export interface ProductFilterParams {
  category?: ProductCategory | "all";
  vibe?: VibeId | "all";
  search?: string;
  maxPrice?: number;
  sortBy?: "popular" | "price-asc" | "price-desc" | "name";
}

export interface SeasonalDrop {
  id: string;
  slug?: string;
  title: string;
  subtitle: string;
  badge: string;
  tagline: string;
  price: 999 | 1999;
  itemCount: number;
  countdownTarget: string;
  vibe: VibeId;
  featuredItems: Product[];
  bannerImage: string;
  status: "live" | "dropping-soon" | "sold-out";
}

const API_BASE = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS === "true";

function normalizeCategory(cat: string): ProductCategory {
  const lower = cat.toLowerCase();
  if (lower === "decor" || lower === "desk" || lower === "comfort" || lower === "utility" || lower === "fun") {
    return lower;
  }
  if (lower === "desk_study") return "desk";
  if (lower === "fun_extras") return "fun";
  return "decor";
}

function mapBackendProduct(p: ProductRead): Product {
  const vibes = p.vibes ?? [];
  const matchedVibes = vibes
    .filter((v) => v.weight >= 0.7)
    .map((v) => v.vibe as VibeId);
  const topWeight = vibes.reduce((acc, v) => Math.max(acc, v.weight), 0.8);
  const category = normalizeCategory(p.category);
  const fallbackImage = PRODUCTS.find((product) => product.category === category)?.image
    || "/products/photos/dec-01.jpg";
  const backendImage =
    typeof p.images[0] === "string"
      ? p.images[0]
      : p.sprite_url;
  const primaryImage = backendImage && !backendImage.endsWith(".svg")
    ? backendImage
    : fallbackImage;

  return {
    id: p.id,
    name: p.name,
    category,
    price: Math.round(p.price_paise / 100),
    vibes: matchedVibes.length ? matchedVibes : ["cozy"],
    vibeWeight: Math.max(1, Math.min(5, Math.round(topWeight * 5))),
    image: primaryImage,
    sprite: p.sprite_url || primaryImage,
    spaceAnchors: (p.space_anchors as Product["spaceAnchors"]) || {},
    stock: p.available_stock ?? p.stock,
    tags: p.tags || [],
    description: p.description || "",
    isPopular: p.is_popular,
  };
}

async function apiRequest<T>(
  path: string,
  options: RequestInit & { guestToken?: string | null; skipAuth?: boolean } = {}
): Promise<T> {
  const { guestToken, skipAuth, headers: extraHeaders, ...init } = options;
  const headers: Record<string, string> = {
    ...(init.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(extraHeaders as Record<string, string> | undefined),
  };

  if (!skipAuth) {
    const token = await supabaseAuth.getValidAccessToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }
  if (guestToken) {
    headers["X-Guest-Token"] = guestToken;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const message =
      data?.error?.message ||
      data?.detail?.message ||
      data?.detail ||
      `Request failed (${res.status})`;
    const err = new Error(typeof message === "string" ? message : "API request failed") as Error & {
      status?: number;
      code?: string;
    };
    err.status = res.status;
    err.code = data?.error?.code;
    throw err;
  }

  return data as T;
}

const simulateDelay = async (ms: number = 40): Promise<void> => {
  if (process.env.NODE_ENV === "test") return;
  return new Promise((resolve) => setTimeout(resolve, ms));
};

export const api = {
  products: {
    async list(params: ProductFilterParams = {}): Promise<Product[]> {
      if (USE_MOCKS) {
        await simulateDelay();
        return filterMockProducts(params);
      }
      try {
        const query = new URLSearchParams({ limit: "100" });
        if (params.category && params.category !== "all") query.set("category", params.category);
        if (params.vibe && params.vibe !== "all") query.set("vibe", params.vibe);
        if (params.search?.trim()) query.set("search", params.search.trim());
        if (params.maxPrice !== undefined) query.set("max_price_paise", String(params.maxPrice * 100));
        if (params.sortBy) query.set("sort", params.sortBy);
        const page = await apiRequest<{ items: ProductRead[] }>(`/products?${query.toString()}`, {
          skipAuth: true,
        });
        return page.items.map(mapBackendProduct);
      } catch {
        return filterMockProducts(params);
      }
    },

    async getById(id: string): Promise<Product | null> {
      if (USE_MOCKS) {
        await simulateDelay();
        return PRODUCTS.find((p) => p.id === id) || null;
      }
      try {
        const prod = await apiRequest<ProductRead>(`/products/${id}`, { skipAuth: true });
        return mapBackendProduct(prod);
      } catch {
        return PRODUCTS.find((p) => p.id === id) || null;
      }
    },

    async getByVibe(vibeId: VibeId): Promise<Product[]> {
      return this.list({ vibe: vibeId });
    },

    async getByCategory(category: ProductCategory): Promise<Product[]> {
      return this.list({ category });
    },
  },

  vibes: {
    async list(): Promise<VibeInfo[]> {
      if (USE_MOCKS) {
        await simulateDelay();
        return VIBE_LIST;
      }
      try {
        const rows = await apiRequest<VibeRead[]>("/vibes", { skipAuth: true });
        if (!rows.length) return VIBE_LIST;
        return rows.map((row) => {
          const fallback = VIBES[row.id as VibeId];
          return fallback
            ? { ...fallback, name: row.name, tagline: row.tagline || fallback.tagline, description: row.description || fallback.description }
            : {
                id: row.id as VibeId,
                name: row.name,
                tagline: row.tagline || "",
                headline: row.tagline || row.name,
                stickerLabel: row.name.toUpperCase(),
                emoji: "",
                description: row.description || "",
                iconNames: ["lightbulb", "coffee", "flame"],
                boxTint: "var(--accent)",
                moodKeywords: [],
              };
        });
      } catch {
        return VIBE_LIST;
      }
    },

    async getById(id: VibeId): Promise<VibeInfo | null> {
      const list = await this.list();
      return list.find((v) => v.id === id) || VIBES[id] || null;
    },
  },

  starterBox: {
    async generate(
      space: SpaceType,
      budgetTier: BudgetTier,
      vibe: VibeId
    ): Promise<Product[]> {
      if (USE_MOCKS) {
        await simulateDelay(60);
        return generateStarterBox(PRODUCTS, space, budgetTier, vibe);
      }
      try {
        const res = await apiRequest<{ items: ProductRead[] }>("/recommend", {
          method: "POST",
          body: JSON.stringify({ space, budget_tier: budgetTier, vibe }),
        });
        if (res.items?.length) {
          return res.items.map(mapBackendProduct);
        }
      } catch {
        // fallback to deterministic frontend generator when backend unavailable
      }
      return generateStarterBox(PRODUCTS, space, budgetTier, vibe);
    },
  },

  boxes: {
    async save(box: Box): Promise<{ id: string; success: boolean; guestToken?: string }> {
      if (!USE_MOCKS) {
        try {
          const created = await apiRequest<{ id: string; guest_token?: string | null }>("/boxes", {
            method: "POST",
            body: JSON.stringify({
              space: box.space,
              budget_tier: box.budgetTier,
              vibe: box.vibe,
              auto_populate: false,
            }),
          });
          if (created.guest_token) {
            recordGuestToken(created.guest_token);
          }
          const validUuidItems = box.items.filter((i) =>
            /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(i.id)
          );
          if (validUuidItems.length) {
            await apiRequest(`/boxes/${created.id}/items`, {
              method: "PUT",
              guestToken: created.guest_token,
              body: JSON.stringify({
                items: validUuidItems.map((i) => ({ product_id: i.id, qty: 1 })),
              }),
            });
          }
          return { id: created.id, success: true, guestToken: created.guest_token || undefined };
        } catch {
          // fallback to localStorage
        }
      }
      try {
        localStorage.setItem(`cribhaulr-box-${box.id}`, JSON.stringify(box));
      } catch {
        // ignore
      }
      return { id: box.id, success: true };
    },

    async getById(id: string): Promise<Box | null> {
      try {
        const data = localStorage.getItem(`cribhaulr-box-${id}`);
        if (data) return JSON.parse(data);
      } catch {
        // ignore
      }
      return null;
    },

    async listMine() {
      return apiRequest<Array<{ id: string; name: string | null; space: string; budget_tier: number; vibe: string; total_paise: number; vibe_score: number; share_slug: string | null; status: string; created_at: string }>>("/boxes/mine");
    },
  },

  drops: {
    async list(): Promise<SeasonalDrop[]> {
      if (!USE_MOCKS) {
        try {
          const rows = await apiRequest<DropRead[]>("/drops", { skipAuth: true });
          if (rows.length) {
            return rows.map((d) => ({
              id: d.id,
              slug: d.slug,
              title: d.title,
              subtitle: d.subtitle || "Limited Seasonal Drop",
              badge: d.badge || (d.status === "live" ? "Live now" : "Coming soon"),
              tagline: d.description || "",
              price: (d.bundle_price_paise && d.bundle_price_paise <= 99900 ? 999 : 1999) as 999 | 1999,
              itemCount: d.items.length,
              countdownTarget: d.status === "upcoming" ? d.starts_at : d.ends_at,
              vibe: (d.vibe_id as VibeId) || "cozy",
              featuredItems: d.items.map((di) => mapBackendProduct(di.product)),
              bannerImage: d.banner_image || "/drops/freshers.svg",
              status: d.status === "live" ? "live" : d.status === "upcoming" ? "dropping-soon" : "sold-out",
            }));
          }
        } catch {
          // fall back to mock drops
        }
      }
      return getMockDrops();
    },
  },

  account: {
    getMe(): Promise<ProfileRead> {
      return apiRequest<ProfileRead>("/me");
    },
    updateMe(payload: ProfilePatch): Promise<ProfileRead> {
      return apiRequest<ProfileRead>("/me", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    },
    listAddresses(): Promise<AddressRead[]> {
      return apiRequest<AddressRead[]>("/me/addresses");
    },
    createAddress(payload: AddressCreate): Promise<AddressRead> {
      return apiRequest<AddressRead>("/me/addresses", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    updateAddress(id: string, payload: AddressPatch): Promise<AddressRead> {
      return apiRequest<AddressRead>(`/me/addresses/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    },
    deleteAddress(id: string): Promise<void> {
      return apiRequest<void>(`/me/addresses/${id}`, { method: "DELETE" });
    },
    getReferral(): Promise<ReferralSummaryRead> {
      return apiRequest<ReferralSummaryRead>("/me/referral");
    },
    applyReferral(code: string): Promise<ReferralSummaryRead> {
      return apiRequest<ReferralSummaryRead>("/referrals/apply", {
        method: "POST",
        body: JSON.stringify({ code }),
      });
    },
    claimGuestData(guestTokens: string[]): Promise<{ claimed_boxes: number; claimed_orders: number }> {
      return apiRequest("/auth/claim-guest-data", {
        method: "POST",
        body: JSON.stringify({ guest_tokens: guestTokens }),
      });
    },
  },

  checkout: {
    checkShipping(pincode: string, subtotalPaise = 0): Promise<ShippingCheckRead> {
      return apiRequest<ShippingCheckRead>(
        `/shipping/check?pincode=${encodeURIComponent(pincode)}&subtotal_paise=${subtotalPaise}`,
        { skipAuth: true }
      );
    },
    quote(payload: CheckoutQuoteRequest): Promise<CheckoutQuoteRead> {
      return apiRequest<CheckoutQuoteRead>("/checkout/quote", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    createOrder(payload: OrderCreateRequest, idempotencyKey: string): Promise<OrderRead> {
      return apiRequest<OrderRead>("/orders", {
        method: "POST",
        headers: { "Idempotency-Key": idempotencyKey },
        body: JSON.stringify(payload),
      });
    },
    verifyPayment(payload: PaymentVerifyRequest): Promise<OrderRead> {
      return apiRequest<OrderRead>("/payments/verify", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    listMyOrders(): Promise<OrderRead[]> {
      return apiRequest<OrderRead[]>("/orders/mine");
    },
  },

  admin: {
    getStats(): Promise<AdminStatsRead> {
      return apiRequest<AdminStatsRead>("/admin/stats");
    },
    listInventory(params: { search?: string; category?: string; limit?: number } = {}): Promise<AdminInventoryPage> {
      const q = new URLSearchParams({ limit: String(params.limit || 100) });
      if (params.search) q.set("search", params.search);
      if (params.category) q.set("category", params.category);
      return apiRequest<AdminInventoryPage>(`/admin/inventory?${q.toString()}`);
    },
    adjustInventory(productId: string, payload: StockAdjustmentInput): Promise<StockAdjustmentResult> {
      return apiRequest<StockAdjustmentResult>(`/admin/inventory/${productId}/adjustments`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    listProducts(search?: string): Promise<{ items: ProductRead[]; total: number }> {
      const q = new URLSearchParams({ limit: "100" });
      if (search) q.set("search", search);
      return apiRequest(`/admin/products?${q.toString()}`);
    },
    createProduct(payload: AdminProductCreate): Promise<ProductRead> {
      return apiRequest<ProductRead>("/admin/products", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    updateProduct(id: string, payload: AdminProductPatch): Promise<ProductRead> {
      return apiRequest<ProductRead>(`/admin/products/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    },
    deleteProduct(id: string): Promise<void> {
      return apiRequest<void>(`/admin/products/${id}`, { method: "DELETE" });
    },
    importProductsCsv(file: File): Promise<{ created: number; updated: number; errors: string[] }> {
      const form = new FormData();
      form.append("file", file);
      return apiRequest("/admin/products/import", { method: "POST", body: form });
    },
    listOrders(params: { status?: string; search?: string; limit?: number } = {}): Promise<AdminOrderPage> {
      const q = new URLSearchParams({ limit: String(params.limit || 50) });
      if (params.status && params.status !== "all") q.set("status", params.status);
      if (params.search) q.set("search", params.search);
      return apiRequest<AdminOrderPage>(`/admin/orders?${q.toString()}`);
    },
    updateOrderStatus(orderId: string, status: string, note?: string): Promise<AdminOrderSummary> {
      return apiRequest<AdminOrderSummary>(`/admin/orders/${orderId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status, note }),
      });
    },
    shipOrder(orderId: string, trackingId: string, courier: string): Promise<AdminOrderSummary> {
      return apiRequest<AdminOrderSummary>(`/admin/orders/${orderId}/ship`, {
        method: "POST",
        body: JSON.stringify({ tracking_id: trackingId, courier }),
      });
    },
    refundOrder(orderId: string, reason: string, restock = true): Promise<AdminOrderSummary> {
      return apiRequest<AdminOrderSummary>(`/admin/orders/${orderId}/refund`, {
        method: "POST",
        body: JSON.stringify({ reason, restock }),
      });
    },
    listDrops(): Promise<DropRead[]> {
      return apiRequest<DropRead[]>("/admin/drops");
    },
    createDrop(payload: AdminDropCreate): Promise<DropRead> {
      return apiRequest<DropRead>("/admin/drops", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    updateDrop(id: string, payload: Record<string, unknown>): Promise<DropRead> {
      return apiRequest<DropRead>(`/admin/drops/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    },
    listCoupons(): Promise<AdminCouponRead[]> {
      return apiRequest<AdminCouponRead[]>("/admin/coupons");
    },
    createCoupon(payload: AdminCouponCreate): Promise<AdminCouponRead> {
      return apiRequest<AdminCouponRead>("/admin/coupons", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
    updateCoupon(id: string, payload: AdminCouponPatch): Promise<AdminCouponRead> {
      return apiRequest<AdminCouponRead>(`/admin/coupons/${id}`, {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
    },
    deleteCoupon(id: string): Promise<void> {
      return apiRequest<void>(`/admin/coupons/${id}`, { method: "DELETE" });
    },
    listAuditLogs(): Promise<AdminAuditLogRead[]> {
      return apiRequest<AdminAuditLogRead[]>("/admin/audit-logs");
    },
    listCustomers(): Promise<AdminCustomerRead[]> {
      return apiRequest<AdminCustomerRead[]>("/admin/customers");
    },
  },
};

function filterMockProducts(params: ProductFilterParams): Product[] {
  let results = [...PRODUCTS];
  if (params.category && params.category !== "all") {
    results = results.filter((p) => p.category === params.category);
  }
  if (params.vibe && params.vibe !== "all") {
    const targetVibe = params.vibe;
    results = results.filter((p) => p.vibes.includes(targetVibe));
  }
  if (params.search && params.search.trim() !== "") {
    const query = params.search.toLowerCase().trim();
    results = results.filter(
      (p) =>
        p.name.toLowerCase().includes(query) ||
        p.description.toLowerCase().includes(query) ||
        p.tags.some((tag) => tag.toLowerCase().includes(query))
    );
  }
  if (params.maxPrice !== undefined) {
    results = results.filter((p) => p.price <= params.maxPrice!);
  }
  if (params.sortBy) {
    switch (params.sortBy) {
      case "popular":
        results.sort((a, b) => (b.isPopular ? 1 : 0) - (a.isPopular ? 1 : 0));
        break;
      case "price-asc":
        results.sort((a, b) => a.price - b.price);
        break;
      case "price-desc":
        results.sort((a, b) => b.price - a.price);
        break;
      case "name":
        results.sort((a, b) => a.name.localeCompare(b.name));
        break;
    }
  }
  return results;
}

function getMockDrops(): SeasonalDrop[] {
  return [
    {
      id: "drop-freshers",
      slug: "freshers-survival-haul",
      title: "Freshers' Survival Haul",
      subtitle: "Semester 1 Orientation Drop",
      badge: "High demand",
      tagline: "Everything you need to survive 8 AM lectures, mess food, and roommate drama.",
      price: 999,
      itemCount: 5,
      countdownTarget: new Date(Date.now() + 1000 * 60 * 60 * 48).toISOString(),
      vibe: "cozy",
      bannerImage: "/drops/freshers.svg",
      status: "live",
      featuredItems: PRODUCTS.filter((product) =>
        ["dec-01", "dsk-09", "com-07", "utl-03", "fun-02"].includes(product.id)
      ),
    },
    {
      id: "drop-exam",
      slug: "exam-night-all-nighter",
      title: "Exam Night All-Nighter",
      subtitle: "Midnight Study Drop",
      badge: "Limited run",
      tagline: "High caffeine, zero-distraction blue light setups for nocturnal syllabus rushing.",
      price: 1999,
      itemCount: 6,
      countdownTarget: new Date(Date.now() + 1000 * 60 * 60 * 96).toISOString(),
      vibe: "neon-gamer",
      bannerImage: "/drops/exam.svg",
      status: "live",
      featuredItems: PRODUCTS.filter((product) =>
        ["dec-03", "dec-09", "dsk-03", "dsk-05", "dsk-06", "fun-05"].includes(product.id)
      ),
    },
    {
      id: "drop-winter",
      slug: "hostel-winter-warmth",
      title: "Hostel Winter Warmth",
      subtitle: "North India Campus Drop",
      badge: "Coming soon",
      tagline: "Thermal flasks, knitted chenille blankets, and spicy tea heaters for chilly hostels.",
      price: 1999,
      itemCount: 5,
      countdownTarget: new Date(Date.now() + 1000 * 60 * 60 * 168).toISOString(),
      vibe: "cozy",
      bannerImage: "/drops/winter.svg",
      status: "dropping-soon",
      featuredItems: PRODUCTS.filter((p) => p.category === "comfort").slice(0, 5),
    },
  ];
}
