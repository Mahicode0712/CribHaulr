"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Bell,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Search,
  Settings,
  ShieldAlert,
  ShoppingBag,
  Users,
  Warehouse,
  Zap,
  BarChart3,
  Tags,
  Truck,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";

const PAGE_TITLES: Record<string, string> = {
  "/admin": "Overview",
  "/admin/orders": "Orders",
  "/admin/inventory": "Inventory",
  "/admin/products": "Products",
  "/admin/suppliers": "Suppliers",
  "/admin/drops": "Seasonal Drops",
  "/admin/coupons": "Coupons",
  "/admin/customers": "Customers",
  "/admin/insights": "Insights",
  "/admin/reports": "Audit Reports",
  "/admin/settings": "Settings",
};

export function AdminShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { isAuthenticated, isAdmin, loading, profile, session, signOut } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [counts, setCounts] = useState<{ pending: number; lowStock: number }>({
    pending: 0,
    lowStock: 0,
  });

  const isLoginRoute = pathname === "/admin/login";

  useEffect(() => {
    if (isLoginRoute || loading) return;
    if (!isAuthenticated) {
      router.replace("/admin/login");
      return;
    }
    if (isAdmin) {
      api.admin
        .getStats()
        .then((stats) =>
          setCounts({
            pending: stats.pending_orders,
            lowStock: stats.low_stock_count + stats.out_of_stock_count,
          })
        )
        .catch(() => null);
    }
  }, [isAdmin, isAuthenticated, isLoginRoute, loading, router]);

  if (isLoginRoute) {
    return <>{children}</>;
  }

  if (loading) {
    return (
      <div className="fixed inset-0 flex items-center justify-center bg-[#F7F2E9] text-[12px] text-[#7D6B59]">
        Verifying admin session...
      </div>
    );
  }

  if (!isAuthenticated || !isAdmin) {
    return (
      <div className="fixed inset-0 flex items-center justify-center bg-[#F7F2E9] px-4 text-[#3B2A20]">
        <div className="max-w-sm rounded-[12px] border border-[#E2D8C8] bg-white p-6 text-center shadow-sm">
          <ShieldAlert className="mx-auto h-8 w-8 text-[#B84E10]" />
          <h1 className="mt-3 text-[16px] font-semibold">Admin access required</h1>
          <p className="mt-1 text-[12px] text-[#7D6B59]">
            {isAuthenticated
              ? `Your account (${profile?.role || "customer"}) does not have store admin permissions.`
              : "Please sign in with an admin account to access the CribHaulr control room."}
          </p>
          <div className="mt-5 flex flex-col gap-2">
            <Link
              href="/admin/login"
              className="flex h-9 items-center justify-center rounded-[7px] bg-[#3B2A20] text-[12px] font-semibold text-[#FAF7F0]"
            >
              Go to Admin Sign In
            </Link>
            <Link
              href="/"
              className="flex h-9 items-center justify-center rounded-[7px] border border-[#E2D8C8] text-[12px] font-medium text-[#694F40]"
            >
              ← Return to Main Storefront
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const navSections = [
    [
      { label: "Overview", href: "/admin", icon: LayoutDashboard },
      { label: "Orders", href: "/admin/orders", icon: ShoppingBag, count: counts.pending ? String(counts.pending) : undefined },
    ],
    [
      { label: "Inventory", href: "/admin/inventory", icon: Warehouse, count: counts.lowStock ? String(counts.lowStock) : undefined },
      { label: "Products", href: "/admin/products", icon: Package },
      { label: "Suppliers", href: "/admin/suppliers", icon: Truck },
    ],
    [
      { label: "Drops", href: "/admin/drops", icon: Zap },
      { label: "Coupons", href: "/admin/coupons", icon: Tags },
      { label: "Customers", href: "/admin/customers", icon: Users },
    ],
    [
      { label: "Insights", href: "/admin/insights", icon: BarChart3 },
      { label: "Reports", href: "/admin/reports", icon: ClipboardList },
    ],
    [
      { label: "Settings", href: "/admin/settings", icon: Settings },
    ],
  ];

  const displayName = profile?.name || session?.user?.email?.split("@")[0] || "Admin";
  const initials = displayName.slice(0, 2).toUpperCase();
  const pageTitle = PAGE_TITLES[pathname || "/admin"] || "Admin";

  const sidebar = (
    <aside className="flex h-full w-[196px] shrink-0 flex-col border-r border-[#E8E0D2] bg-[#FDFCF9]">
      <div className="flex h-16 items-center justify-between px-4">
        <Link href="/admin" className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-[5px] bg-[#3B2A20] text-[10px] font-bold text-[#FAF7F0]">C</span>
          <span className="text-[13px] font-semibold text-[#3B2A20]">cribhaulr</span>
        </Link>
        <Link
          href="/"
          title="Back to Main Storefront"
          className="flex h-7 items-center gap-1 rounded-[5px] border border-[#E6DCCE] px-2 text-[10px] font-medium text-[#694F40] hover:bg-[#F5F0E7]"
        >
          <ArrowLeft className="h-3 w-3" />
          Shop
        </Link>
      </div>
      <nav className="flex-1 overflow-y-auto px-3 pb-4 pt-2" aria-label="Admin navigation">
        {navSections.map((section, sectionIndex) => (
          <div key={sectionIndex} className={sectionIndex ? "mt-3 border-t border-[#EFE8DC] pt-3" : ""}>
            {section.map((item) => {
              const Icon = item.icon;
              const active = item.href === "/admin" ? pathname === "/admin" : pathname?.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`mb-0.5 flex h-9 items-center gap-2.5 rounded-[7px] px-2.5 text-[12px] transition-colors ${
                    active
                      ? "bg-[#EFE2C9] font-semibold text-[#3B2A20]"
                      : "text-[#694F40] hover:bg-[#F5F0E7]"
                  }`}
                >
                  <Icon className="h-[14px] w-[14px]" strokeWidth={1.7} />
                  <span className="flex-1">{item.label}</span>
                  {item.count && (
                    <span className="min-w-5 rounded-full bg-[#F0E6D4] px-1.5 py-0.5 text-center text-[9px] font-semibold text-[#7B5E4A]">
                      {item.count}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
      <div className="m-3 rounded-[8px] border border-[#E6DCCE] bg-white p-2.5">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#6C594B] text-[9px] font-semibold text-white">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-[10px] font-semibold text-[#3B2A20]">{displayName}</p>
            <p className="truncate text-[8px] uppercase tracking-wider text-[#8B7868]">
              {profile?.role || "admin"}
            </p>
          </div>
          <button
            type="button"
            onClick={async () => {
              await signOut();
              router.push("/admin/login");
            }}
            title="Sign out"
            className="flex h-7 w-7 items-center justify-center rounded-[5px] text-[#8B7868] hover:bg-[#F5F0E7] hover:text-[#3B2A20]"
          >
            <LogOut className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </aside>
  );

  return (
    <div className="fixed inset-0 z-[1] flex bg-[#F7F2E9] text-[#3B2A20]" style={{ fontFamily: "Inter, system-ui, sans-serif" }}>
      <div className="hidden lg:block">{sidebar}</div>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button aria-label="Close admin navigation" className="absolute inset-0 bg-black/20" onClick={() => setMobileOpen(false)} />
          <div className="absolute inset-y-0 left-0 w-[196px] shadow-xl">{sidebar}</div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-[#E8E0D2] bg-[#FDFCF9] px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button aria-label="Open admin navigation" onClick={() => setMobileOpen(true)} className="flex h-9 w-9 items-center justify-center rounded-md border border-[#E2D8C8] lg:hidden">
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <p className="text-[9px] text-[#9A8977]">CribHaulr Control Room</p>
              <h1 className="text-[15px] font-semibold">{pageTitle}</h1>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/admin/orders"
              className="hidden h-9 items-center gap-2 rounded-[7px] border border-[#E2D8C8] bg-white px-3 text-[11px] text-[#7D6B59] hover:border-[#3B2A20] md:flex"
            >
              <Search className="h-3.5 w-3.5 text-[#9A8977]" />
              <span>Search orders &amp; inventory</span>
            </Link>
            <Link
              href="/"
              className="hidden h-9 items-center gap-1.5 rounded-[7px] border border-[#E2D8C8] bg-white px-3 text-[11px] font-medium text-[#3B2A20] hover:bg-[#F5F0E7] sm:inline-flex"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Main Dashboard
            </Link>
            <Link
              href="/admin/orders"
              aria-label="Notifications"
              className="relative flex h-9 w-9 items-center justify-center rounded-[7px] border border-[#E2D8C8] bg-white"
            >
              <Bell className="h-4 w-4" />
              {(counts.pending > 0 || counts.lowStock > 0) && (
                <span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-[#B84E10]" />
              )}
            </Link>
          </div>
        </header>
        <main className="min-h-0 flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
