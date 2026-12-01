"use client";

import Link from "next/link";
import { useAuth } from "@/context/AuthContext";

export default function AdminSettingsPage() {
  const { profile, session } = useAuth();

  return (
    <div className="mx-auto max-w-[820px] space-y-4 px-4 py-5 lg:px-6">
      <section className="rounded-[8px] border border-[#E2D8C8] bg-white p-5">
        <h2 className="text-[13px] font-semibold">Authenticated Admin Session</h2>
        <div className="mt-3 grid gap-2 text-[11px] text-[#694F40]">
          <p><strong>Name:</strong> {profile?.name || "—"}</p>
          <p><strong>Email:</strong> {session?.user?.email || "—"}</p>
          <p><strong>Role:</strong> <span className="uppercase">{profile?.role || "admin"}</span></p>
          <p><strong>Profile ID:</strong> <span className="font-mono text-[10px]">{profile?.id}</span></p>
        </div>
      </section>

      <section className="rounded-[8px] border border-[#E2D8C8] bg-white p-5">
        <h2 className="text-[13px] font-semibold">Storefront &amp; Checkout Defaults</h2>
        <div className="mt-3 grid gap-2 text-[11px] text-[#694F40]">
          <p>Free shipping threshold: ₹499 (₹49 flat below threshold)</p>
          <p>COD surcharge: ₹29 · COD order cap: ₹5,000</p>
          <p>Stock reservation window: 15 minutes (auto-released by background task)</p>
        </div>
        <div className="mt-4 flex gap-2">
          <Link href="/" className="inline-flex h-8 items-center rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]">
            Open Main Storefront
          </Link>
          <Link href="/account" className="inline-flex h-8 items-center rounded-[6px] border border-[#E2D8C8] px-3 text-[11px] font-medium">
            Student Account View
          </Link>
        </div>
      </section>
    </div>
  );
}
