"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";

export function AddProductForm({
  categories,
}: {
  categories: { id: string; name: string }[];
}) {
  const router = useRouter();
  const [form, setForm] = useState({
    name: "",
    description: "",
    price: "",
    imageEmoji: "🥐",
    categoryId: categories[0]?.id ?? "",
  });
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const cents = Math.round(parseFloat(form.price) * 100);
    if (!Number.isFinite(cents) || cents <= 0) {
      setError("Enter a valid price");
      return;
    }
    setSubmitting(true);
    const res = await fetch("/api/admin/products", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: form.name,
        description: form.description,
        priceCents: cents,
        imageEmoji: form.imageEmoji,
        categoryId: form.categoryId,
      }),
    });
    setSubmitting(false);
    if (res.ok) {
      setForm({ ...form, name: "", description: "", price: "" });
      router.refresh();
    } else {
      const body = await res.json().catch(() => ({}));
      setError(body.error ?? "Failed to add item");
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-4 grid gap-4 sm:grid-cols-2">
      <div>
        <label className="text-sm font-medium">Name</label>
        <input
          required
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2"
        />
      </div>
      <div>
        <label className="text-sm font-medium">Category</label>
        <select
          value={form.categoryId}
          onChange={(e) => setForm({ ...form, categoryId: e.target.value })}
          className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2"
        >
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>
      <div className="sm:col-span-2">
        <label className="text-sm font-medium">Description</label>
        <textarea
          required
          rows={2}
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
          className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2"
        />
      </div>
      <div>
        <label className="text-sm font-medium">Price (USD)</label>
        <input
          required
          value={form.price}
          onChange={(e) => setForm({ ...form, price: e.target.value })}
          placeholder="5.00"
          className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2"
        />
      </div>
      <div>
        <label className="text-sm font-medium">Emoji icon</label>
        <input
          value={form.imageEmoji}
          onChange={(e) => setForm({ ...form, imageEmoji: e.target.value })}
          className="mt-1 w-full rounded-lg border border-border bg-surface px-3 py-2"
        />
      </div>
      {error && (
        <p className="sm:col-span-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}
      <div className="sm:col-span-2">
        <button
          type="submit"
          disabled={submitting}
          className="rounded-full bg-primary px-6 py-2.5 text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover disabled:opacity-60"
        >
          {submitting ? "Adding…" : "Add Item"}
        </button>
      </div>
    </form>
  );
}
