"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, Sparkles } from "lucide-react";
import { Stepper } from "@/components/ui/Stepper";
import { Button, ButtonLink } from "@/components/ui/Button";
import { StepSpaceBudget } from "@/components/builder/StepSpaceBudget";
import { StepVibePicker } from "@/components/builder/StepVibePicker";
import { StepStarterBox } from "@/components/builder/StepStarterBox";
import { StepCustomiser } from "@/components/builder/StepCustomiser";
import { LiveRoomScene } from "@/components/preview/LiveRoomScene";
import { ProgressRing } from "@/components/ui/ProgressRing";
import { hydrateHaulStore, useHaulStore } from "@/lib/store";
import { useTheme } from "@/context/ThemeContext";
import { formatINR } from "@/lib/utils";
import { PRODUCTS } from "@/data/products";
import { VIBE_LIST } from "@/data/vibes";
import type { BudgetTier, SpaceType } from "@/types";

const STEPS = [
  { id: "space", label: "Space", sublabel: "Choose" },
  { id: "budget", label: "Budget", sublabel: "Set range" },
  { id: "vibe", label: "Vibe", sublabel: "Pick mood" },
  { id: "items", label: "Items", sublabel: "Curate" },
  { id: "review", label: "Review", sublabel: "Finish" },
];

