"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { Check, Plus, Search, SlidersHorizontal, X } from "lucide-react";
import { api, type ProductFilterParams } from "@/lib/api";
import type { Product, ProductCategory } from "@/types";
import { VIBE_LIST, VIBES, type VibeId } from "@/data/vibes";
import { useHaulStore } from "@/lib/store";
import { useTheme } from "@/context/ThemeContext";
import { formatINR } from "@/lib/utils";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { Modal } from "@/components/ui/Modal";
import { ProductImage } from "@/components/ui/ProductImage";

const CATEGORIES: Array<{ id: ProductCategory | "all"; label: string }> = [
  { id: "all", label: "All" },
  { id: "decor", label: "Decor" },
  { id: "desk", label: "Desk" },
  { id: "comfort", label: "Comfort" },
  { id: "utility", label: "Utility" },
  { id: "fun", label: "Fun" },
];

export default function CatalogPage() {
  const { currentVibe, setVibe } = useTheme();
  const haul = useHaulStore();
  const [category, setCategory] = useState<ProductCategory | "all">("all");
  const [vibe, setSelectedVibe] = useState<VibeId | "all">(currentVibe);
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<ProductFilterParams["sortBy"]>("popular");
  const [maxPrice, setMaxPrice] = useState<number | undefined>();
  const [visibleCount, setVisibleCount] = useState(12);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [quickView, setQuickView] = useState<Product | null>(null);
  const [filtersOpen, setFiltersOpen] = useState(false);

  useEffect(() => {
    let active = true;
    api.products
      .list({ category, vibe, search, sortBy, maxPrice })
      .then((data) => {
        if (active) {
          setProducts(data);
          setError(null);
          setLoading(false);
        }
      })
      .catch((cause) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : "Could not load products");
          setLoading(false);
        }
      });
    return () => { active = false; };
  }, [category, vibe, search, sortBy, maxPrice]);

  const visibleProducts = useMemo(() => products.slice(0, visibleCount), [products, visibleCount]);
  const activeFilters = [
    category !== "all" ? CATEGORIES.find((item) => item.id === category)?.label : null,
    vibe !== "all" ? VIBES[vibe].name : null,
    maxPrice ? `Under ${formatINR(maxPrice)}` : null,
  ].filter(Boolean) as string[];

  const clearFilters = () => {
    setLoading(true);
    setVisibleCount(12);
    setCategory("all");
    setSelectedVibe("all");
    setMaxPrice(undefined);
  };

  return (
    <div className="mx-auto w-full max-w-[1536px] px-4 pb-32 pt-8 sm:px-6 lg:px-8">
      <header className="mb-8 flex flex-col gap-5 border-b border-[var(--hairline)] pb-8 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-muted">CribHaulr Shop</p>
          <h1 className="font-display text-[clamp(2.25rem,5vw,4rem)] leading-[1.02]">Everything for the room.</h1>
        </div>
        <ButtonLink href="/builder" variant="primary" className="shrink-0">Build your box</ButtonLink>
      </header>

      <div className="sticky top-16 z-30 -mx-4 mb-6 border-y border-[var(--hairline)] bg-[color-mix(in_srgb,var(--bg)_92%,transparent)] px-4 py-3 backdrop-blur-xl sm:-mx-6 sm:px-6 lg:-mx-8 lg:px-8">
        <div className="flex gap-2 overflow-x-auto">
          {CATEGORIES.map((item) => (
            <button
              key={item.id}
              type="button"
              aria-pressed={category === item.id}
              onClick={() => { setLoading(true); setVisibleCount(12); setCategory(item.id); }}
              className={`relative min-h-11 shrink-0 rounded-full px-4 text-sm font-semibold transition-colors ${
                category === item.id ? "bg-primary text-on-primary" : "text-muted hover:bg-surface hover:text-ink"
              }`}
            >
              {item.label}
              {category === item.id && (
                <motion.span layoutId="category-underline" className="absolute inset-x-4 -bottom-3 h-px bg-primary" />
              )}
            </button>
          ))}
        </div>
      </div>

      <div className="mb-5 grid gap-3 md:grid-cols-[1fr_auto_auto_auto]">
        <label className="relative">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input
            value={search}
            onChange={(event) => { setLoading(true); setVisibleCount(12); setSearch(event.target.value); }}
            placeholder="Search the room"
            aria-label="Search products"
            className="h-11 w-full rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface pl-10 pr-4 text-sm outline-none focus:ring-3 focus:ring-[var(--ring)]"
          />
        </label>
        <select
          value={vibe}
          onChange={(event) => {
            const next = event.target.value as VibeId | "all";
            setLoading(true);
            setVisibleCount(12);
            setSelectedVibe(next);
            if (next !== "all") setVibe(next);
          }}
          aria-label="Filter by vibe"
          className="h-11 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3 text-sm"
        >
          <option value="all">All vibes</option>
          {VIBE_LIST.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
        </select>
        <select
          value={maxPrice ?? ""}
          onChange={(event) => { setLoading(true); setVisibleCount(12); setMaxPrice(event.target.value ? Number(event.target.value) : undefined); }}
          aria-label="Maximum price"
          className="h-11 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3 text-sm"
        >
          <option value="">Any price</option>
          <option value="199">Up to ₹199</option>
          <option value="299">Up to ₹299</option>
          <option value="399">Up to ₹399</option>
          <option value="499">Up to ₹499</option>
        </select>
        <div className="flex gap-2">
          <select
            value={sortBy}
            onChange={(event) => { setLoading(true); setVisibleCount(12); setSortBy(event.target.value as ProductFilterParams["sortBy"]); }}
            aria-label="Sort products"
            className="h-11 flex-1 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3 text-sm"
          >
            <option value="popular">Popular</option>
            <option value="price-asc">Price low</option>
            <option value="price-desc">Price high</option>
            <option value="name">Name</option>
          </select>
          <Button variant="secondary" size="icon" onClick={() => setFiltersOpen(true)} aria-label="More filters">
            <SlidersHorizontal className="h-4 w-4" />
          </Button>
        </div>
      </div>

      {activeFilters.length > 0 && (
        <div className="mb-6 flex flex-wrap items-center gap-2">
          {activeFilters.map((filter) => (
            <Badge key={filter} className="gap-2">
              {filter}
              <X className="h-3 w-3" />
            </Badge>
          ))}
          <button type="button" onClick={clearFilters} className="min-h-11 px-2 text-xs text-muted underline underline-offset-4">
            Clear
          </button>
        </div>
      )}

      {loading ? (
        <div className="grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-3 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, index) => (
            <div key={index} className="aspect-[4/5] animate-pulse rounded-[var(--radius-lg)] bg-[color-mix(in_srgb,var(--ink)_7%,var(--surface))]" />
          ))}
        </div>
      ) : error ? (
        <div role="alert" className="mx-auto max-w-md rounded-[var(--radius-xl)] border border-[var(--hairline)] p-8 text-center">
          <h2 className="font-display text-xl">The catalogue hit a snag</h2>
          <p className="mt-2 text-sm text-muted">{error}</p>
          <Button className="mt-5" onClick={() => setVisibleCount(12)}>Try again</Button>
        </div>
      ) : visibleProducts.length === 0 ? (
        <div className="mx-auto max-w-md rounded-[var(--radius-xl)] border border-[var(--hairline)] p-8 text-center">
          <h2 className="font-display text-xl">No close matches</h2>
          <p className="mt-2 text-sm text-muted">Clear the filters or try a broader search.</p>
          <Button className="mt-5" variant="secondary" onClick={clearFilters}>Reset filters</Button>
        </div>
      ) : (
        <>
          <motion.div layout className="grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-3 xl:grid-cols-4">
            <AnimatePresence mode="popLayout">
              {visibleProducts.map((product, index) => (
                <ProductCard
                  key={product.id}
                  product={product}
                  imageLoading={index === 0 ? "eager" : "lazy"}
                  isInBox={haul.isInBox(product.id)}
                  onQuickView={() => setQuickView(product)}
                  onToggle={() => haul.isInBox(product.id) ? haul.removeItem(product.id) : haul.addItem(product)}
                />
              ))}
            </AnimatePresence>
          </motion.div>
          {visibleCount < products.length && (
            <div className="mt-10 flex justify-center">
              <Button variant="secondary" onClick={() => setVisibleCount((count) => count + 12)}>
                Load more · {products.length - visibleCount} remaining
              </Button>
            </div>
          )}
        </>
      )}

      {haul.items.length > 0 && (
        <motion.aside initial={{ y: 24, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="fixed bottom-4 left-1/2 z-40 flex w-[calc(100%-2rem)] max-w-xl -translate-x-1/2 items-center gap-3 rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface/95 p-2 shadow-[var(--shadow-lg)] backdrop-blur-xl">
          <div className="min-w-0 flex-1 px-2">
            <p className="text-sm font-semibold">{haul.items.length} in your box</p>
            <p className="text-xs text-muted tabular-nums">{formatINR(haul.getTotalPrice())} · Score {haul.getVibeScore().score}</p>
          </div>
          <ButtonLink href="/builder" variant="secondary" size="sm">Edit</ButtonLink>
          <ButtonLink href="/checkout" size="sm">Checkout</ButtonLink>
        </motion.aside>
      )}

      <Modal isOpen={filtersOpen} onClose={() => setFiltersOpen(false)} title="Filters" description="Refine the catalogue">
        <div className="grid gap-5">
          <label className="grid gap-2 text-sm">
            Maximum price
            <select
              value={maxPrice ?? ""}
              onChange={(event) => setMaxPrice(event.target.value ? Number(event.target.value) : undefined)}
              className="h-11 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3"
            >
              <option value="">Any price</option>
              <option value="199">Up to ₹199</option>
              <option value="299">Up to ₹299</option>
              <option value="399">Up to ₹399</option>
              <option value="499">Up to ₹499</option>
            </select>
          </label>
          <label className="grid gap-2 text-sm">
            Sort
            <select
              value={sortBy}
              onChange={(event) => setSortBy(event.target.value as ProductFilterParams["sortBy"])}
              className="h-11 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3"
            >
              <option value="popular">Popular</option>
              <option value="price-asc">Price low</option>
              <option value="price-desc">Price high</option>
              <option value="name">Name</option>
            </select>
          </label>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={clearFilters}>Reset</Button>
            <Button onClick={() => setFiltersOpen(false)}>Show items</Button>
          </div>
        </div>
      </Modal>

      <Modal isOpen={!!quickView} onClose={() => setQuickView(null)} title={quickView?.name}>
        {quickView && (
          <div className="grid gap-5 sm:grid-cols-[220px_1fr]">
            <div className="aspect-[4/5] overflow-hidden rounded-[var(--radius-lg)]">
              <ProductImage category={quickView.category} name={quickView.name} image={quickView.image} sprite={quickView.sprite} />
            </div>
            <div>
              <p className="text-sm leading-7 text-muted">{quickView.description}</p>
              <p className="mt-4 text-2xl font-semibold tabular-nums">{formatINR(quickView.price)}</p>
              <div className="mt-4 flex flex-wrap gap-2">
                {quickView.vibes.map((item) => <Badge key={item}>{VIBES[item].name}</Badge>)}
              </div>
              <div className="mt-6 flex gap-2">
                <Button
                  className="flex-1"
                  variant={haul.isInBox(quickView.id) ? "secondary" : "primary"}
                  onClick={() => {
                    if (haul.isInBox(quickView.id)) {
                      haul.removeItem(quickView.id);
                    } else {
                      haul.addItem(quickView);
                    }
                    setQuickView(null);
                  }}
                >
                  {haul.isInBox(quickView.id) ? "Remove" : "Add to box"}
                </Button>
                <ButtonLink href={`/catalog/${quickView.id}`} variant="outline">Details</ButtonLink>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}

function ProductCard({
  product,
  imageLoading,
  isInBox,
  onQuickView,
  onToggle,
}: {
  product: Product;
  imageLoading: "eager" | "lazy";
  isInBox: boolean;
  onQuickView: () => void;
  onToggle: () => void;
}) {
  return (
    <motion.article
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.98 }}
      transition={{ duration: 0.22 }}
      className="group min-w-0"
    >
      <button type="button" onClick={onQuickView} className="relative block aspect-[4/5] w-full overflow-hidden rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-surface text-left">
        <ProductImage category={product.category} name={product.name} image={product.image} loading={imageLoading} sprite={product.sprite} />
        {product.stock <= 15 && (
          <span className="absolute left-3 top-3 rounded-full border border-[var(--hairline)] bg-surface/90 px-2.5 py-1 text-[11px] font-semibold shadow-[var(--shadow-sm)]">
            {product.stock} left
          </span>
        )}
        <span className="absolute bottom-3 left-3 right-3 translate-y-2 opacity-0 transition-all duration-200 group-hover:translate-y-0 group-hover:opacity-100">
          <span className="flex h-11 items-center justify-center rounded-[var(--radius-md)] bg-surface text-sm font-semibold shadow-[var(--shadow-md)]">
            Quick view
          </span>
        </span>
      </button>
      <div className="pt-3">
        <div className="mb-1.5 flex items-center justify-between gap-2">
          <span className="truncate text-xs text-muted">{VIBES[product.vibes[0]].name}</span>
          <span className="shrink-0 text-sm font-semibold tabular-nums">{formatINR(product.price)}</span>
        </div>
        <Link href={`/catalog/${product.id}`} className="block text-sm font-semibold leading-5 hover:underline">
          {product.name}
        </Link>
        <Button
          size="sm"
          variant={isInBox ? "secondary" : "outline"}
          className="mt-3 w-full"
          onClick={onToggle}
        >
          {isInBox ? <><Check className="mr-2 h-4 w-4" />In box</> : <><Plus className="mr-2 h-4 w-4" />Quick add</>}
        </Button>
      </div>
    </motion.article>
  );
}
