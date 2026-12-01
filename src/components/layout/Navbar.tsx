"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Package,
  Sparkles,
  Flame,
  ShoppingBag,
  Menu,
  X,
  Search,
  ArrowRight,
  User,
  ShieldCheck,
} from "lucide-react";
import { VibeSwitcher } from "./VibeSwitcher";
import { ButtonLink } from "@/components/ui/Button";
import { useHaulStore } from "@/lib/store";
import { useAuth } from "@/context/AuthContext";
import { cn } from "@/lib/utils";

export function Navbar() {
  const pathname = usePathname();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const itemCount = useHaulStore((state) => state.items.length);
  const { isAuthenticated, isAdmin, profile, session } = useAuth();

  useEffect(() => {
    const updateScroll = () => setScrolled(window.scrollY > 16);
    updateScroll();
    window.addEventListener("scroll", updateScroll, { passive: true });
    return () => window.removeEventListener("scroll", updateScroll);
  }, []);

  const navLinks = [
    { name: "Build", href: "/builder", icon: Sparkles },
    { name: "Shop", href: "/catalog", icon: Package },
    { name: "Drops", href: "/drops", icon: Flame },
    { name: "Gift", href: "/builder", icon: ShoppingBag },
  ];

  const accountLabel =
    profile?.name ||
    session?.user?.email?.split("@")[0] ||
    "Account";

  return (
    <header
      className={cn(
        "sticky top-0 z-40 w-full border-b border-transparent transition-[background-color,border-color,backdrop-filter] duration-200",
        scrolled && "bg-[color-mix(in_srgb,var(--bg)_82%,transparent)] backdrop-blur-xl border-[var(--hairline)]"
      )}
    >
      <div className="max-w-[1536px] mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2 group select-none">
          <div className="w-9 h-9 rounded-[var(--radius-md)] bg-primary text-on-primary border border-[var(--hairline)] flex items-center justify-center shadow-[var(--shadow-sm)]">
            <Package className="w-4 h-4" />
          </div>
          <div className="flex flex-col">
            <span className="font-display font-bold text-lg tracking-tight text-ink">
              CribHaulr
            </span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-2">
          {navLinks.map((link) => {
            const isActive = pathname === link.href;
            const Icon = link.icon;
            return (
              <Link
                key={link.name}
                href={link.href}
                className={cn(
                  "relative flex items-center gap-1.5 px-3.5 py-2 rounded-[var(--radius-md)] text-sm font-semibold transition-all",
                  isActive
                    ? "bg-surface border border-[var(--hairline)] text-ink shadow-[var(--shadow-sm)]"
                    : "text-muted hover:text-ink"
                )}
              >
                <Icon className="w-4 h-4" />
                <span>{link.name}</span>
              </Link>
            );
          })}
          {isAdmin && (
            <Link
              href="/admin"
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-[var(--radius-md)] text-sm font-semibold bg-primary/10 text-primary border border-[var(--hairline)] hover:bg-primary hover:text-on-primary transition-all"
            >
              <ShieldCheck className="w-4 h-4" />
              <span>Admin</span>
            </Link>
          )}
        </nav>

        <div className="flex items-center gap-2.5">
          <VibeSwitcher />

          <Link
            href="/catalog"
            aria-label="Search catalogue"
            className="hidden sm:flex h-11 w-11 items-center justify-center rounded-[var(--radius-md)] border border-[var(--hairline)] text-muted transition-colors hover:bg-surface hover:text-ink"
          >
            <Search className="h-4 w-4" />
          </Link>

          <Link
            href={isAuthenticated ? "/account" : "/login"}
            className="hidden sm:inline-flex h-11 items-center gap-2 rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3 text-sm font-semibold text-ink transition-colors hover:border-[var(--ring)]"
          >
            <User className="h-4 w-4" />
            <span className="max-w-24 truncate">{isAuthenticated ? accountLabel : "Sign in"}</span>
          </Link>

          <ButtonLink
            href="/checkout"
            variant="secondary"
            size="sm"
            className="relative hidden sm:inline-flex gap-2"
          >
            <ShoppingBag className="w-4 h-4" />
            <span>Cart</span>
            {itemCount > 0 && (
              <span className="min-w-5 h-5 px-1 rounded-full bg-primary text-on-primary text-[10px] tabular-nums flex items-center justify-center">
                {itemCount}
              </span>
            )}
          </ButtonLink>

          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="md:hidden w-11 h-11 flex items-center justify-center rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface text-ink shadow-[var(--shadow-sm)]"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileMenuOpen}
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </div>

      {mobileMenuOpen && (
        <div className="md:hidden px-4 pt-2 pb-6 border-t border-[var(--hairline)] bg-surface/95 backdrop-blur-xl space-y-3 shadow-[var(--shadow-lg)]">
          <nav className="flex flex-col gap-2 pt-2">
            {navLinks.map((link) => {
              const isActive = pathname === link.href;
              const Icon = link.icon;
              return (
                <Link
                  key={link.name}
                  href={link.href}
                  onClick={() => setMobileMenuOpen(false)}
                  className={cn(
                    "flex items-center justify-between px-4 py-3 rounded-[var(--radius-lg)] text-base font-semibold",
                    isActive
                      ? "bg-primary text-on-primary shadow-[var(--shadow-sm)]"
                      : "border border-[var(--hairline)] bg-surface text-ink"
                  )}
                >
                  <div className="flex items-center gap-3">
                    <Icon className="w-5 h-5" />
                    <span>{link.name}</span>
                  </div>
                </Link>
              );
            })}
            <Link
              href={isAuthenticated ? "/account" : "/login"}
              onClick={() => setMobileMenuOpen(false)}
              className="flex items-center justify-between px-4 py-3 rounded-[var(--radius-lg)] text-base font-semibold border border-[var(--hairline)] bg-surface text-ink"
            >
              <div className="flex items-center gap-3">
                <User className="w-5 h-5" />
                <span>{isAuthenticated ? accountLabel : "Sign in / Account"}</span>
              </div>
            </Link>
            {isAdmin && (
              <Link
                href="/admin"
                onClick={() => setMobileMenuOpen(false)}
                className="flex items-center justify-between px-4 py-3 rounded-[var(--radius-lg)] text-base font-semibold border border-[var(--hairline)] bg-primary/10 text-primary"
              >
                <div className="flex items-center gap-3">
                  <ShieldCheck className="w-5 h-5" />
                  <span>Admin Dashboard</span>
                </div>
              </Link>
            )}
          </nav>

          <div className="pt-2 flex flex-col gap-2">
            <ButtonLink
              href="/builder"
              onClick={() => setMobileMenuOpen(false)}
              variant="primary"
              size="lg"
              className="w-full justify-between"
            >
              <span>Build Starter Box</span>
              <ArrowRight className="w-5 h-5" />
            </ButtonLink>

            <ButtonLink
              href="/checkout"
              onClick={() => setMobileMenuOpen(false)}
              variant="secondary"
              size="md"
              className="w-full justify-between"
            >
              <span>View Haul / Checkout</span>
              <ShoppingBag className="w-4 h-4" />
            </ButtonLink>
          </div>
        </div>
      )}
    </header>
  );
}
