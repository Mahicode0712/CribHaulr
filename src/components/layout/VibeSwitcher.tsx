"use client";

import React, { useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Check, ChevronDown } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";
import { VIBES, VIBE_LIST } from "@/data/vibes";
import { cn } from "@/lib/utils";

export function VibeSwitcher() {
  const { currentVibe, setVibe } = useTheme();
  const [isOpen, setIsOpen] = useState(false);
  const triggerRef = useRef<HTMLButtonElement>(null);

  const activeVibe = VIBES[currentVibe] || VIBES.cozy;

  const chooseVibe = (vibeId: typeof VIBE_LIST[number]["id"], event: React.MouseEvent) => {
    if (document.startViewTransition && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
      document.documentElement.style.setProperty("--theme-x", `${rect.left + rect.width / 2}px`);
      document.documentElement.style.setProperty("--theme-y", `${rect.top + rect.height / 2}px`);
      document.startViewTransition(() => setVibe(vibeId));
    } else {
      setVibe(vibeId);
    }
    setIsOpen(false);
  };

  return (
    <div
      className="relative inline-block text-left"
      onKeyDown={(event) => {
        if (event.key === "Escape" && isOpen) {
          setIsOpen(false);
          triggerRef.current?.focus();
        }
      }}
    >
      <button
        ref={triggerRef}
        onClick={() => setIsOpen(!isOpen)}
        className={cn(
          "inline-flex h-11 items-center gap-2 px-3 rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-surface/90 text-xs font-semibold shadow-[var(--shadow-sm)] transition-[transform,background-color] duration-150 hover:-translate-y-px cursor-pointer select-none"
        )}
        aria-label="Change room aesthetic vibe"
        aria-expanded={isOpen}
        aria-controls="vibe-options"
      >
        <span className="hidden items-center gap-0.5 sm:flex" aria-hidden="true">
          {VIBE_LIST.map((v) => (
            <span
              key={v.id}
              data-vibe={v.id}
              className={cn(
                "h-2 w-2 rounded-full bg-primary",
                v.id === currentVibe && "ring-2 ring-[var(--ink)]"
              )}
            />
          ))}
        </span>
        <span className="hidden sm:inline font-bold">Vibe:</span>
        <span className="text-ink font-extrabold capitalize">
          {activeVibe.name.split("/")[0].trim()}
        </span>
        <ChevronDown
          className={cn("w-3.5 h-3.5 transition-transform duration-200", isOpen && "rotate-180")}
        />
      </button>

      <AnimatePresence>
        {isOpen && (
          <>
            {/* Backdrop to dismiss */}
            <div
              className="fixed inset-0 z-40"
              onClick={() => setIsOpen(false)}
            />

            <motion.div
              initial={{ opacity: 0, y: 8, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 8, scale: 0.95 }}
              transition={{ duration: 0.15 }}
              className="absolute right-0 mt-2 w-72 rounded-[var(--radius-xl)] bg-surface border border-[var(--hairline)] p-2 shadow-[var(--shadow-lg)] z-50"
              id="vibe-options"
              role="group"
              aria-label="Room vibe options"
            >
              <div className="px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.08em] text-muted flex items-center justify-between">
                <span>Choose a mood</span>
              </div>

              <div className="pt-1 space-y-1">
                {VIBE_LIST.map((v) => {
                  const isSelected = v.id === currentVibe;
                  return (
                    <button
                      key={v.id}
                      onClick={(event) => chooseVibe(v.id, event)}
                      className={cn(
                        "w-full min-h-[44px] flex items-center justify-between px-3 py-2 rounded-[var(--radius-md)] text-left text-xs font-semibold transition-all cursor-pointer",
                        isSelected
                          ? "bg-primary text-on-primary shadow-[var(--shadow-sm)]"
                          : "text-ink hover:bg-bg"
                      )}
                      aria-pressed={isSelected}
                    >
                      <div className="flex items-center gap-2.5">
                        <div>
                          <div className="mb-1.5 h-2 w-14 rounded-full" data-vibe={v.id}>
                            <span className="block h-full w-full rounded-full bg-primary" />
                          </div>
                          <div className="leading-tight">{v.name}</div>
                          <div className={cn("mt-0.5 text-[10px] line-clamp-1", isSelected ? "opacity-75" : "text-muted")}>
                            {v.tagline}
                          </div>
                        </div>
                      </div>
                      {isSelected && <Check className="w-3.5 h-3.5 shrink-0" />}
                    </button>
                  );
                })}
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}
