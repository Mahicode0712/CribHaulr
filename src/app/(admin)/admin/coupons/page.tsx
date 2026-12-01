"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { AdminCouponRead } from "@/types/api.generated";

export default function AdminCouponsPage() {
  const [coupons, setCoupons] = useState<AdminCouponRead[]>([]);
  const [showNew, setShowNew] = useState(false);
  const [code, setCode] = useState("");
  const [type, setType] = useState<"flat" | "percent">("flat");
  const [value, setValue] = useState(100);
  const [minOrderInr, setMinOrderInr] = useState(499);

  const load = useCallback(async () => {
    setCoupons(await api.admin.listCoupons());
  }, []);

  useEffect(() => {
    let active = true;
    api.admin.listCoupons().then((data) => {
      if (active) setCoupons(data);
    });
    return () => { active = false; };
  }, []);

  const createCoupon = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.admin.createCoupon({
      code: code.toUpperCase(),
      type,
      value: type === "flat" ? value * 100 : value,
      min_order_paise: minOrderInr * 100,
      is_active: true,
    });
    setShowNew(false);
    setCode("");
    await load();
  };

  const toggle = async (c: AdminCouponRead) => {
    await api.admin.updateCoupon(c.id, { is_active: !c.is_active });
    await load();
  };

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-[11px] text-[#7D6B59]">Server-validated promo codes and campus discounts.</p>
        <button onClick={() => setShowNew(true)} className="h-9 rounded-[7px] bg-[#3B2A20] px-3.5 text-[11px] font-semibold text-[#FAF7F0]">
          + New coupon
        </button>
      </div>

      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
              <th className="px-4 font-medium">Code</th>
              <th className="px-3 font-medium">Discount</th>
              <th className="px-3 font-medium">Min Order</th>
              <th className="px-3 font-medium">Used</th>
              <th className="px-3 font-medium">Status</th>
              <th className="px-4 text-right font-medium">Action</th>
            </tr>
          </thead>
          <tbody>
            {coupons.map((c) => (
              <tr key={c.id} className="h-12 border-b border-[#F1ECE4] text-[10px] last:border-0">
                <td className="px-4 font-mono font-semibold">{c.code}</td>
                <td className="px-3">{c.type === "percent" ? `${c.value}%` : formatINR(Math.round(c.value / 100))}</td>
                <td className="px-3">{formatINR(Math.round(c.min_order_paise / 100))}</td>
                <td className="px-3 tabular-nums">{c.used_count}{c.usage_limit ? ` / ${c.usage_limit}` : ""}</td>
                <td className="px-3">{c.is_active ? "Active" : "Inactive"}</td>
                <td className="px-4 text-right">
                  <button onClick={() => toggle(c)} className="h-7 rounded-[5px] border border-[#E2D8C8] px-2.5 text-[9px] font-semibold">
                    {c.is_active ? "Disable" : "Enable"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showNew && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <form onSubmit={createCoupon} className="w-full max-w-sm rounded-[10px] border border-[#E2D8C8] bg-white p-5 shadow-lg">
            <h2 className="text-[14px] font-semibold">Create Coupon</h2>
            <div className="mt-4 space-y-3 text-[11px]">
              <label className="block"><span className="text-[#7D6B59]">Code</span><input required value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="CAMPUS50" className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Type</span>
                <select value={type} onChange={(e) => setType(e.target.value as typeof type)} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-2">
                  <option value="flat">Flat (INR)</option><option value="percent">Percent (%)</option>
                </select>
              </label>
              <label className="block"><span className="text-[#7D6B59]">Value ({type === "flat" ? "INR" : "%"})</span><input type="number" required value={value} onChange={(e) => setValue(Number(e.target.value))} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
              <label className="block"><span className="text-[#7D6B59]">Min Order (INR)</span><input type="number" required value={minOrderInr} onChange={(e) => setMinOrderInr(Number(e.target.value))} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3" /></label>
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
