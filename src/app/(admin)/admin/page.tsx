"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { AdminStatsRead, DailyRevenuePoint } from "@/types/api.generated";

const VIBE_COLORS: Record<string, string> = {
  cozy: "#B84E10",
  kawaii: "#DFA2A2",
  "dark-academia": "#7A4A54",
  "neon-gamer": "#3FA88A",
  minimalist: "#7C7468",
};

function RevenueChart({ series }: { series: DailyRevenuePoint[] }) {
  if (!series.length) {
    return (
      <div className="flex h-[220px] items-center justify-center text-[11px] text-[#9A8977]">
        No revenue data yet.
      </div>
    );
  }
  const maxRev = Math.max(100, ...series.map((p) => p.revenue_paise));
  const width = 780;
  const step = series.length > 1 ? width / (series.length - 1) : width;
  const coords = series.map((pt, idx) => {
    const x = 10 + idx * step;
    const y = 225 - Math.round((pt.revenue_paise / maxRev) * 185);
    return `${x},${y}`;
  });
  const last = coords[coords.length - 1].split(",");

  return (
    <svg viewBox="0 0 800 260" className="h-[245px] w-full" role="img" aria-label="Revenue trend">
      {[40, 88, 136, 184, 232].map((y) => (
        <line key={y} x1="10" y1={y} x2="790" y2={y} stroke="#EEE8DE" strokeWidth="1" />
      ))}
      <polyline
        points={coords.join(" ")}
        fill="none"
        stroke="#B84E10"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx={last[0]} cy={last[1]} r="4" fill="#fff" stroke="#B84E10" strokeWidth="2" />
    </svg>
  );
}

