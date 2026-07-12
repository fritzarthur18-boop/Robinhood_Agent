"use client";

import Link from "next/link";
import { useCartStore, cartTotals, formatCents } from "@/lib/cart-store";
import { useCartHydrated } from "@/lib/use-cart-hydrated";

export default function CartPage() {
  const items = useCartStore((s) => s.items);
  const setQuantity = useCartStore((s) => s.setQuantity);
  const removeItem = useCartStore((s) => s.removeItem);
  const hydrated = useCartHydrated();

  const { subtotalCents, taxCents, totalCents } = cartTotals(items);

  if (!hydrated) {
    return <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6" />;
  }

  if (items.length === 0) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-24 text-center sm:px-6">
        <p className="text-6xl">🛒</p>
        <h1 className="font-display mt-4 text-3xl font-semibold">
          Your cart is empty
        </h1>
        <p className="mt-2 text-muted-foreground">
          Add some fresh-baked treats from our menu.
        </p>
        <Link
          href="/menu"
          className="mt-6 inline-block rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover"
        >
          Browse Menu
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <h1 className="font-display text-3xl font-semibold">Your Cart</h1>

      <div className="mt-8 divide-y divide-border rounded-2xl border border-border bg-surface">
        {items.map((item) => (
          <div key={item.productId} className="flex items-center gap-4 p-4">
            <span className="text-3xl">{item.imageEmoji}</span>
            <div className="flex-1">
              <p className="font-medium">{item.name}</p>
              <p className="text-sm text-muted-foreground">
                {formatCents(item.priceCents)} each
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setQuantity(item.productId, item.quantity - 1)}
                className="flex h-8 w-8 items-center justify-center rounded-full border border-border hover:bg-surface-muted"
                aria-label="Decrease quantity"
              >
                −
              </button>
              <span className="w-6 text-center font-medium">
                {item.quantity}
              </span>
              <button
                onClick={() => setQuantity(item.productId, item.quantity + 1)}
                className="flex h-8 w-8 items-center justify-center rounded-full border border-border hover:bg-surface-muted"
                aria-label="Increase quantity"
              >
                +
              </button>
            </div>
            <span className="w-20 text-right font-semibold">
              {formatCents(item.priceCents * item.quantity)}
            </span>
            <button
              onClick={() => removeItem(item.productId)}
              className="text-muted-foreground hover:text-primary"
              aria-label="Remove item"
            >
              ✕
            </button>
          </div>
        ))}
      </div>

      <div className="mt-8 rounded-2xl border border-border bg-surface p-6">
        <div className="flex justify-between text-sm">
          <span className="text-muted-foreground">Subtotal</span>
          <span>{formatCents(subtotalCents)}</span>
        </div>
        <div className="mt-2 flex justify-between text-sm">
          <span className="text-muted-foreground">Estimated Tax</span>
          <span>{formatCents(taxCents)}</span>
        </div>
        <div className="mt-4 flex justify-between border-t border-border pt-4 font-display text-lg font-semibold">
          <span>Total</span>
          <span>{formatCents(totalCents)}</span>
        </div>
        <Link
          href="/checkout"
          className="mt-6 block rounded-full bg-primary px-6 py-3 text-center text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover"
        >
          Proceed to Checkout
        </Link>
      </div>
    </div>
  );
}
