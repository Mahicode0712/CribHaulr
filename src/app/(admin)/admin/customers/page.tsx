"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { AdminCustomerRead } from "@/types/api.generated";

export default function AdminCustomersPage() {
  const [customers, setCustomers] = useState<AdminCustomerRead[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.admin
      .listCustomers()
      .then(setCustomers)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <p className="mb-4 text-[11px] text-[#7D6B59]">Registered student profiles, roles, referrals, and order totals.</p>
      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
              <th className="px-4 font-medium">Name</th>
              <th className="px-3 font-medium">College</th>
              <th className="px-3 font-medium">Role</th>
              <th className="px-3 font-medium">Referral Code</th>
              <th className="px-3 font-medium">Orders</th>
              <th className="px-4 text-right font-medium">Total Spent</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">Loading customers...</td></tr>
            ) : customers.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">No customers yet.</td></tr>
            ) : (
              customers.map((c) => (
                <tr key={c.id} className="h-12 border-b border-[#F1ECE4] text-[10px] last:border-0">
                  <td className="px-4 font-medium">
                    {c.name || "Unnamed"}
                    {c.phone && <span className="block text-[8px] text-[#9A8977]">{c.phone}</span>}
                  </td>
                  <td className="px-3">{c.college || "—"}</td>
                  <td className="px-3"><span className="rounded-full bg-[#EFEFEA] px-2 py-0.5 text-[9px] uppercase">{c.role}</span></td>
                  <td className="px-3 font-mono text-[9px]">{c.referral_code || "—"}</td>
                  <td className="px-3 tabular-nums">{c.order_count}</td>
                  <td className="px-4 text-right font-semibold tabular-nums">{formatINR(Math.round(c.total_spent_paise / 100))}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