export default function AdminOverview() {
  const [period, setPeriod] = useState("14 days");
  const [stats, setStats] = useState<AdminStatsRead | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    api.admin
      .getStats()
      .then((data) => {
        if (mounted) {
          setStats(data);
          setError(null);
        }
      })
      .catch((cause) => {
        if (mounted) {
          setError(cause instanceof Error ? cause.message : "Could not load admin metrics");
        }
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="mx-auto max-w-[1180px] px-4 py-6 text-[12px] text-[#7D6B59] lg:px-6">
        Loading live store analytics...
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="mx-auto max-w-[1180px] px-4 py-6 lg:px-6">
        <div className="rounded-[8px] border border-[#ECC8C2] bg-[#FBEAE6] p-4 text-[12px] text-[#9A3B2F]">
          {error || "Unable to load store stats."}
        </div>
      </div>
    );
  }

  const kpis = [
    { label: "Today's orders", value: String(stats.today_orders), sub: "Live today", tone: "green" },
    { label: "Revenue today", value: formatINR(Math.round(stats.today_revenue_paise / 100)), sub: `Gross ${formatINR(Math.round(stats.total_revenue_paise / 100))}`, tone: "green" },
    { label: "Average order value", value: formatINR(Math.round(stats.aov_paise / 100)), sub: `Avg box ${stats.avg_box_size} items`, tone: "green" },
    { label: "Pending orders", value: String(stats.pending_orders), sub: `${stats.cod_pending_orders} COD to confirm`, tone: stats.pending_orders > 0 ? "red" : "green" },
    { label: "Low-stock items", value: String(stats.low_stock_count), sub: "Restock soon", tone: stats.low_stock_count > 0 ? "red" : "green" },
    { label: "Out-of-stock items", value: String(stats.out_of_stock_count), sub: `Share rate ${stats.share_rate_percent}%`, tone: stats.out_of_stock_count > 0 ? "red" : "green" },
  ];

  const statusOrder = [
    ["pending", "Pending", "#D58A35"],
    ["paid", "Paid", "#B84E10"],
    ["packed", "Packed", "#687E78"],
    ["shipped", "Shipped", "#3D5E55"],
    ["delivered", "Delivered", "#1F4A3D"],
    ["cancelled", "Cancelled", "#B64B43"],
  ] as const;

  const maxStatusCount = Math.max(
    1,
    ...statusOrder.map(([key]) => stats.orders_by_status[key] || 0)
  );
  const maxProductUnits = Math.max(
    1,
    ...(stats.top_products.map((p) => p.units_sold) || [1])
  );

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-1 rounded-[7px] border border-[#E2D8C8] bg-white p-1">
          {["Today", "7 days", "14 days"].map((item) => (
            <button
              key={item}
              onClick={() => setPeriod(item)}
              className={`h-7 rounded-[5px] px-3 text-[10px] ${
                period === item ? "bg-[#3B2A20] text-[#FAF7F0]" : "text-[#6F5B4A] hover:bg-[#F6F1E8]"
              }`}
            >
              {item}
            </button>
          ))}
        </div>
        <p className="hidden text-[9px] text-[#9A8977] md:block">
          Live database metrics · {stats.total_boxes} boxes created ({stats.shared_boxes} shared)
        </p>
      </div>

      <section className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" aria-label="Key metrics">
        {kpis.map((kpi) => (
          <article key={kpi.label} className="min-h-[82px] rounded-[8px] border border-[#E2D8C8] bg-white px-3.5 py-3.5">
            <p className="text-[10px] text-[#74614F]">{kpi.label}</p>
            <p className="mt-1.5 text-[20px] font-semibold leading-none tabular-nums">{kpi.value}</p>
            <p className={`mt-2 text-[8px] ${kpi.tone === "red" ? "text-[#B64B43]" : "text-[#35715B]"}`}>{kpi.sub}</p>
          </article>
        ))}
      </section>

      <section className="mt-3 grid gap-3 lg:grid-cols-[1.65fr_0.7fr]">
        <article className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
          <div className="mb-1 flex items-start justify-between">
            <div>
              <p className="text-[10px] font-semibold">Revenue trend</p>
              <p className="text-[8px] text-[#9A8977]">Daily gross, in rupees</p>
            </div>
            <div className="flex items-end gap-2">
              <p className="text-[18px] font-semibold tabular-nums">
                {formatINR(Math.round(stats.total_revenue_paise / 100))}
              </p>
            </div>
          </div>
          <RevenueChart
            series={period === "7 days" ? stats.daily_series.slice(-7) : period === "Today" ? stats.daily_series.slice(-1) : stats.daily_series}
          />
        </article>

        <article className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
          <div className="flex h-11 items-center justify-between border-b border-[#EEE7DB] px-4">
            <p className="text-[10px] font-semibold">Needs attention</p>
            <span className="rounded-full bg-[#FBEAE6] px-2 py-1 text-[8px] font-semibold text-[#A44A3E]">
              {stats.alerts.length} open
            </span>
          </div>
          <div>
            {stats.alerts.length === 0 ? (
              <p className="p-4 text-[10px] text-[#7D6B59]">All systems clear. No urgent alerts.</p>
            ) : (
              stats.alerts.map((alert) => (
                <Link
                  key={alert.title}
                  href={alert.href}
                  className="grid min-h-[56px] w-full grid-cols-[14px_1fr_auto] items-start gap-2 border-b border-[#F1ECE3] px-3 py-3 text-left last:border-0 hover:bg-[#FBF9F5]"
                >
                  <span className="mt-1 h-1.5 w-1.5 rounded-full bg-[#C46A45]" />
                  <span>
                    <span className="block text-[9px] font-semibold leading-4">{alert.title}</span>
                    <span className="block text-[8px] leading-3 text-[#9A8977]">{alert.detail}</span>
                  </span>
                  <span className="text-[8px] font-semibold text-[#B84E10]">Open</span>
                </Link>
              ))
            )}
          </div>
        </article>
      </section>

      <section className="mt-3 grid gap-3 md:grid-cols-2">
        <article className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
          <p className="mb-4 text-[10px] font-semibold">Orders by status</p>
          {statusOrder.map(([key, label, color]) => {
            const count = stats.orders_by_status[key] || 0;
            return (
              <div key={key} className="grid grid-cols-[70px_1fr_24px] items-center gap-2 py-1.5 text-[9px]">
                <span className="flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />{label}</span>
                <div className="h-1.5 overflow-hidden rounded-full bg-[#F1ECE4]">
                  <div className="h-full rounded-full" style={{ width: `${Math.round((count / maxStatusCount) * 100)}%`, background: color }} />
                </div>
                <span className="text-right tabular-nums">{count}</span>
              </div>
            );
          })}
        </article>

        <article className="rounded-[8px] border border-[#E2D8C8] bg-white p-4">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-[10px] font-semibold">Top products</p>
            <p className="text-[8px] text-[#9A8977]">Units sold</p>
          </div>
          {stats.top_products.length === 0 ? (
            <p className="text-[10px] text-[#7D6B59]">No product sales recorded yet.</p>
          ) : (
            stats.top_products.map((prod) => (
              <div key={prod.name} className="grid grid-cols-[1fr_64px] items-center gap-3 py-1.5 text-[9px]">
                <span className="truncate">{prod.name}</span>
                <div className="flex items-center gap-2">
                  <div className="h-1.5 flex-1 rounded-full bg-[#F1ECE4]">
                    <div className="h-full rounded-full bg-[#3B2A20]" style={{ width: `${Math.round((prod.units_sold / maxProductUnits) * 100)}%` }} />
                  </div>
                  <span className="w-6 text-right tabular-nums">{prod.units_sold}</span>
                </div>
              </div>
            ))
          )}
        </article>
      </section>

      <section className="mt-3 rounded-[8px] border border-[#E2D8C8] bg-white p-4">
        <div className="mb-3 flex items-center justify-between">
          <p className="text-[10px] font-semibold">Boxes by vibe</p>
          <p className="text-[8px] text-[#9A8977]">Share of curated boxes</p>
        </div>
        {stats.top_vibes.length === 0 ? (
          <p className="text-[10px] text-[#7D6B59]">No boxes created yet.</p>
        ) : (
          stats.top_vibes.map((item) => {
            const color = VIBE_COLORS[item.vibe] || "#B84E10";
            return (
              <div key={item.vibe} className="grid grid-cols-[110px_1fr_34px] items-center gap-3 py-2 text-[9px]">
                <span className="flex items-center gap-2 capitalize"><span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />{item.vibe.replace("-", " ")}</span>
                <div className="h-1.5 overflow-hidden rounded-full bg-[#F1ECE4]">
                  <div className="h-full rounded-full" style={{ width: `${item.share_percent}%`, background: color }} />
                </div>
                <span className="text-right tabular-nums">{item.share_percent}%</span>
              </div>
            );
          })
        )}
      </section>

      <section className="mt-3 overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <div className="flex h-12 items-center justify-between px-4">
          <p className="text-[10px] font-semibold">Recent orders</p>
          <Link href="/admin/orders" className="text-[9px] font-semibold text-[#B84E10] hover:underline">
            View all orders →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[700px] border-collapse text-left">
            <thead>
              <tr className="h-8 border-y border-[#EEE7DB] text-[8px] uppercase tracking-[0.08em] text-[#9A8977]">
                <th className="px-4 font-medium">Order</th>
                <th className="px-3 font-medium">Customer</th>
                <th className="px-3 font-medium">Items</th>
                <th className="px-3 font-medium">Payment</th>
                <th className="px-3 font-medium">Status</th>
                <th className="px-4 text-right font-medium">Total</th>
              </tr>
            </thead>
            <tbody>
              {stats.recent_orders.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-[10px] text-[#9A8977]">
                    No orders yet.
                  </td>
                </tr>
              ) : (
                stats.recent_orders.map((order) => {
                  const statusClass =
                    order.status === "paid" ? "bg-[#EDF5EF] text-[#35715B]" :
                    order.status === "pending" ? "bg-[#FBEAE6] text-[#A44A3E]" :
                    order.status === "shipped" ? "bg-[#EAF0F0] text-[#3D5E55]" :
                    "bg-[#EFEFEA] text-[#6D684F]";
                  return (
                    <tr key={order.id} className="h-12 border-b border-[#F1ECE4] text-[9px] last:border-0 hover:bg-[#FBF9F5]">
                      <td className="px-4 font-mono font-semibold">#{order.id.slice(0, 8).toUpperCase()}</td>
                      <td className="px-3">
                        <span className="block">{order.customer_name}</span>
                        <span className="block text-[8px] text-[#9A8977]">{order.customer_location}</span>
                      </td>
                      <td className="px-3 tabular-nums">{order.item_count}</td>
                      <td className="px-3 uppercase">{order.payment_method}</td>
                      <td className="px-3"><span className={`rounded-full px-2 py-1 text-[8px] capitalize ${statusClass}`}>{order.status}</span></td>
                      <td className="px-4 text-right font-semibold tabular-nums">{formatINR(Math.round(order.total_paise / 100))}</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
