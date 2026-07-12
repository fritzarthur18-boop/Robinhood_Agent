"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { useCartStore, cartTotals, formatCents } from "@/lib/cart-store";
import { useCartHydrated } from "@/lib/use-cart-hydrated";

export default function CheckoutPage() {
  const items = useCartStore((s) => s.items);
  const router = useRouter();
  const hydrated = useCartHydrated();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    pickupNote: "",
  });

  useEffect(() => {
    if (hydrated && items.length === 0) {
      router.replace("/cart");
    }
  }, [hydrated, items.length, router]);

  const { subtotalCents, taxCents, totalCents } = cartTotals(items);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await fetch("/api/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          items: items.map((i) => ({
            productId: i.productId,
            quantity: i.quantity,
          })),
          customer: form,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.url) {
        throw new Error(data.error ?? "Checkout failed");
      }
      window.location.href = data.url;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
      setSubmitting(false);
    }
  }

  if (!hydrated || items.length === 0) {
    return <div className="mx-auto max-w-3xl px-4 py-16 sm:px-6" />;
  }

  return (
    <div className="mx-auto grid max-w-5xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-[1.2fr_1fr]">
      <div>
        <h1 className="font-display text-3xl font-semibold">Checkout</h1>
        <p className="mt-1 text-muted-foreground">
          Pickup order at 1420 Cascade Rd SW, Atlanta, GA
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <div>
            <label className="text-sm font-medium" htmlFor="name">
              Full name
            </label>
            <input
              id="name"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 outline-none focus:border-primary"
            />
          </div>
          <div>
            <label className="text-sm font-medium" htmlFor="email">
              Email
            </label>
            <input
              id="email"
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 outline-none focus:border-primary"
            />
          </div>
          <div>
            <label className="text-sm font-medium" htmlFor="phone">
              Phone (optional)
            </label>
            <input
              id="phone"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 outline-none focus:border-primary"
            />
          </div>
          <div>
            <label className="text-sm font-medium" htmlFor="pickupNote">
              Pickup notes (optional)
            </label>
            <textarea
              id="pickupNote"
              rows={3}
              value={form.pickupNote}
              onChange={(e) => setForm({ ...form, pickupNote: e.target.value })}
              className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2 outline-none focus:border-primary"
              placeholder="Preferred pickup time, allergy notes, etc."
            />
          </div>

          {error && (
            <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover disabled:opacity-60"
          >
            {submitting ? "Redirecting to secure payment…" : "Continue to Payment"}
          </button>
          <p className="text-center text-xs text-muted-foreground">
            You&apos;ll pay securely via Stripe. Card, Apple Pay, Google Pay,
            and PayPal accepted.
          </p>
        </form>
      </div>

      <div className="h-fit rounded-2xl border border-border bg-surface p-6">
        <h2 className="font-display text-lg font-semibold">Order Summary</h2>
        <div className="mt-4 space-y-3">
          {items.map((item) => (
            <div key={item.productId} className="flex justify-between text-sm">
              <span>
                {item.quantity} × {item.name}
              </span>
              <span>{formatCents(item.priceCents * item.quantity)}</span>
            </div>
          ))}
        </div>
        <div className="mt-4 space-y-2 border-t border-border pt-4 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Subtotal</span>
            <span>{formatCents(subtotalCents)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Estimated Tax</span>
            <span>{formatCents(taxCents)}</span>
          </div>
          <div className="flex justify-between font-display text-base font-semibold">
            <span>Total</span>
            <span>{formatCents(totalCents)}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
