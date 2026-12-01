"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import type { AdminOrderSummary } from "@/types/api.generated";

const STATUSES = ["all", "pending", "paid", "packed", "shipped", "delivered", "cancelled", "refunded"];

export default function AdminOrdersPage() {
  const [orders, setOrders] = useState<AdminOrderSummary[]>([]);
  const [statusFilter, setStatusFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [shipTarget, setShipTarget] = useState<AdminOrderSummary | null>(null);
  const [trackingId, setTrackingId] = useState("");
  const [courier, setCourier] = useState("Delhivery");

  useEffect(() => {
    let active = true;
    api.admin
      .listOrders({ status: statusFilter, search: search || undefined })
      .then((res) => {
        if (active) setOrders(res.items);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [search, statusFilter]);

  const changeStatus = async (orderId: string, status: string) => {
    setBusyId(orderId);
    try {
      const updated = await api.admin.updateOrderStatus(orderId, status);
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
    } finally {
      setBusyId(null);
    }
  };

  const submitShip = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!shipTarget || !trackingId.trim()) return;
    setBusyId(shipTarget.id);
    try {
      const updated = await api.admin.shipOrder(shipTarget.id, trackingId.trim(), courier.trim());
      setOrders((prev) => prev.map((o) => (o.id === shipTarget.id ? updated : o)));
      setShipTarget(null);
      setTrackingId("");
    } finally {
      setBusyId(null);
    }
  };

  const refund = async (orderId: string) => {
    setBusyId(orderId);
    try {
      const updated = await api.admin.refundOrder(orderId, "Admin refund issued", true);
      setOrders((prev) => prev.map((o) => (o.id === orderId ? updated : o)));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1 rounded-[7px] border border-[#E2D8C8] bg-white p-1">
          {STATUSES.map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`h-7 rounded-[5px] px-2.5 text-[10px] capitalize ${
                statusFilter === s ? "bg-[#3B2A20] text-[#FAF7F0]" : "text-[#6F5B4A] hover:bg-[#F6F1E8]"
              }`}
            >
              {s}
            </button>
          ))}
        </div>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search email, phone, tracking..."
          className="h-9 w-64 rounded-[7px] border border-[#E2D8C8] bg-white px-3 text-[11px] outline-none focus:border-[#3B2A20]"
        />
      </div>

      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[820px] border-collapse text-left">
            <thead>
              <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
                <th className="px-4 font-medium">Order</th>
                <th className="px-3 font-medium">Student &amp; Hostel</th>
                <th className="px-3 font-medium">Items</th>
                <th className="px-3 font-medium">Payment</th>
                <th className="px-3 font-medium">Status</th>
                <th className="px-3 font-medium">Total</th>
                <th className="px-4 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">Loading orders...</td></tr>
              ) : orders.length === 0 ? (
                <tr><td colSpan={7} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">No matching orders.</td></tr>
              ) : (
                orders.map((o) => (
                  <tr key={o.id} className="h-14 border-b border-[#F1ECE4] text-[10px] last:border-0">
                    <td className="px-4 font-mono font-semibold">
                      #{o.id.slice(0, 8).toUpperCase()}
                      {o.tracking_id && <span className="block text-[8px] font-normal text-[#7D6B59]">{o.courier}: {o.tracking_id}</span>}
                    </td>
                    <td className="px-3">
                      <span className="block font-medium">{o.customer_name}</span>
                      <span className="block text-[9px] text-[#8B7868]">{o.customer_location}</span>
                    </td>
                    <td className="px-3 tabular-nums">{o.item_count}</td>
                    <td className="px-3 uppercase">{o.payment_method}</td>
                    <td className="px-3">
                      <span className="rounded-full bg-[#EFEFEA] px-2 py-0.5 text-[9px] capitalize">{o.status}</span>
                    </td>
                    <td className="px-3 font-semibold tabular-nums">{formatINR(Math.round(o.total_paise / 100))}</td>
                    <td className="px-4 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        {o.status === "pending" && (
                          <button
                            disabled={busyId === o.id}
                            onClick={() => changeStatus(o.id, "packed")}
                            className="h-7 rounded-[5px] bg-[#3B2A20] px-2 text-[9px] font-semibold text-[#FAF7F0]"
                          >
                            {o.payment_method === "cod" ? "Confirm COD" : "Pack"}
                          </button>
                        )}
                        {(o.status === "paid" || o.status === "packed") && (
                          <button
                            disabled={busyId === o.id}
                            onClick={() => setShipTarget(o)}
                            className="h-7 rounded-[5px] border border-[#E2D8C8] bg-[#FDFCF9] px-2 text-[9px] font-semibold"
                          >
                            Ship
                          </button>
                        )}
                        {o.status === "shipped" && (
                          <button
                            disabled={busyId === o.id}
                            onClick={() => changeStatus(o.id, "delivered")}
                            className="h-7 rounded-[5px] bg-[#1F4A3D] px-2 text-[9px] font-semibold text-white"
                          >
                            Deliver
                          </button>
                        )}
                        {!["refunded", "cancelled"].includes(o.status) && (
                          <button
                            disabled={busyId === o.id}
                            onClick={() => refund(o.id)}
                            className="h-7 rounded-[5px] border border-[#ECC8C2] px-2 text-[9px] font-semibold text-[#A44A3E]"
                          >
                            Refund
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {shipTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 px-4">
          <form onSubmit={submitShip} className="w-full max-w-sm rounded-[10px] border border-[#E2D8C8] bg-white p-5 shadow-lg">
            <h2 className="text-[14px] font-semibold">Ship Order #{shipTarget.id.slice(0, 8).toUpperCase()}</h2>
            <div className="mt-4 space-y-3">
              <label className="block text-[11px]">
                <span className="text-[#7D6B59]">Courier</span>
                <input required value={courier} onChange={(e) => setCourier(e.target.value)} className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3 text-[12px]" />
              </label>
              <label className="block text-[11px]">
                <span className="text-[#7D6B59]">Tracking ID</span>
                <input required value={trackingId} onChange={(e) => setTrackingId(e.target.value)} placeholder="AWB-123456" className="mt-1 h-9 w-full rounded-[6px] border border-[#E2D8C8] px-3 text-[12px]" />
              </label>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setShipTarget(null)} className="h-8 rounded-[6px] border border-[#E2D8C8] px-3 text-[11px]">Cancel</button>
              <button type="submit" className="h-8 rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]">Mark Shipped</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