export default function BuilderPage() {
  const { setVibe } = useTheme();
  const appliedShared = useRef(false);
  const store = useHaulStore();
  const [generating, setGenerating] = useState(false);
  const [generationError, setGenerationError] = useState<string | null>(null);

  useEffect(() => {
    if (appliedShared.current) return;
    const params = new URLSearchParams(window.location.search);
    if (!params.has("items")) return;
    let active = true;
    void hydrateHaulStore().then(() => {
      if (!active || appliedShared.current) return;
      appliedShared.current = true;
      const space = params.get("space");
      const tier = Number(params.get("tier"));
      const vibe = params.get("vibe");
      if (space === "desk" || space === "bed" || space === "room") store.setSpace(space);
      if (tier === 499 || tier === 999 || tier === 1999) store.setBudgetTier(tier as BudgetTier);
      const validVibe = VIBE_LIST.find((item) => item.id === vibe)?.id;
      if (validVibe) setVibe(validVibe);
      const sharedItems = (params.get("items") ?? "").split(",").map((id) => PRODUCTS.find((item) => item.id === id)).filter((item) => item !== undefined);
      store.replaceItems(sharedItems);
      store.setBuilderStep(3);
    });
    return () => { active = false; };
  }, [setVibe, store]);

  const generateStarter = async () => {
    setGenerating(true);
    setGenerationError(null);
    try {
      await store.generateStarterBox();
    } catch (cause) {
      setGenerationError(cause instanceof Error ? cause.message : "The starter haul could not be generated.");
    } finally {
      setGenerating(false);
    }
  };

  const advanceToStarter = async () => {
    store.setBuilderStep(2);
    await generateStarter();
  };

  const total = store.getTotalPrice();
  const score = store.getVibeScore();

  const progressIndex =
    store.builderStep === 0 ? 0 :
    store.builderStep === 1 ? 2 :
    store.builderStep === 2 ? 3 :
    store.builderStep === 3 ? 3 :
    4;

  return (
    <div className="mx-auto min-h-[calc(100vh-64px)] w-full max-w-[1536px]">
      <header className="sticky top-16 z-30 border-b border-[var(--hairline)] bg-[color-mix(in_srgb,var(--bg)_92%,transparent)] px-4 py-3 backdrop-blur-xl sm:px-6 lg:px-8">
        <div className="mx-auto flex max-w-[1536px] items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-3">
            <Link href="/" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-md)] border border-[var(--hairline)]">
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div className="min-w-0">
              <p className="text-xs text-muted">Your box</p>
              <p className="truncate text-sm font-semibold tabular-nums">{formatINR(total)} / {formatINR(store.budgetTier)}</p>
            </div>
          </div>
          <div className="hidden flex-1 md:block">
            <Stepper steps={STEPS} currentStepIndex={progressIndex} onStepClick={(index) => {
              if (index <= 1) store.setBuilderStep(index === 1 ? 0 : 0);
              if (index === 2) store.setBuilderStep(1);
              if (index === 3) store.setBuilderStep(store.items.length ? 3 : 2);
              if (index === 4) store.setBuilderStep(4);
            }} />
          </div>
          <div className="flex items-center gap-2">
            <ProgressRing value={score.score} size={52} label="Vibe score" />
            <ButtonLink href="/checkout" size="sm" className="hidden sm:inline-flex">Checkout</ButtonLink>
          </div>
        </div>
      </header>

      <div className="grid lg:h-[calc(100vh-128px)] lg:grid-cols-[44%_56%]">
        <section className="overflow-y-auto px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
          <details className="mb-6 rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-surface p-3 lg:hidden">
            <summary className="min-h-11 cursor-pointer list-none px-2 text-sm font-semibold">
              Live room · {store.items.length} items · {formatINR(total)}
            </summary>
            <div className="mt-3">
              <LiveRoomScene
                items={store.items}
                space={store.space}
                vibe={store.vibe}
                totalPrice={total}
                vibeScore={score.score}
                onSelectSpace={(space: SpaceType) => store.setSpace(space)}
                onRemoveItem={store.removeItem}
              />
            </div>
          </details>
          {store.builderStep === 0 && (
            <StepSpaceBudget
              space={store.space}
              budgetTier={store.budgetTier}
              onSelectSpace={(space: SpaceType) => store.setSpace(space)}
              onSelectBudget={(tier: BudgetTier) => store.setBudgetTier(tier)}
            />
          )}
          {store.builderStep === 1 && (
            <StepVibePicker selectedVibe={store.vibe} onSelectVibe={(vibe) => setVibe(vibe)} />
          )}
          {store.builderStep === 2 && (
            <StepStarterBox
              items={store.items}
              vibe={store.vibe}
              budgetTier={store.budgetTier}
              totalPrice={total}
              vibeScore={score}
              isGenerating={generating}
              generationError={generationError}
              onRegenerate={generateStarter}
              onProceed={() => store.setBuilderStep(3)}
            />
          )}
          {store.builderStep === 3 && (
            <StepCustomiser
              items={store.items}
              vibe={store.vibe}
              budgetTier={store.budgetTier}
              totalPrice={total}
              vibeScore={score}
              onAddItem={store.addItem}
              onRemoveItem={store.removeItem}
              onSwapItem={store.swapItem}
            />
          )}
          {store.builderStep === 4 && (
            <div className="space-y-6">
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-muted">Review</p>
              <h1 className="font-display text-[clamp(2.25rem,5vw,3.5rem)] leading-[1.02]">Everything in one place.</h1>
              <div className="divide-y divide-[var(--hairline)] border-y border-[var(--hairline)]">
                {store.items.map((item) => (
                  <div key={item.id} className="flex items-center justify-between gap-4 py-4">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold">{item.name}</p>
                      <p className="mt-1 text-xs text-muted">{item.category}</p>
                    </div>
                    <span className="shrink-0 text-sm font-semibold tabular-nums">{formatINR(item.price)}</span>
                  </div>
                ))}
              </div>
              <div className="flex items-center justify-between rounded-[var(--radius-lg)] border border-[var(--hairline)] p-4">
                <div>
                  <p className="text-xs text-muted">Vibe score</p>
                  <p className="mt-1 text-lg font-semibold">{score.score}/100</p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-muted">Total</p>
                  <p className="mt-1 text-lg font-semibold tabular-nums">{formatINR(total)}</p>
                </div>
              </div>
              <div className="flex gap-3">
                <ButtonLink href="/share" variant="secondary" className="flex-1">Share</ButtonLink>
                <ButtonLink href="/checkout" className="flex-1">Checkout</ButtonLink>
              </div>
            </div>
          )}

          <div className="mt-8 flex items-center justify-between gap-3 border-t border-[var(--hairline)] pt-5">
            <Button
              variant="ghost"
              disabled={store.builderStep === 0}
              onClick={() => store.setBuilderStep(Math.max(0, store.builderStep - 1))}
            >
              <ArrowLeft className="mr-2 h-4 w-4" /> Back
            </Button>
            {store.builderStep === 0 && <Button onClick={() => store.setBuilderStep(1)}>Choose vibe <ArrowRight className="ml-2 h-4 w-4" /></Button>}
            {store.builderStep === 1 && <Button disabled={generating} onClick={advanceToStarter}><Sparkles className="mr-2 h-4 w-4" />Generate box</Button>}
            {store.builderStep === 2 && <Button onClick={() => store.setBuilderStep(3)}>Customise <ArrowRight className="ml-2 h-4 w-4" /></Button>}
            {store.builderStep === 3 && <Button onClick={() => store.setBuilderStep(4)}>Review <ArrowRight className="ml-2 h-4 w-4" /></Button>}
            {store.builderStep === 4 && <ButtonLink href="/checkout">Checkout <ArrowRight className="ml-2 h-4 w-4" /></ButtonLink>}
          </div>
        </section>

        <aside className="relative hidden min-h-[620px] border-l border-[var(--hairline)] bg-[color-mix(in_srgb,var(--surface)_72%,var(--bg))] p-5 lg:block lg:p-8">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <p className="text-xs text-muted">Live feedback</p>
              <p className="mt-1 text-sm font-semibold">{store.items.length} items packed</p>
            </div>
            <div className="flex items-center gap-2 rounded-full border border-[var(--hairline)] bg-surface px-3 py-2 text-xs">
              <Check className="h-3.5 w-3.5" />
              <span className="tabular-nums">{formatINR(store.budgetTier - total)} left</span>
            </div>
          </div>
          <div className="sticky top-36">
            <LiveRoomScene
              items={store.items}
              space={store.space}
              vibe={store.vibe}
              totalPrice={total}
              vibeScore={score.score}
              onSelectSpace={(space: SpaceType) => store.setSpace(space)}
              onRemoveItem={store.removeItem}
            />
          </div>
        </aside>
      </div>
    </div>
  );
}
