"use client";

import Link from "next/link";
import { useCartStore, cartTotals } from "@/lib/cart-store";
import { useCartHydrated } from "@/lib/use-cart-hydrated";

export function SiteHeader() {
  const items = useCartStore((s) => s.items);
  const hydrated = useCartHydrated();

  const { itemCount } = cartTotals(items);

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-surface/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
        <Link href="/" className="flex items-center gap-2">
          <span className="text-2xl">🧁</span>
          <span className="font-display text-xl font-semibold tracking-tight">
            Gifty&apos;s Bakery
          </span>
        </Link>

        <nav className="hidden items-center gap-6 text-sm font-medium sm:flex">
          <Link href="/" className="hover:text-primary">
            Home
          </Link>
          <Link href="/menu" className="hover:text-primary">
            Menu
          </Link>
          <Link href="/about" className="hover:text-primary">
            About
          </Link>
          <Link href="/contact" className="hover:text-primary">
            Contact
          </Link>
        </nav>

        <div className="flex items-center gap-3">
          <Link
            href="/menu"
            className="hidden rounded-full bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover sm:inline-block"
          >
            Order Now
          </Link>
          <Link
            href="/cart"
            className="relative flex h-10 w-10 items-center justify-center rounded-full border border-border text-lg"
            aria-label="View cart"
          >
            🛒
            {hydrated && itemCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-primary px-1 text-xs font-bold text-primary-foreground">
                {itemCount}
              </span>
            )}
          </Link>
        </div>
      </div>
    </header>
  );
}
