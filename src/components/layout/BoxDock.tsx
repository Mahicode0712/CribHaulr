"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Box, ChevronRight, Trash2 } from "lucide-react";
import { useHaulStore } from "@/lib/store";
import { formatINR } from "@/lib/utils";
import { ProgressRing } from "@/components/ui/ProgressRing";
import { ButtonLink } from "@/components/ui/Button";

export function BoxDock() {
  const store = useHaulStore();
  const [open, setOpen] = useState(false);
  const total = store.getTotalPrice();
  const score = store.getVibeScore();

  useEffect(() => {
    if (!open) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = previous; };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open]);

  if (store.items.length === 0) return null;

  return (
    <>
      <motion.button
        initial={{ y: 24, opacity: 0, scale: 0.96 }}
        animate={{ y: 0, opacity: 1, scale: 1 }}
        transition={{ type: "spring", stiffness: 420, damping: 28 }}
        type="button"
        onClick={() => setOpen(true)}
        className="fixed bottom-4 left-4 right-4 z-40 flex min-h-14 items-center gap-3 rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface/95 pl-2 pr-4 shadow-[var(--shadow-lg)] backdrop-blur-xl sm:left-auto sm:right-4"
        aria-label={`Open box dock, ${store.items.length} items, ${formatINR(total)}`}
      >
        <ProgressRing value={score.score} size={48} label="Vibe score" />
        <span className="text-left">
          <span className="block text-xs text-muted">{store.items.length} items</span>
          <span className="block text-sm font-semibold tabular-nums">{formatINR(total)}</span>
        </span>
        <ChevronRight className="h-4 w-4 text-muted" />
      </motion.button>

      <AnimatePresence>
        {open && (
          <div className="fixed inset-0 z-50">
            <motion.button
              type="button"
              aria-label="Close box drawer"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setOpen(false)}
              className="absolute inset-0 bg-[color-mix(in_srgb,var(--deep)_55%,transparent)] backdrop-blur-sm"
            />
            <motion.aside
              role="dialog"
              aria-modal="true"
              aria-label="Your box"
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
              className="absolute right-0 top-0 flex h-full w-full max-w-md flex-col border-l border-[var(--hairline)] bg-surface p-5 shadow-[var(--shadow-lg)]"
            >
              <div className="flex items-center justify-between border-b border-[var(--hairline)] pb-5">
                <div className="flex items-center gap-3">
                  <span className="flex h-11 w-11 items-center justify-center rounded-[var(--radius-md)] bg-primary text-on-primary">
                    <Box className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-sm font-semibold">Your box</p>
                    <p className="text-xs text-muted tabular-nums">{store.items.length} items · {formatINR(total)}</p>
                  </div>
                </div>
                <button type="button" onClick={() => setOpen(false)} className="h-11 px-3 text-sm text-muted">Close</button>
              </div>

              <div className="flex-1 space-y-1 overflow-y-auto py-4">
                {store.items.map((item) => (
                  <div key={item.id} className="flex items-center justify-between gap-3 rounded-[var(--radius-md)] px-2 py-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold">{item.name}</p>
                      <p className="mt-1 text-xs text-muted tabular-nums">{formatINR(item.price)}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => store.removeItem(item.id)}
                      className="flex h-11 w-11 shrink-0 items-center justify-center rounded-[var(--radius-md)] text-muted hover:bg-[color-mix(in_srgb,var(--ink)_6%,transparent)] hover:text-ink"
                      aria-label={`Remove ${item.name}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>

              <div className="border-t border-[var(--hairline)] pt-4">
                <div className="mb-4 flex items-center justify-between">
                  <span className="text-sm text-muted">Total</span>
                  <span className="text-lg font-semibold tabular-nums">{formatINR(total)}</span>
                </div>
                <ButtonLink href="/checkout" className="w-full">Checkout</ButtonLink>
              </div>
            </motion.aside>
          </div>
        )}
      </AnimatePresence>
    </>
  );
}
