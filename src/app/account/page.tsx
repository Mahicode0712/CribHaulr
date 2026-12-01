"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Copy,
  LogOut,
  MapPin,
  Package,
  Plus,
  ShieldCheck,
  ShoppingBag,
  Trash2,
  User,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { formatINR } from "@/lib/utils";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import type {
  AddressRead,
  OrderRead,
  ReferralSummaryRead,
} from "@/types/api.generated";

export default function AccountPage() {
  const router = useRouter();
  const { isAuthenticated, isAdmin, loading, profile, session, signOut, refreshProfile } = useAuth();

  const [draftName, setDraftName] = useState<string | null>(null);
  const [draftPhone, setDraftPhone] = useState<string | null>(null);
  const [draftCollege, setDraftCollege] = useState<string | null>(null);
  const name = draftName ?? profile?.name ?? "";
  const phone = draftPhone ?? profile?.phone ?? "";
  const college = draftCollege ?? profile?.college ?? "";
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileMsg, setProfileMsg] = useState<string | null>(null);

  const [addresses, setAddresses] = useState<AddressRead[]>([]);
  const [orders, setOrders] = useState<OrderRead[]>([]);
  const [boxes, setBoxes] = useState<Array<{ id: string; name: string | null; space: string; budget_tier: number; vibe: string; total_paise: number; vibe_score: number; share_slug: string | null }>>([]);
  const [referral, setReferral] = useState<ReferralSummaryRead | null>(null);
  const [applyCode, setApplyCode] = useState("");
  const [copiedRef, setCopiedRef] = useState(false);

  const [showAddrForm, setShowAddrForm] = useState(false);
  const [addrForm, setAddrForm] = useState({
    name: "",
    phone: "",
    line1: "",
    hostel_block: "",
    room_no: "",
    city: "New Delhi",
    state: "Delhi",
    pincode: "",
    is_default: true,
  });

  useEffect(() => {
    if (!loading && !isAuthenticated) {
      router.replace("/login?next=/account");
    }
  }, [isAuthenticated, loading, router]);

  useEffect(() => {
    if (!isAuthenticated) return;
    void Promise.all([
      api.account.listAddresses().then(setAddresses).catch(() => null),
      api.checkout.listMyOrders().then(setOrders).catch(() => null),
      api.boxes.listMine().then(setBoxes).catch(() => null),
      api.account.getReferral().then(setReferral).catch(() => null),
    ]);
  }, [isAuthenticated]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setProfileMsg(null);
    try {
      await api.account.updateMe({ name, phone, college });
      await refreshProfile();
      setProfileMsg("Profile updated.");
    } catch (cause) {
      setProfileMsg(cause instanceof Error ? cause.message : "Could not update profile");
    } finally {
      setSavingProfile(false);
    }
  };

  const addAddress = async (e: React.FormEvent) => {
    e.preventDefault();
    const created = await api.account.createAddress(addrForm);
    setAddresses((prev) => [created, ...prev]);
    setShowAddrForm(false);
    setAddrForm({
      name: "",
      phone: "",
      line1: "",
      hostel_block: "",
      room_no: "",
      city: "New Delhi",
      state: "Delhi",
      pincode: "",
      is_default: false,
    });
  };

  const removeAddress = async (id: string) => {
    await api.account.deleteAddress(id);
    setAddresses((prev) => prev.filter((a) => a.id !== id));
  };

  const handleApplyReferral = async () => {
    if (!applyCode.trim()) return;
    const updated = await api.account.applyReferral(applyCode.trim());
    setReferral(updated);
    setApplyCode("");
  };

  const copyRef = async () => {
    if (!referral?.referral_code) return;
    await navigator.clipboard.writeText(referral.referral_code);
    setCopiedRef(true);
    window.setTimeout(() => setCopiedRef(false), 1800);
  };

  if (loading || !isAuthenticated) {
    return <div className="mx-auto max-w-5xl px-4 py-16 text-sm text-muted">Loading your account...</div>;
  }

  return (
    <div className="mx-auto w-full max-w-[1280px] px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4 border-b border-[var(--hairline)] pb-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-muted">Student Account</p>
          <h1 className="mt-2 font-display text-4xl leading-tight">
            {profile?.name || session?.user?.email || "Your Crib"}
          </h1>
          <p className="mt-1 text-sm text-muted">{session?.user?.email}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {isAdmin && (
            <ButtonLink href="/admin" variant="primary" size="sm" className="gap-2">
              <ShieldCheck className="h-4 w-4" />
              Open Admin Dashboard
            </ButtonLink>
          )}
          <Button
            variant="secondary"
            size="sm"
            className="gap-2"
            onClick={async () => {
              await signOut();
              router.push("/");
            }}
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </Button>
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1fr_1.35fr]">
        <div className="space-y-6">
          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-5 sm:p-6">
            <div className="mb-4 flex items-center gap-2">
              <User className="h-4 w-4 text-primary" />
              <h2 className="font-display text-xl">Profile</h2>
              {profile?.role && <Badge>{profile.role}</Badge>}
            </div>
            <form onSubmit={saveProfile} className="space-y-3">
              <label className="grid gap-1 text-xs">
                <span className="text-muted">Full name</span>
                <Input value={name} onChange={(e) => setDraftName(e.target.value)} />
              </label>
              <label className="grid gap-1 text-xs">
                <span className="text-muted">Mobile</span>
                <Input value={phone} onChange={(e) => setDraftPhone(e.target.value)} />
              </label>
              <label className="grid gap-1 text-xs">
                <span className="text-muted">College / University</span>
                <Input value={college} onChange={(e) => setDraftCollege(e.target.value)} />
              </label>
              {profileMsg && <p className="text-xs text-primary">{profileMsg}</p>}
              <Button type="submit" size="sm" isLoading={savingProfile}>
                Save profile
              </Button>
            </form>
          </section>

          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-5 sm:p-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-display text-xl">Campus Referrals</h2>
              <Badge variant="accent">₹50 reward</Badge>
            </div>
            <p className="text-xs text-muted">
              Share your code with hostel friends. When their first box ships, you earn ₹50 credit.
            </p>
            <div className="mt-4 flex items-center gap-2">
              <div className="flex-1 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-[var(--bg)] px-3 py-2 font-mono text-sm font-semibold">
                {referral?.referral_code || profile?.referral_code || "CRIB..."}
              </div>
              <Button type="button" variant="secondary" size="sm" onClick={copyRef}>
                <Copy className="mr-1.5 h-3.5 w-3.5" />
                {copiedRef ? "Copied" : "Copy"}
              </Button>
            </div>
            {referral && (
              <p className="mt-3 text-xs text-muted">
                {referral.total_referrals} invited · {referral.rewarded_referrals} rewarded (
                {formatINR(Math.round(referral.total_reward_paise / 100))})
              </p>
            )}
            {!referral?.referred_by && (
              <div className="mt-4 flex gap-2">
                <Input
                  value={applyCode}
                  onChange={(e) => setApplyCode(e.target.value.toUpperCase())}
                  placeholder="Enter friend's code"
                />
                <Button type="button" variant="secondary" size="sm" onClick={handleApplyReferral}>
                  Apply
                </Button>
              </div>
            )}
          </section>

          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-5 sm:p-6">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MapPin className="h-4 w-4 text-primary" />
                <h2 className="font-display text-xl">Hostel Addresses</h2>
              </div>
              <Button type="button" variant="secondary" size="sm" onClick={() => setShowAddrForm((v) => !v)}>
                <Plus className="mr-1 h-3.5 w-3.5" /> Add
              </Button>
            </div>

            {showAddrForm && (
              <form onSubmit={addAddress} className="mb-4 space-y-2 rounded-[var(--radius-lg)] border border-[var(--hairline)] p-3">
                <Input required placeholder="Recipient name" value={addrForm.name} onChange={(e) => setAddrForm({ ...addrForm, name: e.target.value })} />
                <Input required placeholder="Phone (10 digits)" value={addrForm.phone} onChange={(e) => setAddrForm({ ...addrForm, phone: e.target.value })} />
                <Input required placeholder="Hostel / Street" value={addrForm.line1} onChange={(e) => setAddrForm({ ...addrForm, line1: e.target.value })} />
                <div className="grid grid-cols-2 gap-2">
                  <Input placeholder="Block" value={addrForm.hostel_block} onChange={(e) => setAddrForm({ ...addrForm, hostel_block: e.target.value })} />
                  <Input placeholder="Room no" value={addrForm.room_no} onChange={(e) => setAddrForm({ ...addrForm, room_no: e.target.value })} />
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <Input required placeholder="City" value={addrForm.city} onChange={(e) => setAddrForm({ ...addrForm, city: e.target.value })} />
                  <Input required placeholder="State" value={addrForm.state} onChange={(e) => setAddrForm({ ...addrForm, state: e.target.value })} />
                  <Input required placeholder="PIN" maxLength={6} value={addrForm.pincode} onChange={(e) => setAddrForm({ ...addrForm, pincode: e.target.value })} />
                </div>
                <Button type="submit" size="sm">Save address</Button>
              </form>
            )}

            <div className="space-y-2">
              {addresses.length === 0 ? (
                <p className="text-xs text-muted">No saved hostel addresses yet.</p>
              ) : (
                addresses.map((addr) => (
                  <div key={addr.id} className="flex items-start justify-between gap-3 rounded-[var(--radius-md)] border border-[var(--hairline)] p-3 text-xs">
                    <div>
                      <p className="font-semibold">
                        {addr.name} {addr.is_default && <span className="ml-1 text-primary">(Default)</span>}
                      </p>
                      <p className="mt-0.5 text-muted">
                        {addr.address_line1}
                        {addr.hostel_block ? `, ${addr.hostel_block}` : ""}
                        {addr.room_no ? `, Room ${addr.room_no}` : ""}
                      </p>
                      <p className="text-muted">{addr.city}, {addr.state} — {addr.postal_code}</p>
                    </div>
                    <button type="button" onClick={() => removeAddress(addr.id)} className="text-muted hover:text-primary" aria-label="Delete address">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </section>
        </div>

        <div className="space-y-6">
          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-5 sm:p-6">
            <div className="mb-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShoppingBag className="h-4 w-4 text-primary" />
                <h2 className="font-display text-xl">Orders</h2>
              </div>
              <Link href="/builder" className="text-xs font-semibold text-primary hover:underline">
                Build a new box
              </Link>
            </div>
            {orders.length === 0 ? (
              <p className="text-sm text-muted">No orders yet. Your dorm haul awaits!</p>
            ) : (
              <div className="space-y-3">
                {orders.map((order) => (
                  <div key={order.id} className="rounded-[var(--radius-lg)] border border-[var(--hairline)] p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <p className="font-mono text-xs text-muted">#{order.id.slice(0, 8).toUpperCase()}</p>
                        <p className="text-sm font-semibold tabular-nums">
                          {formatINR(Math.round(order.total_paise / 100))} · {order.payment_method.toUpperCase()}
                        </p>
                      </div>
                      <Badge>{order.status}</Badge>
                    </div>
                    <p className="mt-2 text-xs text-muted">
                      {order.items.map((i) => `${i.name_snapshot} ×${i.qty}`).join(", ")}
                    </p>
                    {order.tracking_id && (
                      <p className="mt-2 text-xs font-semibold text-primary">
                        {order.courier || "Courier"} · Tracking: {order.tracking_id}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-5 sm:p-6">
            <div className="mb-4 flex items-center gap-2">
              <Package className="h-4 w-4 text-primary" />
              <h2 className="font-display text-xl">Saved Boxes</h2>
            </div>
            {boxes.length === 0 ? (
              <p className="text-sm text-muted">No saved boxes in your account yet.</p>
            ) : (
              <div className="grid gap-3 sm:grid-cols-2">
                {boxes.map((box) => (
                  <div key={box.id} className="rounded-[var(--radius-lg)] border border-[var(--hairline)] p-4 text-sm">
                    <div className="flex items-center justify-between">
                      <p className="font-semibold">{box.name || `${box.vibe} box`}</p>
                      <Badge>{box.vibe_score}/100</Badge>
                    </div>
                    <p className="mt-1 text-xs text-muted">
                      {box.space} · ₹{box.budget_tier} tier · {formatINR(Math.round(box.total_paise / 100))}
                    </p>
                    {box.share_slug && (
                      <Link href={`/share?slug=${box.share_slug}`} className="mt-2 inline-block text-xs font-semibold text-primary hover:underline">
                        View shared card →
                      </Link>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
