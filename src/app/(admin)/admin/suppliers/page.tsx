"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { AdminInventoryItem } from "@/types/api.generated";

export default function AdminSuppliersPage() {
  const [lowItems, setLowItems] = useState<AdminInventoryItem[]>([]);

  useEffect(() => {
    api.admin
      .listInventory({ limit: 100 })
      .then((res) => setLowItems(res.items.filter((i) => i.available <= i.low_stock_threshold)))
      .catch(() => null);
  }, []);

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-[11px] text-[#7D6B59]">Items at or below low-stock threshold requiring supplier restock.</p>
        <Link href="/admin/inventory" className="h-8 inline-flex items-center rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]">
          Open Inventory Adjustments
        </Link>
      </div>
      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
              <th className="px-4 font-medium">SKU</th>
              <th className="px-3 font-medium">Product</th>
              <th className="px-3 font-medium">Available</th>
              <th className="px-4 text-right font-medium">Threshold</th>
            </tr>
          </thead>
          <tbody>
            {lowItems.length === 0 ? (
              <tr><td colSpan={4} className="px-4 py-8 text-center text-[11px] text-[#35715B]">All SKUs are above restock threshold.</td></tr>
            ) : (
              lowItems.map((item) => (
                <tr key={item.id} className="h-12 border-b border-[#F1ECE4] text-[10px] last:border-0">
                  <td className="px-4 font-mono">{item.sku}</td>
                  <td className="px-3 font-medium">{item.name}</td>
                  <td className="px-3 font-semibold text-[#A44A3E]">{item.available}</td>
                  <td className="px-4 text-right">{item.low_stock_threshold}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
