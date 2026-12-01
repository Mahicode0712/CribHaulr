"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Bell, Check } from "lucide-react";
import { api, type SeasonalDrop } from "@/lib/api";
import { useHaulStore } from "@/lib/store";
import { useTheme } from "@/context/ThemeContext";
import { formatINR } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { ProductImage } from "@/components/ui/ProductImage";
import { Badge } from "@/components/ui/Badge";

function Countdown({ target }: { target: string }) {
  const [left, setLeft] = useState({ days: 0, hours: 0, minutes: 0, seconds: 0 });

  useEffect(() => {
    const update = () => {
      const delta = Math.max(0, new Date(target).getTime() - Date.now());
      setLeft({
        days: Math.floor(delta / 86400000),
        hours: Math.floor((delta / 3600000) % 24),
        minutes: Math.floor((delta / 60000) % 60),
        seconds: Math.floor((delta / 1000) % 60),
      });
    };
    update();
    const timer = window.setInterval(update, 1000);
    return () => window.clearInterval(timer);
  }, [target]);

  const pad = (value: number) => String(value).padStart(2, "0");
  return (
    <div className="flex items-center gap-2 tabular-nums" aria-label="Drop countdown">
      {[
        ["D", left.days],
        ["H", left.hours],
        ["M", left.minutes],
        ["S", left.seconds],
      ].map(([label, value]) => (
        <div key={String(label)} className="min-w-14 text-center">
          <p className="text-2xl font-semibold sm:text-3xl">{pad(Number(value))}</p>
          <p className="mt-1 text-[10px] uppercase tracking-[0.08em] text-muted">{label}</p>
        </div>
      ))}
    </div>
  );
}

