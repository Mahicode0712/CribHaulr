"use client";

import React, { useRef, useState } from "react";
import Link from "next/link";
import { motion, useScroll, useTransform } from "framer-motion";
import { ArrowRight, Check, ChevronDown, Package, ShieldCheck, Truck } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { useHaulStore } from "@/lib/store";
import { VIBE_LIST, type VibeId } from "@/data/vibes";
import { PRODUCTS } from "@/data/products";
import { generateStarterBox } from "@/lib/starterBox";
import { formatINR } from "@/lib/utils";
import { LiveRoomScene } from "@/components/preview/LiveRoomScene";
import { ButtonLink } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { ProductImage } from "@/components/ui/ProductImage";

const FAQS = [
  ["Does this fit my hostel room?", "The preview uses mock dimensions. Check item measurements before a real purchase."],
  ["How does UPI checkout work?", "This prototype shows the checkout experience only. No banking app opens and no payment is collected."],
  ["How is the vibe score calculated?", "The score combines vibe affinity, category diversity, and budget fit."],
  ["Can I share my box?", "Yes. Copy a builder link or export the share story preview."],
] as const;

export default function Home() {
  const { currentVibe, setVibe } = useTheme();
  const store = useHaulStore();
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const howRef = useRef<HTMLElement>(null);
  const { scrollYProgress } = useScroll({ target: howRef, offset: ["start start", "end end"] });
  const previewScale = useTransform(scrollYProgress, [0, 0.33, 0.66, 1], [0.98, 1, 1.02, 1]);
  const heroItems = generateStarterBox(PRODUCTS, "desk", 999, currentVibe);

  const selectVibe = (vibe: VibeId) => setVibe(vibe);

  return (
    <div className="overflow-hidden pb-16">
      <section className="mx-auto grid min-h-[calc(100vh-64px)] max-w-[1536px] items-center gap-10 px-5 py-12 sm:px-6 lg:grid-cols-[0.88fr_1.12fr] lg:px-8 lg:py-16">
        <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}>
          <p className="mb-5 text-xs font-semibold uppercase tracking-[0.08em] text-muted">Student-room essentials</p>
          <h1 className="font-display text-[clamp(3.25rem,7vw,5.5rem)] leading-[0.98]">Build the room you actually want.</h1>
          <p className="mt-6 max-w-xl text-base leading-7 text-muted sm:text-lg">
            Five moods. One considered box. Make it useful, make it yours.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <ButtonLink href="/builder" size="lg" className="gap-2">Build your box <ArrowRight className="h-4 w-4" /></ButtonLink>
            <Link href="/catalog" className="flex min-h-12 items-center px-2 text-sm font-semibold underline decoration-[var(--hairline-strong)] underline-offset-8">
              Browse the shop
            </Link>
          </div>
          <div className="mt-9 flex flex-wrap gap-x-5 gap-y-2 text-xs text-muted">
            <span className="flex items-center gap-2"><Truck className="h-4 w-4" />24h dispatch</span>
            <span className="flex items-center gap-2"><ShieldCheck className="h-4 w-4" />UPI checkout</span>
            <span className="flex items-center gap-2"><Check className="h-4 w-4" />Easy returns</span>
          </div>
        </motion.div>

        <motion.div style={{ scale: previewScale }} className="relative">
          <div className="absolute -inset-10 rounded-full bg-[color-mix(in_srgb,var(--primary)_8%,transparent)] blur-3xl" />
          <div className="relative">
            <LiveRoomScene
              items={heroItems}
              space="desk"
              vibe={currentVibe}
              totalPrice={heroItems.reduce((sum, item) => sum + item.price, 0)}
              vibeScore={82}
            />
          </div>
        </motion.div>
      </section>

      <section className="mx-auto max-w-[1536px] px-5 py-16 sm:px-6 lg:px-8 lg:py-24">
        <div className="mb-7 flex items-end justify-between">
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-muted">Choose a mood</p>
            <h2 className="font-display text-[var(--type-section)]">Five vibes. One box.</h2>
          </div>
          <Link href="/builder" className="hidden text-sm font-semibold underline underline-offset-4 sm:block">Open builder</Link>
        </div>
        <div className="-mx-5 flex gap-4 overflow-x-auto px-5 pb-5 sm:mx-0 sm:grid sm:grid-cols-5 sm:overflow-visible sm:px-0">
          {VIBE_LIST.map((vibe) => {
            const selected = vibe.id === currentVibe;
            return (
              <button
                key={vibe.id}
                type="button"
                data-vibe={vibe.id}
                aria-pressed={selected}
                onClick={() => selectVibe(vibe.id)}
                className={`group min-h-52 w-64 shrink-0 rounded-[var(--radius-xl)] border p-5 text-left shadow-[var(--shadow-sm)] transition-[transform,box-shadow] sm:w-auto ${
                  selected
                    ? "border-[var(--ring)] bg-primary text-on-primary shadow-[var(--shadow-md)]"
                    : "border-[var(--hairline)] bg-[var(--surface)] text-ink hover:-translate-y-1 hover:shadow-[var(--shadow-md)]"
                }`}
              >
                <div className="mb-16 flex gap-1.5">
                  <span className="h-2.5 w-8 rounded-full bg-[var(--primary)]" />
                  <span className="h-2.5 w-8 rounded-full bg-[var(--secondary)]" />
                  <span className="h-2.5 w-8 rounded-full bg-[var(--accent)]" />
                </div>
                <h3 className="font-display text-xl">{vibe.name}</h3>
                <p className={`mt-2 text-sm ${selected ? "opacity-75" : "text-muted"}`}>{vibe.tagline}</p>
              </button>
            );
          })}
        </div>
      </section>

      <section ref={howRef} className="relative mx-auto max-w-[1536px] px-5 sm:px-6 lg:px-8">
        <div className="grid lg:grid-cols-2">
          <div className="hidden lg:block">
            <div className="sticky top-24 flex h-[calc(100vh-96px)] items-center pr-10">
              <motion.div style={{ scale: previewScale }} className="aspect-[4/3] w-full overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-[var(--surface)] p-8 shadow-[var(--shadow-lg)]">
                <LiveRoomScene items={heroItems.slice(0, 3)} space="desk" vibe={currentVibe} totalPrice={Math.round(heroItems.slice(0, 3).reduce((s, i) => s + i.price, 0))} vibeScore={72} />
              </motion.div>
            </div>
          </div>
          <div>
            {[
              ["01", "Choose", "Set the space, budget, and mood that fit your room."],
              ["02", "Build", "Start with a balanced haul, then swap or add what matters."],
              ["03", "Share", "Preview the room, save the story, or continue to checkout."],
            ].map(([number, title, copy]) => (
              <div key={number} className="flex min-h-[55vh] items-center border-t border-[var(--hairline)] py-12 lg:px-10">
                <div>
                  <p className="mb-5 text-xs font-semibold tabular-nums text-muted">{number}</p>
                  <h2 className="font-display text-[clamp(2.5rem,6vw,4.5rem)] leading-[1]">{title}</h2>
                  <p className="mt-5 max-w-md text-base leading-7 text-muted">{copy}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-[1536px] px-5 py-16 sm:px-6 lg:px-8 lg:py-24">
        <div className="mb-7 flex items-end justify-between">
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-[0.08em] text-muted">Starter boxes</p>
            <h2 className="font-display text-[var(--type-section)]">Start with a considered box.</h2>
          </div>
          <ButtonLink href="/builder" variant="secondary" className="hidden sm:inline-flex">Open builder</ButtonLink>
        </div>
        <div className="grid auto-rows-[220px] gap-4 md:grid-cols-2 lg:grid-cols-4">
          {[
            { tier: 499, label: "Fresher", span: "lg:col-span-2 lg:row-span-2" },
            { tier: 999, label: "Hostel core", span: "" },
            { tier: 1999, label: "Premium suite", span: "" },
          ].map((item, index) => (
            <motion.article key={item.tier} whileHover={{ y: -3 }} className={`relative flex flex-col justify-between overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-[var(--surface)] p-5 shadow-[var(--shadow-sm)] ${item.span}`}>
              {index === 0 && (
                <div className="absolute bottom-0 right-0 h-3/5 w-3/5 opacity-90">
                  <ProductImage category="decor" name="Starter room decor" image="/products/photos/dec-01.jpg" loading="eager" />
                </div>
              )}
              <div className="relative">
                <Badge>{item.label}</Badge>
                <p className="mt-5 text-3xl font-semibold tabular-nums">{formatINR(item.tier)}</p>
              </div>
              <ButtonLink href="/builder" onClick={() => store.setBudgetTier(item.tier as 499 | 999 | 1999)} variant="secondary" size="sm" className="relative self-start">
                Start this box
              </ButtonLink>
            </motion.article>
          ))}
          <article className="relative overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-[var(--deep)] p-5 text-[var(--on-secondary)]">
            <div className="absolute right-5 top-5 h-20 w-20 rounded-full border border-[var(--hairline)]" />
            <Package className="h-5 w-5" />
            <p className="mt-16 text-sm text-muted">Custom setup</p>
            <p className="mt-1 font-display text-2xl">Build freely</p>
          </article>
          <article className="md:col-span-2 lg:col-span-2 rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-primary p-6 text-on-primary">
            <p className="text-xs uppercase tracking-[0.08em] opacity-75">Seasonal drop</p>
            <h3 className="mt-10 font-display text-3xl">The exam-week edit.</h3>
            <Link href="/drops" className="mt-5 inline-flex min-h-11 items-center gap-2 text-sm font-semibold">View drop <ArrowRight className="h-4 w-4" /></Link>
          </article>
        </div>
      </section>

      <section className="mx-auto max-w-[1536px] px-5 py-16 sm:px-6 lg:px-8">
        <div className="grid gap-8 border-y border-[var(--hairline)] py-10 md:grid-cols-3">
          {["UPI checkout", "24h dispatch", "Easy returns"].map((point) => (
            <div key={point} className="text-center">
              <p className="font-display text-lg">{point}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-3xl px-5 py-16 sm:px-6">
        <h2 className="mb-8 text-center font-display text-[var(--type-section)]">Questions, answered.</h2>
        <div className="divide-y divide-[var(--hairline)] border-y border-[var(--hairline)]">
          {FAQS.map(([question, answer], index) => (
            <div key={question}>
              <button type="button" onClick={() => setOpenFaq(openFaq === index ? null : index)} className="flex min-h-16 w-full items-center justify-between gap-4 text-left text-sm font-semibold">
                {question}
                <ChevronDown className={`h-4 w-4 transition-transform ${openFaq === index ? "rotate-180" : ""}`} />
              </button>
              {openFaq === index && <p className="pb-5 text-sm leading-7 text-muted">{answer}</p>}
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-[1536px] px-5 pb-16 sm:px-6 lg:px-8">
        <div className="flex flex-col items-start justify-between gap-6 rounded-[var(--radius-xl)] bg-[var(--deep)] px-6 py-10 text-[var(--on-secondary)] sm:flex-row sm:items-end sm:px-10 sm:py-12">
          <div>
            <p className="text-xs uppercase tracking-[0.08em] opacity-75">Ready when you are</p>
            <h2 className="mt-3 max-w-xl font-display text-[clamp(2.25rem,6vw,4.5rem)] leading-[1]">Your room, considered.</h2>
          </div>
          <ButtonLink href="/builder" variant="secondary" size="lg">Build your box <ArrowRight className="ml-2 h-4 w-4" /></ButtonLink>
        </div>
      </section>
    </div>
  );
}
