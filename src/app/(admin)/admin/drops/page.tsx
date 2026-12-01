"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { DropRead } from "@/types/api.generated";

export default function AdminDropsPage() {
  const [drops, setDrops] = useState<DropRead[]>([]);
  const [showNew, setShowNew] = useState(false);
  const [slug, setSlug] = useState("");
  const [title, setTitle] = useState("");
  const [vibeId, setVibeId] = useState("cozy");

  const load = useCallback(async () => {
    const data = await api.admin.listDrops();
    setDrops(data);
  }, []);

  useEffect(() => {
    let active = true;
    api.admin.listDrops().then((data) => {
      if (active) setDrops(data);
    });
    return () => { active = false; };
  }, []);

  const createDrop = async (e: React.FormEvent) => {
    e.preventDefault();
    const now = new Date();
    const ends = new Date(now.getTime() + 72 * 3600 * 1000);
    await api.admin.createDrop({
      slug,
      title,
      vibe_id: vibeId,
      starts_at: now.toISOString(),
      ends_at: ends.toISOString(),
      is_active: true,
      items: [],
    });
    setShowNew(false);
    setSlug("");
    setTitle("");
    await load();
  };

  const toggle = async (drop: DropRead) => {
    await api.admin.updateDrop(drop.id, { is_active: !drop.is_active });
    await load();
  };

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-[11px] text-[#7D6B59]">Timed seasonal releases with atomic drop stock.</p>
        <button onClick={() => setShowNew(true)} className="h-9 rounded-[7px] bg-[#3B2A20] px-3.5 text-[11px] font-semibold text-[#FAF7F0]">
          + Create drop
        </button>
      </div>

      <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        {drops.map((d) => (
          <article key={d.id} className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-mono text-[9px] text-[#9A8977]">{d.slug}</p>
                <h2 className="mt-1 text-[13px] font-semibold">{d.title}</h2>
              </div>
              <span className="rounded-full bg-[#EFE2C9] px-2 py-0.5 text-[9px] font-semibold capitalize">{d.status}</span>
            </div>
            <p className="mt-2 text-[10px] text-[#7D6B59]">{d.items.length} products attached</p>
            <button onClick={() => toggle(d)} className="mt-4 h-7 rounded-[5px] border border-[#E2D8C8] px-2.5 text-[9px] font-semibold">
              {d.is_active ? "Pause drop" : "Activate drop"}
            </button>
          </article>
        ))}
      </div>

      {showNew && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <form onSubmit={createDrop} className="w-full max-w-sm rounded-[10px] border border-[#E2D8C8] bg-white p-5 shadow-lg">
            <h2 className="text-[14px] font-semibold">New Seasonal Drop</h2>
            <div className="mt-4 space-y-3 text-[11px]">
              <label className="block"><span className="text-[#7D6B59]">Slug</span><input required value={slug} onChange={(e) => setSlug(e.target.value)} placeholder="endsem-survival" className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Title</span><input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Endsem Survival Kit" className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Vibe</span>
                <select value={vibeId} onChange={(e) => setVibeId(e.target.value)} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-2">
                  <option value="cozy">Cozy</option><option value="dark-academia">Dark Academia</option><option value="minimalist">Minimalist</option><option value="kawaii">Kawaii</option><option value="neon-gamer">Neon Gamer</option>
                </select>
              </label>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setShowNew(false)} className="h-8 rounded-[6px] border border-[#E2D8C8] px-3 text-[11px]">Cancel</button>
              <button type="submit" className="h-8 rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]">Create</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
