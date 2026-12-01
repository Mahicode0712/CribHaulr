"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { AdminStatsRead } from "@/types/api.generated";

export default function AdminInsightsPage() {
  const [stats, setStats] = useState<AdminStatsRead | null>(null);

  useEffect(() => {
    api.admin.getStats().then(setStats).catch(() => null);
  }, []);

  if (!stats) {
    return <div className="mx-auto max-w-[1180px] px-4 py-6 text-[11px] text-[#7D6B59]">Loading insights...</div>;
  }

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="grid gap-3 md:grid-cols-3">
        <article className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
          <p className="text-[10px] text-[#74614F]">Box Share Rate</p>
          <p className="mt-2 text-[26px] font-semibold tabular-nums">{stats.share_rate_percent}%</p>
          <p className="mt-1 text-[9px] text-[#9A8977]">{stats.shared_boxes} of {stats.total_boxes} boxes shared as story cards</p>
        </article>
        <article className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
          <p className="text-[10px] text-[#74614F]">Average Box Size</p>
          <p className="mt-2 text-[26px] font-semibold tabular-nums">{stats.avg_box_size} items</p>
          <p className="mt-1 text-[9px] text-[#9A8977]">Target starter box is 4–5 essentials</p>
        </article>
        <article className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
          <p className="text-[10px] text-[#74614F]">Average Order Value</p>
          <p className="mt-2 text-[26px] font-semibold tabular-nums">{formatINR(Math.round(stats.aov_paise / 100))}</p>
          <p className="mt-1 text-[9px] text-[#9A8977]">Across {Object.values(stats.orders_by_status).reduce((a, b) => a + b, 0)} total orders</p>
        </article>
      </div>
    </div>
  );
}
