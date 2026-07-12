"use client";

import { useState } from "react";
import { useCartStore } from "@/lib/cart-store";

type Props = {
  product: {
    productId: string;
    slug: string;
    name: string;
    priceCents: number;
    imageEmoji: string;
  };
};

export function AddToCartButton({ product }: Props) {
  const addItem = useCartStore((s) => s.addItem);
  const [justAdded, setJustAdded] = useState(false);

  function handleClick() {
    addItem(product, 1);
    setJustAdded(true);
    setTimeout(() => setJustAdded(false), 1200);
  }

  return (
    <button
      onClick={handleClick}
      className="rounded-full bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition hover:bg-primary-hover"
    >
      {justAdded ? "Added ✓" : "Add to Cart"}
    </button>
  );
}
