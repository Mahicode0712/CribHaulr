import React from "react";
import Image from "next/image";
import type { ProductCategory } from "@/types";

export function ProductImage({
  category,
  name,
  image,
  loading = "lazy",
  className = "h-full w-full",
}: {
  category: ProductCategory;
  name: string;
  image?: string;
  loading?: "eager" | "lazy";
  className?: string;
  sprite?: string;
}) {
  const label =
    category === "decor" ? "Decor" :
    category === "desk" ? "Desk" :
    category === "comfort" ? "Comfort" :
    category === "utility" ? "Utility" : "Fun";

  return (
    <div className={`relative flex items-center justify-center overflow-hidden bg-[linear-gradient(145deg,var(--surface),color-mix(in_srgb,var(--accent)_10%,var(--surface)))] ${className}`}>
      {image ? (
        <Image
          src={image}
          alt={name}
          fill
          sizes="(max-width: 640px) 50vw, (max-width: 1024px) 33vw, 25vw"
          loading={loading}
          unoptimized={!image.startsWith("/")}
          className="object-cover"
        />
      ) : (
        <>
          <div className="absolute left-1/2 top-[16%] h-[58%] w-[58%] -translate-x-1/2 rounded-full bg-[color-mix(in_srgb,var(--accent)_12%,transparent)] blur-2xl" />
          <div className="absolute bottom-[18%] h-3 w-[48%] rounded-full bg-[var(--ink)] opacity-10 blur-md" />
          <svg
            className="relative h-[68%] w-[68%] text-[var(--ink)] drop-shadow-[0_18px_18px_color-mix(in_srgb,var(--ink)_14%,transparent)]"
            viewBox="0 0 120 120"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-label={name}
            role="img"
          >
            {category === "decor" && (
              <>
                <rect x="24" y="24" width="72" height="72" rx="8" fill="var(--surface)" />
                <circle cx="60" cy="60" r="18" fill="var(--accent)" opacity=".45" />
                <path d="M38 75c8-16 36-16 44 0" />
                <path d="M34 40h52" />
              </>
            )}
            {category === "desk" && (
              <>
                <rect x="18" y="34" width="84" height="52" rx="8" fill="var(--surface)" />
                <rect x="27" y="43" width="66" height="34" rx="4" fill="var(--bg)" />
                <path d="M44 86h32M60 77v9" />
                <rect x="82" y="25" width="10" height="25" rx="5" fill="var(--accent)" />
              </>
            )}
            {category === "comfort" && (
              <>
                <rect x="25" y="33" width="70" height="58" rx="20" fill="var(--surface)" />
                <path d="M34 48c16 10 36 10 52 0M34 70c16-10 36-10 52 0" />
                <circle cx="60" cy="60" r="5" fill="var(--accent)" />
              </>
            )}
            {category === "utility" && (
              <>
                <rect x="20" y="45" width="80" height="38" rx="8" fill="var(--surface)" />
                <circle cx="38" cy="64" r="7" fill="var(--accent)" />
                <circle cx="60" cy="64" r="7" fill="var(--accent)" opacity=".7" />
                <circle cx="82" cy="64" r="7" fill="var(--accent)" opacity=".4" />
                <path d="M90 83c12 0 12 14 0 14H54" />
              </>
            )}
            {category === "fun" && (
              <>
                <path d="M27 47h66l-8 43H35l-8-43Z" fill="var(--surface)" />
                <path d="M23 47h74" />
                <path d="M43 47c0-14 34-14 34 0M43 58c12 8 22 8 34 0M43 69c12 8 22 8 34 0" />
              </>
            )}
          </svg>
        </>
      )}
      <span className="absolute bottom-3 left-3 rounded-full border border-[var(--hairline)] bg-surface/90 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.08em]">
        {label}
      </span>
    </div>
  );
}
