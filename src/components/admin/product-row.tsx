"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

type Product = {
  id: string;
  name: string;
  imageEmoji: string;
  categoryName: string;
  priceCents: number;
  isAvailable: boolean;
  isFeatured: boolean;
};

export function ProductRow({ product }: { product: Product }) {
  const router = useRouter();
  const [priceInput, setPriceInput] = useState((product.priceCents / 100).toFixed(2));
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function patch(data: Record<string, unknown>) {
    setBusy(true);
    setError(null);
    const res = await fetch(`/api/admin/products/${product.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    setBusy(false);
    if (res.ok) {
      router.refresh();
    } else {
      const body = await res.json().catch(() => ({}));
      setError(body.error ?? "Update failed");
    }
  }

  async function handlePriceBlur() {
    const cents = Math.round(parseFloat(priceInput) * 100);
    if (!Number.isFinite(cents) || cents <= 0) {
      setPriceInput((product.priceCents / 100).toFixed(2));
      return;
    }
    if (cents !== product.priceCents) {
      await patch({ priceCents: cents });
    }
  }

  async function handleDelete() {
    if (!confirm(`Remove "${product.name}" from the menu?`)) return;
    setBusy(true);
    const res = await fetch(`/api/admin/products/${product.id}`, {
      method: "DELETE",
    });
    setBusy(false);
    if (res.ok) {
      router.refresh();
    } else {
      const body = await res.json().catch(() => ({}));
      setError(body.error ?? "Delete failed");
    }
  }

  return (
    <tr className={busy ? "opacity-60" : undefined}>
      <td className="px-4 py-3">
        <span className="mr-2">{product.imageEmoji}</span>
        {product.name}
        {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
      </td>
      <td className="px-4 py-3 text-muted-foreground">{product.categoryName}</td>
      <td className="px-4 py-3">
        <div className="flex items-center gap-1">
          <span className="text-muted-foreground">$</span>
          <input
            value={priceInput}
            onChange={(e) => setPriceInput(e.target.value)}
            onBlur={handlePriceBlur}
            className="w-16 rounded border border-border bg-surface px-1.5 py-1 text-sm"
          />
        </div>
      </td>
      <td className="px-4 py-3">
        <input
          type="checkbox"
          checked={product.isAvailable}
          onChange={(e) => patch({ isAvailable: e.target.checked })}
          className="h-4 w-4"
        />
      </td>
      <td className="px-4 py-3">
        <input
          type="checkbox"
          checked={product.isFeatured}
          onChange={(e) => patch({ isFeatured: e.target.checked })}
          className="h-4 w-4"
        />
      </td>
      <td className="px-4 py-3 text-right">
        <button
          onClick={handleDelete}
          className="text-xs font-medium text-muted-foreground hover:text-primary"
        >
          Remove
        </button>
      </td>
    </tr>
  );
}
