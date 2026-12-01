import Link from "next/link";
import { ArrowLeft, Check } from "lucide-react";
import { api } from "@/lib/api";
import { PRODUCTS } from "@/data/products";
import { VIBE_LIST, VIBES } from "@/data/vibes";
import { formatINR } from "@/lib/utils";
import { ProductImage } from "@/components/ui/ProductImage";

export function generateStaticParams() {
  return PRODUCTS.map((product) => ({ id: product.id }));
}

export default async function ProductDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const product = await api.products.getById(id);

  if (!product) {
    return (
      <div className="mx-auto max-w-md px-5 py-20 text-center">
        <h1 className="font-display text-3xl">Item unavailable</h1>
        <Link href="/catalog" className="mt-5 inline-block text-sm underline">Back to shop</Link>
      </div>
    );
  }

  return (
    <div className="mx-auto w-full max-w-[1536px] px-4 py-8 sm:px-6 lg:px-8">
      <Link href="/catalog" className="mb-6 inline-flex min-h-11 items-center gap-2 text-sm text-muted hover:text-ink">
        <ArrowLeft className="h-4 w-4" />
        Back to shop
      </Link>
      <div className="grid gap-8 lg:grid-cols-[1.25fr_0.75fr]">
        <div className="grid gap-3 sm:grid-cols-[80px_1fr]">
          <div className="order-2 flex gap-2 sm:order-1 sm:flex-col">
            {[0, 1, 2].map((item) => (
              <div key={item} className="aspect-square w-20 shrink-0 overflow-hidden rounded-[var(--radius-md)] border border-[var(--hairline)]">
                <ProductImage category={product.category} name={product.name} image={product.image} />
              </div>
            ))}
          </div>
          <div className="order-1 aspect-[4/5] overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] sm:order-2">
            <ProductImage category={product.category} name={product.name} image={product.image} loading="eager" className="h-full w-full" />
          </div>
        </div>

        <aside className="lg:sticky lg:top-24 lg:self-start">
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-muted">{product.category}</p>
          <h1 className="mt-2 font-display text-[clamp(2.25rem,5vw,4rem)] leading-[1.02]">{product.name}</h1>
          <p className="mt-5 text-2xl font-semibold tabular-nums">{formatINR(product.price)}</p>
          <div className="mt-3 flex items-center gap-2 text-sm text-muted">
            <Check className="h-4 w-4 text-primary" />
            {product.stock > 15 ? "In stock" : `${product.stock} left`}
          </div>
          <p className="mt-6 text-base leading-7 text-muted">{product.description}</p>

          <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-1">
            <Link
              href="/builder"
              className="flex h-12 items-center justify-center rounded-[var(--radius-md)] bg-primary px-5 text-sm font-semibold text-on-primary shadow-[var(--shadow-sm)]"
            >
              Add to my box
            </Link>
            <Link
              href="/checkout"
              className="flex h-12 items-center justify-center rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-5 text-sm font-semibold"
            >
              Buy now
            </Link>
          </div>

          <div className="mt-9 border-t border-[var(--hairline)] pt-7">
            <h2 className="mb-5 text-sm font-semibold">Vibe fit</h2>
            <div className="grid gap-3">
              {VIBE_LIST.map((vibe) => {
                const fits = product.vibes.includes(vibe.id);
                const percent = fits ? 60 + product.vibeWeight * 7 : 18;
                return (
                  <div key={vibe.id} className="grid grid-cols-[120px_1fr_32px] items-center gap-3 text-xs">
                    <span className="text-muted">{VIBES[vibe.id].name}</span>
                    <div className="h-1.5 overflow-hidden rounded-full bg-[var(--hairline)]">
                      <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
                    </div>
                    <span className="tabular-nums text-right">{percent}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </aside>
      </div>

      <section className="mt-16 border-t border-[var(--hairline)] pt-8">
        <h2 className="font-display text-[var(--type-section)]">Pairs well with</h2>
        <div className="mt-6 flex gap-4 overflow-x-auto pb-4">
          {PRODUCTS.filter((item) => item.id !== product.id && item.category !== product.category).slice(0, 5).map((item) => (
            <Link key={item.id} href={`/catalog/${item.id}`} className="w-52 shrink-0">
              <div className="aspect-[4/5] overflow-hidden rounded-[var(--radius-lg)] border border-[var(--hairline)]">
                <ProductImage category={item.category} name={item.name} image={item.image} />
              </div>
              <p className="mt-3 text-sm font-semibold">{item.name}</p>
              <p className="mt-1 text-xs text-muted tabular-nums">{formatINR(item.price)}</p>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
