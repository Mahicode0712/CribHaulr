"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { AdminInventoryItem } from "@/types/api.generated";

export default function AdminInventoryPage() {
  const [items, setItems] = useState<AdminInventoryItem[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [adjusting, setAdjusting] = useState<AdminInventoryItem | null>(null);
  const [qtyChange, setQtyChange] = useState(10);
  const [type, setType] = useState<"restock" | "return" | "damage" | "loss" | "correction">("restock");
  const [reason, setReason] = useState("Supplier restock");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.admin.listInventory({ search: search || undefined });
      setItems(res.items);
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    let active = true;
    api.admin
      .listInventory({ search: search || undefined })
      .then((res) => {
        if (active) setItems(res.items);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [search]);

  const submitAdjustment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!adjusting || qtyChange === 0) return;
    await api.admin.adjustInventory(adjusting.id, {
      qty_change: qtyChange,
      type,
      reason,
    });
    setAdjusting(null);
    await load();
  };

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex items-center justify-between gap-3">
        <p className="text-[11px] text-[#7D6B59]">Atomic stock levels with active 15-minute checkout reservations.</p>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search SKU or name..."
          className="h-9 w-64 rounded-[7px] border border-[#E2D8C8] bg-white px-3 text-[11px]"
        />
      </div>

      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-left">
            <thead>
              <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
                <th className="px-4 font-medium">SKU</th>
                <th className="px-3 font-medium">Product</th>
                <th className="px-3 font-medium">Category</th>
                <th className="px-3 font-medium">Price</th>
                <th className="px-3 font-medium">Stock</th>
                <th className="px-3 font-medium">Reserved</th>
                <th className="px-3 font-medium">Available</th>
                <th className="px-4 text-right font-medium">Adjust</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">Loading inventory...</td></tr>
              ) : (
                items.map((item) => {
                  const low = item.available <= item.low_stock_threshold;
                  return (
                    <tr key={item.id} className="h-12 border-b border-[#F1ECE4] text-[10px] last:border-0">
                      <td className="px-4 font-mono text-[9px] text-[#7D6B59]">{item.sku}</td>
                      <td className="px-3 font-medium">{item.name}</td>
                      <td className="px-3">{item.category}</td>
                      <td className="px-3 tabular-nums">
                        {item.price_paise !== null && item.price_paise !== undefined
                          ? formatINR(Math.round(item.price_paise / 100))
                          : "Hidden"}
                      </td>
                      <td className="px-3 tabular-nums">{item.stock}</td>
                      <td className="px-3 tabular-nums">{item.reserved}</td>
                      <td className="px-3">
                        <span className={`rounded-full px-2 py-0.5 text-[9px] font-semibold tabular-nums ${low ? "bg-[#FBEAE6] text-[#A44A3E]" : "bg-[#EDF5EF] text-[#35715B]"}`}>
                          {item.available}
                        </span>
                      </td>
                      <td className="px-4 text-right">
                        <button
                          onClick={() => { setAdjusting(item); setQtyChange(10); }}
                          className="h-7 rounded-[5px] border border-[#E2D8C8] px-2.5 text-[9px] font-semibold hover:bg-[#F5F0E7]"
                        >
                          Adjust
                        </button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {adjusting && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <form onSubmit={submitAdjustment} className="w-full max-w-sm rounded-[10px] border border-[#E2D8C8] bg-white p-5 shadow-lg">
            <h2 className="text-[14px] font-semibold">Adjust Stock · {adjusting.name}</h2>
            <div className="mt-4 space-y-3">
              <label className="block text-[11px]">
                <span className="text-[#7D6B59]">Movement type</span>
                <select value={type} onChange={(e) => setType(e.target.value as typeof type)} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-2 text-[12px]">
                  <option value="restock">Restock (+)</option>
                  <option value="return">Customer return (+)</option>
                  <option value="correction">Inventory correction (+/-)</option>
                  <option value="damage">Damaged (-)</option>
                  <option value="loss">Lost (-)</option>
                </select>
              </label>
              <label className="block text-[11px]">
                <span className="text-[#7D6B59]">Quantity change</span>
                <input type="number" required value={qtyChange} onChange={(e) => setQtyChange(Number(e.target.value))} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3 text-[12px]" />
              </label>
              <label className="block text-[11px]">
                <span className="text-[#7D6B59]">Reason</span>
                <input required value={reason} onChange={(e) => setReason(e.target.value)} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3 text-[12px]" />
              </label>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setAdjusting(null)} className="h-8 rounded-[6px] border border-[#E2D8C8] px-3 text-[11px]">Cancel</button>
              <button type="submit" className="h-8 rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]">Save adjustment</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