export default function DropsPage() {
  const router = useRouter();
  const { setVibe } = useTheme();
  const store = useHaulStore();
  const [drops, setDrops] = useState<SeasonalDrop[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notified, setNotified] = useState<Record<string, boolean>>({});
  const [email, setEmail] = useState("");

  useEffect(() => {
    let active = true;
    api.drops.list()
      .then((data) => active && setDrops(data))
      .catch((cause) => active && setError(cause instanceof Error ? cause.message : "Drops could not be loaded"))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  const claim = (drop: SeasonalDrop) => {
    store.clearBox();
    drop.featuredItems.forEach((item) => store.addItem(item));
    store.setBudgetTier(drop.price);
    setVibe(drop.vibe);
    store.setBuilderStep(3);
    router.push("/builder");
  };

  const liveDrop = drops.find((drop) => drop.status === "live");

  return (
    <div className="pb-16">
      <header className="mx-auto max-w-[1536px] px-5 py-14 sm:px-6 lg:px-8 lg:py-20">
        <p className="mb-4 text-xs font-semibold uppercase tracking-[0.08em] text-muted">Seasonal drops</p>
        <h1 className="max-w-5xl font-display text-[clamp(3.5rem,9vw,7.5rem)] leading-[0.9]">The room, for right now.</h1>
      </header>

      {loading ? (
        <div className="mx-auto max-w-[1536px] px-5 sm:px-6 lg:px-8">
          <div className="aspect-[16/9] animate-pulse rounded-[var(--radius-xl)] bg-[color-mix(in_srgb,var(--ink)_6%,var(--surface))]" />
        </div>
      ) : error ? (
        <div role="alert" className="mx-auto max-w-md rounded-[var(--radius-xl)] border border-[var(--hairline)] p-8 text-center">
          <p className="text-sm text-muted">{error}</p>
        </div>
      ) : liveDrop ? (
        <section className="mx-auto max-w-[1536px] px-5 sm:px-6 lg:px-8">
          <div className="grid overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-[var(--deep)] text-[var(--on-secondary)] lg:grid-cols-[1fr_0.72fr]">
            <div className="flex flex-col justify-between p-6 sm:p-10 lg:min-h-[520px]">
              <div>
                <Badge variant="accent">{liveDrop.badge}</Badge>
                <p className="mt-8 text-xs uppercase tracking-[0.08em] opacity-75">{liveDrop.subtitle}</p>
                <h2 className="mt-3 max-w-xl font-display text-[clamp(2.5rem,6vw,5.25rem)] leading-[0.95]">{liveDrop.title}</h2>
                <p className="mt-5 max-w-lg text-sm leading-7 opacity-75">{liveDrop.tagline}</p>
              </div>
              <div className="mt-10">
                <p className="mb-4 text-xs uppercase tracking-[0.08em] opacity-75">Live in</p>
                <Countdown target={liveDrop.countdownTarget} />
                <Button className="mt-8" size="lg" onClick={() => claim(liveDrop)}>
                  Claim the drop · {formatINR(liveDrop.price)}
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Button>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 bg-[var(--surface)] p-3 sm:grid-cols-3 lg:grid-cols-2">
              {liveDrop.featuredItems.map((item) => (
                <div key={item.id} className="aspect-[4/5] overflow-hidden rounded-[var(--radius-lg)] border border-[var(--hairline)]">
                  <ProductImage category={item.category} name={item.name} image={item.image} />
                </div>
              ))}
            </div>
          </div>
        </section>
      ) : null}

      <section className="mx-auto max-w-[1536px] px-5 py-16 sm:px-6 lg:px-8">
        <div className="mb-7 flex items-end justify-between">
          <h2 className="font-display text-[var(--type-section)]">This run</h2>
          <p className="text-xs text-muted tabular-nums">{drops.length} drops</p>
        </div>
        <div className="-mx-5 flex gap-4 overflow-x-auto px-5 pb-5 sm:mx-0 sm:grid sm:grid-cols-3 sm:overflow-visible sm:px-0">
          {drops.map((drop) => {
            const live = drop.status === "live";
            const isNotified = notified[drop.id];
            return (
              <article key={drop.id} className="w-[82vw] max-w-sm shrink-0 sm:w-auto sm:max-w-none">
                <div className="grid aspect-[4/3] grid-cols-3 gap-1 overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-[var(--surface)] p-2">
                  {drop.featuredItems.slice(0, 3).map((item) => (
                    <div key={item.id} className="overflow-hidden rounded-[var(--radius-md)]">
                      <ProductImage category={item.category} name={item.name} image={item.image} />
                    </div>
                  ))}
                </div>
                <div className="pt-4">
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-muted">{drop.subtitle}</p>
                    {live ? <Badge>Live</Badge> : <Badge variant="outline">Soon</Badge>}
                  </div>
                  <h3 className="mt-3 font-display text-2xl">{drop.title}</h3>
                  <p className="mt-2 line-clamp-2 text-sm leading-6 text-muted">{drop.tagline}</p>
                  <div className="mt-5 flex items-center justify-between">
                    <span className="text-lg font-semibold tabular-nums">{formatINR(drop.price)}</span>
                    {live ? (
                      <Button variant="secondary" size="sm" onClick={() => claim(drop)}>Claim <ArrowRight className="ml-2 h-4 w-4" /></Button>
                    ) : (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => setNotified((current) => ({ ...current, [drop.id]: !current[drop.id] }))}
                      >
                        {isNotified ? <><Check className="mr-2 h-4 w-4" />Set</> : <><Bell className="mr-2 h-4 w-4" />Notify</>}
                      </Button>
                    )}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      <section className="mx-auto max-w-[1536px] px-5 sm:px-6 lg:px-8">
        <div className="grid gap-6 rounded-[var(--radius-xl)] border border-[var(--hairline)] p-6 sm:p-10 md:grid-cols-[1fr_0.8fr] md:items-end">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.08em] text-muted">Next drop</p>
            <h2 className="mt-3 font-display text-[clamp(2.25rem,5vw,4rem)] leading-[1]">Get the first look.</h2>
          </div>
          <form className="flex gap-2" onSubmit={(event) => event.preventDefault()}>
            <label className="sr-only" htmlFor="drop-email">Email address</label>
            <input
              id="drop-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="Email address"
              className="h-12 min-w-0 flex-1 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3.5 text-sm outline-none"
            />
            <Button type="submit">Notify me</Button>
          </form>
        </div>
      </section>
    </div>
  );
}
