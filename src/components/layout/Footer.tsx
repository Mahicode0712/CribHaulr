import Link from "next/link";
import { Package } from "lucide-react";
import { Input } from "@/components/ui/Input";
import { Button } from "@/components/ui/Button";

export function Footer() {
  return (
    <footer className="mt-auto border-t border-[var(--hairline)] bg-[var(--deep)]">
      <div className="mx-auto grid max-w-[1536px] gap-10 px-5 py-12 sm:px-6 md:grid-cols-2 lg:grid-cols-[1.6fr_repeat(3,1fr)] lg:px-8">
        <div>
          <Link href="/" className="flex items-center gap-2 font-display text-lg font-bold">
            <span className="flex h-9 w-9 items-center justify-center rounded-[var(--radius-md)] bg-primary text-on-primary shadow-[var(--shadow-sm)]">
              <Package className="h-4 w-4" />
            </span>
            CribHaulr
          </Link>
          <p className="mt-4 max-w-sm text-sm leading-7 text-muted">
            Rooms that feel like you. Build a considered haul for the way you live.
          </p>
        </div>

        <div>
          <h2 className="mb-4 text-xs font-semibold uppercase tracking-[0.08em]">Explore</h2>
          <div className="grid gap-3 text-sm text-muted">
            <Link href="/builder" className="hover:text-ink">Build</Link>
            <Link href="/catalog" className="hover:text-ink">Shop</Link>
            <Link href="/drops" className="hover:text-ink">Drops</Link>
          </div>
        </div>

        <div>
          <h2 className="mb-4 text-xs font-semibold uppercase tracking-[0.08em]">Company</h2>
          <div className="grid gap-3 text-sm text-muted">
            <Link href="/share" className="hover:text-ink">Story cards</Link>
            <Link href="/preview" className="hover:text-ink">Room preview</Link>
            <Link href="/design" className="hover:text-ink">Design system</Link>
          </div>
        </div>

        <div>
          <h2 className="mb-4 text-xs font-semibold uppercase tracking-[0.08em]">Good things</h2>
          <form className="flex gap-2" action="#">
            <label className="sr-only" htmlFor="footer-email">Email address</label>
            <Input id="footer-email" type="email" placeholder="Email address" />
            <Button type="submit" size="icon" aria-label="Subscribe">Go</Button>
          </form>
        </div>
      </div>
      <div className="mx-auto flex max-w-[1536px] flex-col gap-2 border-t border-[var(--hairline)] px-5 py-5 text-xs text-muted sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
        <span>&copy; {new Date().getFullYear()} CribHaulr</span>
        <span>UPI checkout · 24h dispatch · Easy returns</span>
      </div>
    </footer>
  );
}
