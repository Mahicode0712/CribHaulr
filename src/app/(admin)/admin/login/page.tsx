"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, Lock, Mail, ShieldAlert, ShieldCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { isSupabaseConfigured } from "@/lib/supabase";

export default function AdminLoginPage() {
  const router = useRouter();
  const { signIn, signOut, isAuthenticated, isAdmin, profile, session } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const supabaseReady = isSupabaseConfigured();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const me = await signIn(email, password);
      if (!me || !["admin", "staff", "manager", "owner"].includes(me.role)) {
        setError(
          `Signed in as "${me?.role || "customer"}". Admin, staff, manager, or owner role is required.`
        );
        return;
      }
      router.push("/admin");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Admin sign-in failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-10 flex items-center justify-center bg-[#F7F2E9] px-4 text-[#3B2A20]" style={{ fontFamily: "Inter, system-ui, sans-serif" }}>
      <div className="w-full max-w-[420px] rounded-[12px] border border-[#E2D8C8] bg-white p-7 shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-[6px] bg-[#3B2A20] text-[11px] font-bold text-[#FAF7F0]">
              C
            </span>
            <span className="text-[13px] font-semibold">cribhaulr admin</span>
          </div>
          <Link
            href="/"
            className="inline-flex items-center gap-1 text-[11px] font-medium text-[#7B5E4A] hover:text-[#3B2A20]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Storefront
          </Link>
        </div>

        <h1 className="mt-6 text-[20px] font-semibold tracking-tight">Admin portal sign in</h1>
        <p className="mt-1 text-[12px] text-[#7D6B59]">
          Sign in with your store staff, manager, or owner Supabase credentials.
        </p>

        {!supabaseReady && (
          <div className="mt-4 rounded-[8px] border border-[#E8DEC9] bg-[#FAF7F0] p-3 text-[11px] text-[#694F40]">
            Supabase env keys are missing. Configure <code className="font-mono">NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
            <code className="font-mono">NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY</code> to authenticate admins.
          </div>
        )}

        {isAuthenticated && isAdmin && (
          <div className="mt-5 rounded-[8px] border border-[#CDE1D6] bg-[#EDF5EF] p-3.5 text-[12px] text-[#285A47]">
            <p className="font-semibold">Already signed in as {profile?.name || session?.user?.email}</p>
            <p className="mt-0.5 text-[11px]">Role: {profile?.role}</p>
            <button
              type="button"
              onClick={() => router.push("/admin")}
              className="mt-3 h-8 rounded-[6px] bg-[#3B2A20] px-3 text-[11px] font-semibold text-[#FAF7F0]"
            >
              Continue to Dashboard →
            </button>
          </div>
        )}

        {isAuthenticated && !isAdmin && (
          <div className="mt-5 rounded-[8px] border border-[#ECC8C2] bg-[#FBEAE6] p-3.5 text-[12px] text-[#9A3B2F]">
            <div className="flex items-center gap-1.5 font-semibold">
              <ShieldAlert className="h-4 w-4" />
              <span>Customer account signed in</span>
            </div>
            <p className="mt-1 text-[11px]">
              {session?.user?.email} has role <strong>{profile?.role || "customer"}</strong>. Sign out and use an admin account.
            </p>
            <button
              type="button"
              onClick={() => signOut()}
              className="mt-2.5 h-8 rounded-[6px] border border-[#D8A59D] bg-white px-3 text-[11px] font-semibold text-[#9A3B2F]"
            >
              Sign out
            </button>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-3.5">
          <label className="block">
            <span className="text-[11px] font-medium text-[#6F5B4A]">Work email</span>
            <div className="relative mt-1">
              <Mail className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#9A8977]" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@cribhaulr.in"
                className="h-9 w-full rounded-[7px] border border-[#E2D8C8] bg-[#FDFCF9] pl-8 pr-3 text-[12px] outline-none focus:border-[#3B2A20]"
              />
            </div>
          </label>

          <label className="block">
            <span className="text-[11px] font-medium text-[#6F5B4A]">Password</span>
            <div className="relative mt-1">
              <Lock className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#9A8977]" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="h-9 w-full rounded-[7px] border border-[#E2D8C8] bg-[#FDFCF9] pl-8 pr-3 text-[12px] outline-none focus:border-[#3B2A20]"
              />
            </div>
          </label>

          {error && (
            <p role="alert" className="rounded-[7px] border border-[#ECC8C2] bg-[#FBEAE6] px-3 py-2 text-[11px] text-[#9A3B2F]">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="flex h-10 w-full items-center justify-center gap-2 rounded-[7px] bg-[#3B2A20] text-[12px] font-semibold text-[#FAF7F0] hover:bg-[#2B1F18] disabled:opacity-60"
          >
            <ShieldCheck className="h-4 w-4" />
            <span>{loading ? "Verifying..." : "Sign in to Admin"}</span>
          </button>
        </form>

        <div className="mt-5 flex items-center justify-between border-t border-[#EEE7DB] pt-4 text-[11px] text-[#8B7868]">
          <Link href="/login" className="hover:text-[#3B2A20]">
            Student login →
          </Link>
          <span>RBAC protected</span>
        </div>
      </div>
    </div>
  );
}
