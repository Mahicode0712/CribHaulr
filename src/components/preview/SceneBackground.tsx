"use client";

import type { VibeId } from "@/data/vibes";
import type { SpaceType } from "@/types";

export function SceneBackground({ space, vibe }: { space: SpaceType; vibe: VibeId }) {
  const cozyGlow = vibe === "cozy" || vibe === "dark-academia";
  const neonGlow = vibe === "neon-gamer";

  return (
    <div data-vibe={vibe} className="absolute inset-0 overflow-hidden bg-[var(--bg)]">
      <svg
        viewBox="0 0 1000 650"
        preserveAspectRatio="xMidYMid slice"
        className="h-full w-full"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="wall" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="var(--surface)" />
            <stop offset="1" stopColor="var(--secondary)" stopOpacity=".28" />
          </linearGradient>
          <radialGradient id="lamp">
            <stop offset="0" stopColor={neonGlow ? "var(--primary)" : "var(--accent)"} stopOpacity=".55" />
            <stop offset=".72" stopColor="var(--accent)" stopOpacity=".08" />
            <stop offset="1" stopColor="var(--accent)" stopOpacity="0" />
          </radialGradient>
          <filter id="softShadow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="18" />
          </filter>
        </defs>

        <rect width="1000" height="650" fill="url(#wall)" />
        <rect x="0" y="430" width="1000" height="220" fill="var(--surface)" opacity=".75" />
        <line x1="0" y1="430" x2="1000" y2="430" stroke="var(--hairline-strong)" />

        {space !== "bed" && (
          <>
            <ellipse cx="760" cy="500" rx="210" ry="38" fill="var(--ink)" opacity=".12" filter="url(#softShadow)" />
            <rect x="610" y="345" width="300" height="18" rx="9" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="650" y="363" width="18" height="220" rx="9" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="852" y="363" width="18" height="220" rx="9" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="685" y="285" width="150" height="60" rx="12" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="704" y="302" width="112" height="28" rx="6" fill="var(--bg)" stroke="var(--hairline)" />
          </>
        )}

        {space === "bed" && (
          <>
            <ellipse cx="520" cy="570" rx="320" ry="42" fill="var(--ink)" opacity=".12" filter="url(#softShadow)" />
            <rect x="220" y="310" width="560" height="230" rx="24" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="260" y="350" width="480" height="140" rx="18" fill="var(--secondary)" opacity=".32" />
            <rect x="300" y="290" width="170" height="72" rx="24" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="530" y="290" width="170" height="72" rx="24" fill="var(--surface)" stroke="var(--hairline)" />
          </>
        )}

        {space === "room" && (
          <>
            <ellipse cx="500" cy="550" rx="280" ry="52" fill="var(--ink)" opacity=".10" filter="url(#softShadow)" />
            <rect x="110" y="310" width="280" height="220" rx="18" fill="var(--surface)" stroke="var(--hairline)" />
            <rect x="610" y="270" width="280" height="260" rx="18" fill="var(--surface)" stroke="var(--hairline)" />
          </>
        )}

        <rect x="740" y="68" width="190" height="150" rx="16" fill="var(--surface)" stroke="var(--hairline)" />
        <rect x="758" y="86" width="154" height="114" rx="10" fill="var(--bg)" opacity=".8" />
        <line x1="835" y1="86" x2="835" y2="200" stroke="var(--hairline)" />
        <line x1="758" y1="143" x2="912" y2="143" stroke="var(--hairline)" />

        {(cozyGlow || neonGlow) && (
          <circle cx="820" cy="330" r="210" fill="url(#lamp)" opacity={neonGlow ? ".78" : ".48"} />
        )}

        <circle cx="270" cy="330" r="34" fill="var(--surface)" stroke="var(--hairline)" />
        <rect x="264" y="360" width="12" height="74" rx="6" fill="var(--surface)" stroke="var(--hairline)" />
        <ellipse cx="270" cy="438" rx="52" ry="10" fill="var(--ink)" opacity=".10" />
      </svg>
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_78%_20%,color-mix(in_srgb,var(--accent)_12%,transparent),transparent_42%)]" />
    </div>
  );
}
