"use client";

import React, { useState } from "react";
import { AnimatePresence } from "framer-motion";
import { Box as BoxIcon, Eye } from "lucide-react";
import { SceneBackground } from "./SceneBackground";
import { ProductSprite } from "./ProductSprite";
import { AnimatedBox } from "./AnimatedBox";
import { Product, SpaceType } from "@/types";
import { VibeId, VIBES } from "@/data/vibes";
import { formatINR } from "@/lib/utils";

interface LiveRoomSceneProps {
  items: Product[];
  space: SpaceType;
  vibe: VibeId;
  totalPrice: number;
  vibeScore: number;
  onSelectSpace?: (space: SpaceType) => void;
  onRemoveItem?: (id: string) => void;
}

export function LiveRoomScene({
  items,
  space,
  vibe,
  totalPrice,
  vibeScore,
  onSelectSpace,
  onRemoveItem,
}: LiveRoomSceneProps) {
  const [viewMode, setViewMode] = useState<"scene" | "box">("scene");
  const currentVibeInfo = VIBES[vibe];

  return (
    <div className="w-full space-y-4">
      {/* Top Scene Toolbar Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-lg)] border border-[var(--hairline)] bg-surface p-2.5 sm:p-3 shadow-[var(--shadow-sm)]">
        {/* View Mode Toggle */}
        <div className="flex items-center gap-1 rounded-full bg-[color-mix(in_srgb,var(--ink)_5%,var(--surface))] p-1">
          <button
            onClick={() => setViewMode("scene")}
            className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer ${
              viewMode === "scene"
                ? "bg-primary text-on-primary shadow-[var(--shadow-sm)]"
                : "text-muted hover:text-ink"
            }`}
          >
            <Eye className="w-3.5 h-3.5" />
            <span>Room Scene</span>
          </button>

          <button
            onClick={() => setViewMode("box")}
            className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer ${
              viewMode === "box"
                ? "bg-primary text-on-primary shadow-[var(--shadow-sm)]"
                : "text-muted hover:text-ink"
            }`}
          >
            <BoxIcon className="w-3.5 h-3.5" />
            <span>3D Box</span>
          </button>
        </div>

        {/* Space Picker (if onSelectSpace provided) */}
        {onSelectSpace && viewMode === "scene" && (
          <div className="flex items-center gap-1">
            {(["desk", "bed", "room"] as SpaceType[]).map((s) => (
              <button
                key={s}
                onClick={() => onSelectSpace(s)}
                className={`px-2.5 py-1 rounded-btn text-[11px] font-display font-extrabold uppercase tracking-wider border transition-all cursor-pointer ${
                  space === s
                    ? "bg-accent text-on-accent border-line sticker-shadow"
                    : "bg-transparent text-muted border-transparent hover:text-ink"
                }`}
              >
                {s}
              </button>
            ))}
          </div>
        )}

        {/* Score & Item Count Badge */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold font-display text-ink">
            {items.length} {items.length === 1 ? "Item" : "Items"} Placed
          </span>
          <span className="text-[10px] font-black uppercase px-2 py-0.5 rounded-full bg-accent text-on-accent border-width-theme border-line">
            Vibe: {vibeScore}/100
          </span>
        </div>
      </div>

      {/* Main Interactive Stage */}
      <div className="relative w-full aspect-[4/3] sm:aspect-[16/10] max-h-[550px] overflow-hidden rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-secondary shadow-[var(--shadow-lg)]">
        {viewMode === "scene" ? (
          <>
            {/* Layer 1: Background SVG Scene */}
            <SceneBackground space={space} vibe={vibe} />

            {/* Layer 2: Animated Product Sprites */}
            <div className="absolute inset-0 w-full h-full">
              <AnimatePresence>
                {items.map((item) => (
                  <ProductSprite
                    key={item.id}
                    product={item}
                    space={space}
                    onRemove={onRemoveItem}
                  />
                ))}
              </AnimatePresence>
            </div>

            {/* Empty State Overlay */}
            {items.length === 0 && (
              <div className="theme-scrim-subtle absolute inset-0 flex flex-col items-center justify-center p-6 backdrop-blur-xs text-center z-20">
                <div className="p-5 rounded-[var(--radius-lg)] bg-surface border border-[var(--hairline)] shadow-[var(--shadow-md)] max-w-sm space-y-2">
                  <h4 className="font-display font-semibold text-sm text-ink">
                    Your {space.toUpperCase()} is bare!
                  </h4>
                  <p className="text-xs text-muted">
                    Add decor, fairy lights, cushions, or desk accessories from the customizer to populate your scene.
                  </p>
                </div>
              </div>
            )}

            {/* Bottom-left Space Watermark Sticker */}
            <div className="absolute bottom-3 left-3 z-30">
              <span className="rounded-full border border-[var(--hairline)] bg-surface/95 px-3 py-1.5 text-xs font-semibold shadow-[var(--shadow-sm)]">
                {currentVibeInfo.name} · {space}
              </span>
            </div>

            {/* Bottom-right Price Tag */}
            <div className="absolute bottom-3 right-3 z-30 bg-surface border border-[var(--hairline)] px-3 py-1.5 rounded-full shadow-[var(--shadow-sm)] flex items-center gap-1.5">
              <span className="text-[10px] text-muted">Box total</span>
              <span className="text-xs font-semibold tabular-nums text-ink">
                {formatINR(totalPrice)}
              </span>
            </div>
          </>
        ) : (
          /* 3D Box Mode */
          <div className="w-full h-full flex items-center justify-center bg-secondary">
            <AnimatedBox items={items} vibe={vibe} totalPrice={totalPrice} />
          </div>
        )}
      </div>
    </div>
  );
}
