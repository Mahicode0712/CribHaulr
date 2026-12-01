"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { AdminAuditLogRead } from "@/types/api.generated";

export default function AdminReportsPage() {
  const [logs, setLogs] = useState<AdminAuditLogRead[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.admin
      .listAuditLogs()
      .then(setLogs)
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-[1180px] px-4 py-5 lg:px-6">
      <p className="mb-4 text-[11px] text-[#7D6B59]">Immutable admin audit trail for every catalogue, inventory, and order action.</p>
      <div className="overflow-hidden rounded-[8px] border border-[#E2D8C8] bg-white">
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="h-9 border-b border-[#EEE7DB] text-[9px] uppercase tracking-[0.08em] text-[#9A8977]">
              <th className="px-4 font-medium">Action</th>
              <th className="px-3 font-medium">Resource</th>
              <th className="px-3 font-medium">IP</th>
              <th className="px-3 font-medium">Summary</th>
              <th className="px-4 text-right font-medium">Timestamp</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">Loading audit logs...</td></tr>
            ) : logs.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-[11px] text-[#9A8977]">No audit events recorded yet.</td></tr>
            ) : (
              logs.map((log) => (
                <tr key={log.id} className="h-12 border-b border-[#F1ECE4] text-[10px] last:border-0">
                  <td className="px-4 font-mono font-semibold">{log.action}</td>
                  <td className="px-3">{log.resource_type} {log.resource_id ? `(${log.resource_id.slice(0, 8)})` : ""}</td>
                  <td className="px-3 font-mono text-[9px] text-[#7D6B59]">{log.ip_address || "—"}</td>
                  <td className="px-3 max-w-xs truncate font-mono text-[9px] text-[#7D6B59]">
                    {log.after_state ? JSON.stringify(log.after_state) : "—"}
                  </td>
                  <td className="px-4 text-right text-[9px] text-[#7D6B59]">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
