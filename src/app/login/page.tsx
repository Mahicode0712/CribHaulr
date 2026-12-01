"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, Lock, Mail, ShieldCheck, Sparkles, User } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { isSupabaseConfigured } from "@/lib/supabase";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = searchParams.get("next") || "/account";
  const { signIn, signUp } = useAuth();

  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [college, setCollege] = useState("");
  const [referralCode, setReferralCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const supabaseReady = isSupabaseConfigured();

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setNotice(null);
    setLoading(true);
    try {
      if (mode === "signin") {
        const profile = await signIn(email, password);
        if (profile && ["admin", "staff", "manager", "owner"].includes(profile.role) && nextPath === "/admin") {
          router.push("/admin");
        } else {
          router.push(nextPath);
        }
      } else {
        const res = await signUp({
          email,
          password,
          name,
          phone,
          college,
          referralCode,
        });
        if (res.needsEmailConfirmation) {
          setNotice("Check your inbox to verify your email, then sign in.");
          setMode("signin");
        } else {
          router.push(nextPath);
        }
      }
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-md px-4 py-12 sm:py-16">
      <div className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-6 shadow-[var(--shadow-md)] sm:p-8">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.08em] text-muted">
          <Sparkles className="h-3.5 w-3.5 text-primary" />
          <span>Student Account</span>
        </div>
        <h1 className="mt-2 font-display text-3xl leading-tight">
          {mode === "signin" ? "Welcome back." : "Claim your dorm box."}
        </h1>
        <p className="mt-2 text-sm text-muted">
          {mode === "signin"
            ? "Sign in to sync saved boxes, track hostel deliveries, and unlock referral perks."
            : "Create your CribHaulr account to save room vibes and attach guest boxes."}
        </p>

        {!supabaseReady && (
          <div className="mt-4 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-[var(--bg)] p-3 text-xs text-muted">
            Configure <code className="font-mono">NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
            <code className="font-mono">NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY</code> in{" "}
            <code className="font-mono">.env</code> to enable live Supabase login.
          </div>
        )}

        <div className="mt-6 grid grid-cols-2 gap-1 rounded-[var(--radius-md)] border border-[var(--hairline)] p-1">
          {(["signin", "signup"] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => {
                setMode(tab);
                setError(null);
              }}
              className={`h-9 rounded-[var(--radius-sm)] text-xs font-semibold transition-colors ${
                mode === tab ? "bg-primary text-on-primary" : "text-muted hover:text-ink"
              }`}
            >
              {tab === "signin" ? "Sign in" : "Create account"}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {mode === "signup" && (
            <>
              <label className="grid gap-1.5 text-sm">
                <span>Full name</span>
                <div className="relative">
                  <User className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                  <Input
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Ananya Rao"
                    className="pl-9"
                  />
                </div>
              </label>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="grid gap-1.5 text-sm">
                  <span>Mobile</span>
                  <Input
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="9876543210"
                    inputMode="numeric"
                  />
                </label>
                <label className="grid gap-1.5 text-sm">
                  <span>College</span>
                  <Input
                    value={college}
                    onChange={(e) => setCollege(e.target.value)}
                    placeholder="IIT Delhi"
                  />
                </label>
              </div>
            </>
          )}

          <label className="grid gap-1.5 text-sm">
            <span>Email</span>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
              <Input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@college.edu.in"
                className="pl-9"
              />
            </div>
          </label>

          <label className="grid gap-1.5 text-sm">
            <span>Password</span>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
              <Input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="pl-9"
              />
            </div>
          </label>

          {mode === "signup" && (
            <label className="grid gap-1.5 text-sm">
              <span>Referral code (optional)</span>
              <Input
                value={referralCode}
                onChange={(e) => setReferralCode(e.target.value.toUpperCase())}
                placeholder="CRIB9A2F"
              />
            </label>
          )}

          {error && (
            <p role="alert" className="rounded-[var(--radius-md)] border border-[var(--hairline)] bg-primary/10 px-3 py-2 text-xs font-medium text-primary">
              {error}
            </p>
          )}
          {notice && (
            <p className="rounded-[var(--radius-md)] border border-[var(--hairline)] bg-[var(--bg)] px-3 py-2 text-xs font-medium text-ink">
              {notice}
            </p>
          )}

          <Button type="submit" size="lg" className="w-full" isLoading={loading} disabled={loading}>
            <span>{mode === "signin" ? "Sign in" : "Create account"}</span>
            <ArrowRight className="ml-2 h-4 w-4" />
          </Button>
        </form>

        <div className="mt-6 flex items-center justify-between border-t border-[var(--hairline)] pt-4 text-xs">
          <Link href="/builder" className="text-muted hover:text-ink">
            Continue as guest
          </Link>
          <Link href="/admin/login" className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline">
            <ShieldCheck className="h-3.5 w-3.5" />
            Admin portal
          </Link>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-md px-4 py-16 text-sm text-muted">Loading...</div>}>
      <LoginForm />
    </Suspense>
  );
}
