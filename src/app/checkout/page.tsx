"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Check, Copy, CreditCard, QrCode, Smartphone, Trash2, Truck } from "lucide-react";
import { useHaulStore } from "@/lib/store";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { recordGuestToken } from "@/lib/supabase";
import { formatINR } from "@/lib/utils";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import { Modal } from "@/components/ui/Modal";
import type { CheckoutQuoteRead, ShippingCheckRead } from "@/types/api.generated";

type PaymentMethod = "upi" | "qr" | "card" | "cod";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => { open: () => void };
  }
}

function loadRazorpayScript(): Promise<boolean> {
  if (typeof window === "undefined") return Promise.resolve(false);
  if (window.Razorpay) return Promise.resolve(true);
  return new Promise((resolve) => {
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

export default function CheckoutPage() {
  const store = useHaulStore();
  const { isAuthenticated, profile, session } = useAuth();
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    college: "",
    hostel: "",
    room: "",
    city: "New Delhi",
    state: "Delhi",
    pincode: "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [payment, setPayment] = useState<PaymentMethod>("upi");
  const [processing, setProcessing] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [orderRef, setOrderRef] = useState<string | null>(null);
  const [orderStatusMsg, setOrderStatusMsg] = useState<string>("");
  const [copied, setCopied] = useState(false);
  const [promo, setPromo] = useState("");
  const [appliedPromo, setAppliedPromo] = useState<string | undefined>();
  const [discount, setDiscount] = useState(0);
  const [promoError, setPromoError] = useState("");
  const [shippingInfo, setShippingInfo] = useState<ShippingCheckRead | null>(null);
  const [serverQuote, setServerQuote] = useState<CheckoutQuoteRead | null>(null);

  useEffect(() => {
    if (!isAuthenticated) return;
    let active = true;
    api.account
      .listAddresses()
      .then((addrs) => {
        if (!active) return;
        const def = addrs.find((a) => a.is_default) || addrs[0];
        if (def) {
          setForm((prev) => ({
            ...prev,
            name: prev.name || def.name || profile?.name || "",
            phone: prev.phone || def.phone || profile?.phone || "",
            email: prev.email || session?.user?.email || "",
            college: prev.college || profile?.college || "",
            hostel: prev.hostel || def.hostel_block || def.address_line1,
            room: prev.room || def.room_no || "",
            city: def.city,
            state: def.state,
            pincode: prev.pincode || def.postal_code,
          }));
        } else if (profile) {
          setForm((prev) => ({
            ...prev,
            name: prev.name || profile.name || "",
            phone: prev.phone || profile.phone || "",
            college: prev.college || profile.college || "",
            email: prev.email || session?.user?.email || "",
          }));
        }
      })
      .catch(() => null);
    return () => { active = false; };
  }, [isAuthenticated, profile, session?.user?.email]);

  const backendItems = store.items
    .filter((i) => UUID_RE.test(i.id))
    .map((i) => ({ product_id: i.id, qty: 1 }));
  const usesLiveBackend =
    process.env.NEXT_PUBLIC_USE_MOCKS !== "true" &&
    backendItems.length === store.items.length &&
    store.items.length > 0;
  const hasValidPincode = /^\d{6}$/.test(form.pincode);

  useEffect(() => {
    if (!hasValidPincode) return;
    let active = true;
    api.checkout
      .checkShipping(form.pincode, store.getTotalPrice() * 100)
      .then((res) => { if (active) setShippingInfo(res); })
      .catch(() => { if (active) setShippingInfo(null); });
    return () => { active = false; };
  }, [form.pincode, hasValidPincode, store]);

  useEffect(() => {
    if (!usesLiveBackend) return;
    let active = true;
    const method = payment === "qr" ? "upi" : payment;
    api.checkout
      .quote({
        items: backendItems,
        coupon_code: appliedPromo,
        pincode: hasValidPincode ? form.pincode : undefined,
        payment_method: method,
      })
      .then((q) => {
        if (!active) return;
        setServerQuote(q);
        setDiscount(Math.round(q.discount_paise / 100));
        setPromoError("");
      })
      .catch((cause) => {
        if (active && appliedPromo) {
          setPromoError(cause instanceof Error ? cause.message : "Invalid coupon");
          setAppliedPromo(undefined);
          setDiscount(0);
        }
      });
    return () => { active = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [usesLiveBackend, store.items, appliedPromo, payment, form.pincode, hasValidPincode]);

  const activeShippingInfo = hasValidPincode ? shippingInfo : null;
  const activeServerQuote = usesLiveBackend ? serverQuote : null;

  const localTotal = store.getTotalPrice();
  const localDelivery = localTotal >= 499 ? 0 : 49;
  const localCodFee = payment === "cod" ? 29 : 0;

  const subtotal = activeServerQuote ? Math.round(activeServerQuote.subtotal_paise / 100) : localTotal;
  const delivery = activeServerQuote ? Math.round(activeServerQuote.shipping_paise / 100) : localDelivery;
  const codFee = activeServerQuote ? Math.round(activeServerQuote.cod_fee_paise / 100) : localCodFee;
  const gstInr = activeServerQuote ? Math.round(activeServerQuote.gst_paise / 100) : 0;
  const payable = activeServerQuote
    ? Math.round(activeServerQuote.total_paise / 100)
    : Math.max(0, localTotal + localDelivery + localCodFee - discount);

  const validate = () => {
    const next: Record<string, string> = {};
    if (!form.name.trim()) next.name = "Full name is required";
    if (!isAuthenticated && (!form.email.trim() || !form.email.includes("@"))) {
      next.email = "Valid email is required for order receipt";
    }
    if (!/^\d{10}$/.test(form.phone)) next.phone = "Enter a valid 10-digit mobile number";
    if (!form.college.trim()) next.college = "College or university is required";
    if (!form.hostel.trim()) next.hostel = "Hostel and block are required";
    if (!form.room.trim()) next.room = "Room number is required";
    if (!/^\d{6}$/.test(form.pincode)) next.pincode = "Enter a valid 6-digit PIN code";
    if (activeShippingInfo && !activeShippingInfo.serviceable) next.pincode = activeShippingInfo.message;
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const placeOrder = async () => {
    if (!store.items.length || !validate()) return;
    setProcessing(true);
    setOrderStatusMsg("");

    if (!usesLiveBackend) {
      window.setTimeout(() => {
        setProcessing(false);
        setOrderRef(`CH-${Math.floor(10000 + Math.random() * 89999)}`);
        setOrderStatusMsg("Demo mode checkout completed.");
        setConfirmed(true);
      }, 700);
      return;
    }

    try {
      const idempotencyKey =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `ord-${Date.now()}-${Math.random().toString(16).slice(2)}`;
      const backendMethod = payment === "qr" ? "upi" : payment;
      const created = await api.checkout.createOrder(
        {
          items: backendItems,
          address: {
            name: form.name.trim(),
            phone: form.phone.trim(),
            line1: `${form.college.trim()}, ${form.hostel.trim()}`,
            hostel_block: form.hostel.trim(),
            room_no: form.room.trim(),
            college: form.college.trim(),
            city: form.city.trim(),
            state: form.state.trim(),
            pincode: form.pincode.trim(),
          },
          guest_email: isAuthenticated ? session?.user?.email : form.email.trim(),
          guest_phone: form.phone.trim(),
          coupon_code: appliedPromo,
          payment_method: backendMethod,
        },
        idempotencyKey
      );

      if (created.guest_token) {
        recordGuestToken(created.guest_token);
      }

      setOrderRef(`#${created.id.slice(0, 8).toUpperCase()}`);

      if (backendMethod === "cod") {
        setOrderStatusMsg("Cash on Delivery order placed! Our team will confirm before dispatch.");
        setConfirmed(true);
        setProcessing(false);
        return;
      }

      const rpKey =
        created.razorpay_key_id || process.env.NEXT_PUBLIC_RAZORPAY_KEY_ID;
      const rpOrderId = created.payment?.razorpay_order_id;

      if (rpKey && rpOrderId && (await loadRazorpayScript()) && window.Razorpay) {
        const rzp = new window.Razorpay({
          key: rpKey,
          amount: created.total_paise,
          currency: "INR",
          name: "CribHaulr",
          description: `Dorm Box (${store.items.length} items)`,
          order_id: rpOrderId,
          prefill: {
            name: form.name,
            email: form.email || session?.user?.email,
            contact: form.phone,
          },
          handler: async (response: {
            razorpay_order_id: string;
            razorpay_payment_id: string;
            razorpay_signature: string;
          }) => {
            await api.checkout.verifyPayment({
              order_id: created.id,
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
            });
            setOrderStatusMsg("Payment verified and order confirmed!");
            setConfirmed(true);
            setProcessing(false);
          },
          modal: {
            ondismiss: () => setProcessing(false),
          },
        });
        rzp.open();
      } else {
        setOrderStatusMsg(
          `Order created (${created.status}). Configure NEXT_PUBLIC_RAZORPAY_KEY_ID for live Razorpay modal.`
        );
        setConfirmed(true);
        setProcessing(false);
      }
    } catch (cause) {
      setErrors({
        submit: cause instanceof Error ? cause.message : "Could not place order",
      });
      setProcessing(false);
    }
  };

  const applyPromo = () => {
    const code = promo.trim().toUpperCase();
    if (!code) return;
    if (usesLiveBackend) {
      setAppliedPromo(code);
      return;
    }
    if (code === "FRESHER100" || code === "HOSTEL100") {
      setDiscount(100);
      setPromoError("");
    } else if (code === "CRIBVIP") {
      setDiscount(200);
      setPromoError("");
    } else {
      setDiscount(0);
      setPromoError("Try FRESHER100 or CRIBVIP");
    }
  };

  const copyInvite = async () => {
    const url = new URL("/builder", window.location.origin);
    url.searchParams.set("vibe", store.vibe);
    url.searchParams.set("tier", String(store.budgetTier));
    url.searchParams.set("space", store.space);
    url.searchParams.set("items", store.items.map((item) => item.id).join(","));
    try {
      await navigator.clipboard.writeText(url.toString());
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  if (!store.items.length) {
    return (
      <div className="mx-auto flex min-h-[70vh] max-w-md items-center px-5 text-center">
        <div className="w-full">
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-muted">Checkout</p>
          <h1 className="mt-3 font-display text-4xl">Your box is empty.</h1>
          <p className="mt-3 text-sm leading-7 text-muted">Add a few items before checkout.</p>
          <ButtonLink href="/builder" className="mt-6">Build a box</ButtonLink>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto w-full max-w-[1536px] px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-8 border-b border-[var(--hairline)] pb-7">
        <Link href="/builder" className="text-xs text-muted hover:text-ink">Back to builder</Link>
        <div className="mt-3 flex items-end justify-between gap-4">
          <h1 className="font-display text-[clamp(2.25rem,5vw,4rem)] leading-[1.02]">Checkout</h1>
          <Badge>{usesLiveBackend ? "Razorpay Test / COD" : "Demo payment"}</Badge>
        </div>
      </header>

      <div className="grid items-start gap-8 lg:grid-cols-[1.25fr_0.75fr]">
        <div className="space-y-5">
          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] p-5 sm:p-7">
            <div className="mb-6 flex items-center justify-between">
              <h2 className="font-display text-2xl">Delivery details</h2>
              {!isAuthenticated && (
                <Link href="/login?next=/checkout" className="text-xs font-semibold text-primary hover:underline">
                  Sign in for saved addresses →
                </Link>
              )}
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Full name" error={errors.name}>
                <Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Ananya Rao" />
              </Field>
              <Field label="Mobile number" error={errors.phone}>
                <Input value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} placeholder="9876543210" inputMode="numeric" maxLength={10} />
              </Field>
              {!isAuthenticated && (
                <Field label="Email (for receipt)" error={errors.email} wide>
                  <Input type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="you@college.edu.in" />
                </Field>
              )}
              <Field label="College or university" error={errors.college} wide>
                <Input value={form.college} onChange={(event) => setForm({ ...form, college: event.target.value })} placeholder="IIT Delhi" />
              </Field>
              <Field label="Hostel and block" error={errors.hostel}>
                <Input value={form.hostel} onChange={(event) => setForm({ ...form, hostel: event.target.value })} placeholder="Nilgiri Hostel, Block B" />
              </Field>
              <Field label="Room number" error={errors.room}>
                <Input value={form.room} onChange={(event) => setForm({ ...form, room: event.target.value })} placeholder="304" />
              </Field>
              <Field label="City">
                <Input value={form.city} onChange={(event) => setForm({ ...form, city: event.target.value })} />
              </Field>
              <Field label="PIN code" error={errors.pincode}>
                <Input value={form.pincode} onChange={(event) => setForm({ ...form, pincode: event.target.value })} placeholder="110016" inputMode="numeric" maxLength={6} />
              </Field>
            </div>
            {activeShippingInfo && (
              <p className={`mt-3 text-xs ${activeShippingInfo.serviceable ? "text-muted" : "text-primary"}`}>
                {activeShippingInfo.message}
              </p>
            )}
          </section>

          <section className="rounded-[var(--radius-xl)] border border-[var(--hairline)] p-5 sm:p-7">
            <div className="mb-6 flex items-center justify-between">
              <h2 className="font-display text-2xl">Payment</h2>
              <span className="text-xs text-muted">UPI shown first</span>
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {([
                ["upi", "UPI app", Smartphone],
                ["qr", "Scan QR", QrCode],
                ["card", "Card", CreditCard],
                ["cod", "Cash", Truck],
              ] as const).map(([id, label, Icon]) => (
                <button
                  type="button"
                  key={id}
                  aria-pressed={payment === id}
                  onClick={() => setPayment(id)}
                  className={`flex min-h-20 flex-col items-center justify-center gap-2 rounded-[var(--radius-md)] border text-sm font-semibold transition-all ${
                    payment === id
                      ? "border-[var(--ring)] bg-primary text-on-primary shadow-[var(--shadow-sm)]"
                      : "border-[var(--hairline)] bg-surface text-ink hover:-translate-y-px"
                  }`}
                >
                  <Icon className="h-5 w-5" />
                  {label}
                </button>
              ))}
            </div>
            {payment === "upi" && (
              <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {["Google Pay", "PhonePe", "Paytm", "BHIM"].map((app) => (
                  <button key={app} type="button" onClick={placeOrder} className="min-h-12 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface text-sm font-semibold">
                    {app}
                  </button>
                ))}
              </div>
            )}
            {payment === "qr" && (
              <div className="mt-5 flex flex-col items-center rounded-[var(--radius-lg)] border border-[var(--hairline)] p-6">
                <div className="grid h-36 w-36 grid-cols-4 gap-2 rounded-[var(--radius-md)] bg-[var(--ink)] p-4">
                  {Array.from({ length: 16 }).map((_, index) => <span key={index} className="rounded-sm bg-[var(--surface)] opacity-[0.86]" />)}
                </div>
                <p className="mt-4 text-xs text-muted">UPI QR via Razorpay test checkout.</p>
              </div>
            )}
          </section>
        </div>

        <aside className="lg:sticky lg:top-24">
          <div className="rounded-[var(--radius-xl)] border border-[var(--hairline)] bg-surface p-5 shadow-[var(--shadow-md)] sm:p-6">
            <div className="flex items-center justify-between border-b border-[var(--hairline)] pb-4">
              <h2 className="font-display text-xl">Order summary</h2>
              <span className="text-xs text-muted tabular-nums">{store.items.length} items</span>
            </div>
            <div className="max-h-56 space-y-1 overflow-y-auto py-3">
              {store.items.map((item) => (
                <div key={item.id} className="flex items-center justify-between gap-3 py-2">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">{item.name}</p>
                    <p className="mt-1 text-xs text-muted">{item.category}</p>
                  </div>
                  <button type="button" onClick={() => store.removeItem(item.id)} className="flex h-11 w-11 shrink-0 items-center justify-center text-muted" aria-label={`Remove ${item.name}`}>
                    <Trash2 className="h-4 w-4" />
                  </button>
                  <span className="shrink-0 text-sm font-semibold tabular-nums">{formatINR(item.price)}</span>
                </div>
              ))}
            </div>

            <div className="border-t border-[var(--hairline)] py-4">
              <div className="flex gap-2">
                <Input value={promo} onChange={(event) => setPromo(event.target.value)} placeholder="Promo code" />
                <Button variant="secondary" onClick={applyPromo}>Apply</Button>
              </div>
              {promoError && <p role="alert" className="mt-2 text-xs text-primary">{promoError}</p>}
            </div>

            <div className="space-y-2 border-t border-[var(--hairline)] py-4 text-sm">
              <div className="flex justify-between text-muted"><span>Subtotal</span><span className="tabular-nums">{formatINR(subtotal)}</span></div>
              <div className="flex justify-between text-muted"><span>Delivery</span><span className="tabular-nums">{delivery ? formatINR(delivery) : "Free"}</span></div>
              {codFee > 0 && <div className="flex justify-between text-muted"><span>COD fee</span><span className="tabular-nums">{formatINR(codFee)}</span></div>}
              {gstInr > 0 && <div className="flex justify-between text-muted"><span>Included GST</span><span className="tabular-nums">{formatINR(gstInr)}</span></div>}
              {discount > 0 && <div className="flex justify-between text-primary"><span>Discount</span><span className="tabular-nums">-{formatINR(discount)}</span></div>}
              <div className="flex justify-between pt-2 text-lg font-semibold"><span>Total</span><span className="tabular-nums">{formatINR(payable)}</span></div>
            </div>

            {errors.submit && <p role="alert" className="mb-3 text-xs text-primary">{errors.submit}</p>}

            <Button size="lg" className="w-full" onClick={placeOrder} isLoading={processing} disabled={processing}>
              {usesLiveBackend ? `Pay ${formatINR(payable)}` : `Place demo order · ${formatINR(payable)}`}
            </Button>
            <p className="mt-3 text-center text-xs text-muted">
              {usesLiveBackend ? "Server-verified totals & atomic stock lock" : "No real payment is processed"}
            </p>
          </div>

          <button type="button" onClick={copyInvite} className="mt-3 flex min-h-11 w-full items-center justify-center gap-2 rounded-[var(--radius-md)] border border-[var(--hairline)] text-sm font-semibold">
            <Copy className="h-4 w-4" />
            {copied ? "Invite copied" : "Copy box invite"}
          </button>
        </aside>
      </div>

      <Modal isOpen={confirmed} onClose={() => setConfirmed(false)} title="Order confirmed" description={orderStatusMsg || "Your dorm box order has been placed."} className="max-w-md text-center">
        <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-full bg-primary text-on-primary">
          <Check className="h-7 w-7" />
        </div>
        <div className="rounded-[var(--radius-lg)] border border-[var(--hairline)] p-4 text-left">
          {orderRef && <div className="flex justify-between text-sm"><span className="text-muted">Order Ref</span><span className="font-mono font-semibold">{orderRef}</span></div>}
          <div className="mt-2 flex justify-between text-sm"><span className="text-muted">Total</span><span className="font-semibold tabular-nums">{formatINR(payable)}</span></div>
          <div className="mt-2 flex justify-between text-sm"><span className="text-muted">Items</span><span className="font-semibold">{store.items.length}</span></div>
        </div>
        <div className="mt-5 flex gap-2">
          <ButtonLink href={isAuthenticated ? "/account" : "/share"} variant="secondary" className="flex-1">
            {isAuthenticated ? "View orders" : "Share story"}
          </ButtonLink>
          <Button
            variant="outline"
            className="flex-1"
            onClick={() => {
              store.clearBox();
              setConfirmed(false);
            }}
          >
            Done
          </Button>
        </div>
      </Modal>
    </div>
  );
}

function Field({
  label,
  error,
  wide,
  children,
}: {
  label: string;
  error?: string;
  wide?: boolean;
  children: React.ReactNode;
}) {
  return (
    <label className={`grid gap-2 text-sm ${wide ? "sm:col-span-2" : ""}`}>
      <span>{label}</span>
      {children}
      {error && <span role="alert" className="text-xs text-primary">{error}</span>}
    </label>
  );
}
